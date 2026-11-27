"""
Runtime configuration + dual-mode auth for the procurement app.

The app runs in two modes, chosen automatically:

* **local mock** (default): reads the gold CSVs under ``project/data/gold`` — no
  workspace connection needed. This powers the static shadcn mockup.
* **databricks**: queries the gold Delta tables through the Databricks SQL
  Statement Execution API. Selected when ``DATA_BACKEND=databricks`` or when the
  app is running inside Databricks Apps (``DATABRICKS_APP_NAME`` is set), using the
  auto-injected service principal; locally it uses ``DATABRICKS_CONFIG_PROFILE``
  (or the DEFAULT profile).

This is the single seam that makes the app portable to Azure Databricks Apps: the
UI and API contract never change — only the provider does.
"""
from __future__ import annotations

import os
from pathlib import Path

# Resolve paths relative to the app root (the folder containing app.py + server/).
# This holds both locally (project/app/server/config.py -> app root = project/app)
# and when deployed to Databricks Apps, where the synced folder IS the app root
# (<app>/server/config.py -> app root = <app>).
APP_ROOT = Path(__file__).resolve().parents[1]          # .../app  (or the synced root)
PROJECT_ROOT = APP_ROOT.parent                          # .../project (local only)
GOLD_DIR = PROJECT_ROOT / "data" / "gold"               # used only in local (mock) mode
FRONTEND_DIST = APP_ROOT / "frontend" / "dist"

IN_DATABRICKS_APP = bool(os.environ.get("DATABRICKS_APP_NAME"))
DATA_BACKEND = os.environ.get(
    "DATA_BACKEND", "databricks" if IN_DATABRICKS_APP else "local"
).lower()

# Databricks target (mirrors scripts/_common.py; overridable via env / app resources)
DATABRICKS_PROFILE = os.environ.get("DATABRICKS_CONFIG_PROFILE") or None
CATALOG = os.environ.get("DATABRICKS_CATALOG", "main")
SCHEMA = os.environ.get("DATABRICKS_SCHEMA", "procurement")
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "")
GENIE_SPACE_ID = os.environ.get("GENIE_SPACE_ID", "")

# Fictional persona (set by the bundle; keep in sync with src/procurement/persona.py)
COMPANY_NAME = os.environ.get("COMPANY_NAME", "Scaldis Bank Group")
TOTAL_LABEL = f"{COMPANY_NAME} (total)"
APP_TITLE = f"{COMPANY_NAME} — Next-Gen IT Procurement"
GENIE_TITLE = f"{COMPANY_NAME} — IT Procurement"   # same title the setup job gives the space
