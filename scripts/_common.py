"""
_common.py
==========
Shared helpers for the local workspace scripts (``06_test_workspace.py``):
connection settings, a small Statement Execution API wrapper and a lookup of the
resources deployed by the bundle (``databricks bundle summary``).

Configuration comes from the environment so nothing workspace-specific is committed:

    DATABRICKS_CONFIG_PROFILE   CLI profile to use (default: DEFAULT)
    DATABRICKS_CATALOG          catalog passed to the bundle as --var catalog=...
    DATABRICKS_SCHEMA           schema (default: procurement)
    DATABRICKS_WAREHOUSE_ID     optional; defaults to the warehouse the bundle deployed with
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from functools import lru_cache
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

PROFILE = os.environ.get("DATABRICKS_CONFIG_PROFILE") or None
SCHEMA = os.environ.get("DATABRICKS_SCHEMA", "procurement")


@lru_cache(maxsize=1)
def bundle_summary() -> dict:
    """Resolved bundle config + deployed resource ids (requires a prior `bundle deploy`)."""
    cmd = ["databricks", "bundle", "summary", "-o", "json"]
    if os.environ.get("DATABRICKS_CATALOG"):
        cmd += ["--var", f"catalog={os.environ['DATABRICKS_CATALOG']}"]
    if PROFILE:
        cmd += ["-p", PROFILE]
    out = subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def _var(name: str) -> str:
    return bundle_summary()["variables"][name]["value"]


CATALOG = os.environ.get("DATABRICKS_CATALOG") or _var("catalog")
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID") or _var("warehouse_id")
FQ = f"{CATALOG}.{SCHEMA}"


def genie_space_id() -> str | None:
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from procurement.genie import find_space
    return find_space(client())


def client() -> WorkspaceClient:
    return WorkspaceClient(profile=PROFILE)


def run_sql(w: WorkspaceClient, statement: str, *, catalog: str = CATALOG,
            schema: str | None = SCHEMA, timeout_s: int = 300):
    """Execute a SQL statement and block until it succeeds (or raise).

    Pass ``schema=None`` for statements that must not assume the target schema
    exists yet (e.g. CREATE SCHEMA). All object references use fully-qualified names.
    """
    kwargs = dict(statement=statement, warehouse_id=WAREHOUSE_ID, catalog=catalog,
                  wait_timeout="30s")
    if schema is not None:
        kwargs["schema"] = schema
    resp = w.statement_execution.execute_statement(**kwargs)
    deadline = time.time() + timeout_s
    while resp.status and resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        if time.time() > deadline:
            raise TimeoutError(f"statement timed out: {statement[:120]}")
        time.sleep(2)
        resp = w.statement_execution.get_statement(resp.statement_id)
    state = resp.status.state if resp.status else None
    if state != StatementState.SUCCEEDED:
        err = resp.status.error.message if (resp.status and resp.status.error) else state
        raise RuntimeError(f"SQL failed ({state}): {err}\n  -> {statement[:200]}")
    return resp


def rows(resp) -> list[list]:
    """Extract the JSON_ARRAY result rows from a statement response."""
    if resp.result and resp.result.data_array:
        return resp.result.data_array
    return []


def scalar(resp):
    r = rows(resp)
    return r[0][0] if r and r[0] else None
