# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Load the procurement medallion into Unity Catalog
# MAGIC
# MAGIC Task 1 of the bundle's setup job. It:
# MAGIC 1. copies the committed synthetic CSVs (`data/bronze|silver|gold`, synced by the bundle) into the landing **Volume**
# MAGIC 2. creates one Delta table per CSV with `CREATE OR REPLACE TABLE … AS SELECT * FROM read_files(…)` (idempotent)
# MAGIC 3. attaches table and column **COMMENTs** from `src/procurement/table_docs.json`. These comments power Genie and AI/BI.
# MAGIC 4. grants the Databricks App's service principal read access

# COMMAND ----------

dbutils.widgets.text("catalog", "")
dbutils.widgets.text("schema", "procurement")
dbutils.widgets.text("volume", "landing")
dbutils.widgets.text("bundle_root", "")       # ${workspace.file_path}
dbutils.widgets.text("company_name", "Scaldis Bank Group")
dbutils.widgets.text("grant_principal", "")   # app service principal (application id)

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
volume = dbutils.widgets.get("volume")
root = dbutils.widgets.get("bundle_root").rstrip("/")
company = dbutils.widgets.get("company_name")
principal = dbutils.widgets.get("grant_principal")
assert catalog and root, "catalog and bundle_root parameters are required"

fq = f"`{catalog}`.`{schema}`"
print(f"Target {fq} · data from {root}/data")

# COMMAND ----------

import json
from pathlib import Path


def read_bundle_file(path: str) -> bytes:
    """Read a file synced by the bundle. Tries the /Workspace FUSE mount first and falls back to
    the Workspace API, which also works in workspaces whose workspace-file storage is encrypted
    with customer-managed keys (where serverless FUSE reads can fail with EIO)."""
    try:
        return Path(path).read_bytes()
    except OSError:
        from databricks.sdk import WorkspaceClient
        from databricks.sdk.service.workspace import ExportFormat
        with WorkspaceClient().workspace.download(path, format=ExportFormat.AUTO) as fh:
            return fh.read()


def list_bundle_dir(path: str, suffix: str) -> list[str]:
    try:
        return sorted(str(p) for p in Path(path).glob(f"*{suffix}"))
    except OSError:
        from databricks.sdk import WorkspaceClient
        return sorted(o.path for o in WorkspaceClient().workspace.list(path) if o.path.endswith(suffix))


docs = json.loads(read_bundle_file(f"{root}/src/procurement/table_docs.json").decode()
                  .replace("{TOTAL_LABEL}", f"{company} (total)"))
DATE_COLS, TABLES = docs["date_columns"], docs["tables"]


def q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


spark.sql(f"CREATE SCHEMA IF NOT EXISTS {fq}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {fq}.`{volume}`")
vol_root = Path(f"/Volumes/{catalog}/{schema}/{volume}")

files = [Path(p) for layer in ("bronze", "silver", "gold") for p in list_bundle_dir(f"{root}/data/{layer}", ".csv")]
assert files, f"No CSVs found under {root}/data"

summary = []
for p in files:
    table = p.stem
    dest = vol_root / p.name
    dest.write_bytes(read_bundle_file(str(p)))
    hints = ", ".join(f"{c} DATE" for c in DATE_COLS.get(table, []))
    hint_opt = f", schemaHints => {q(hints)}" if hints else ""
    spark.sql(f"CREATE OR REPLACE TABLE {fq}.`{table}` AS SELECT * FROM read_files({q(str(dest))}, "
              f"format => 'csv', header => true, inferColumnTypes => true{hint_opt})")
    n_cols = 0
    if table in TABLES:
        spark.sql(f"COMMENT ON TABLE {fq}.`{table}` IS {q(TABLES[table]['comment'])}")
        existing = set(spark.table(f"{fq}.`{table}`").columns)
        for col, comment in TABLES[table]["columns"].items():
            if col in existing:
                spark.sql(f"ALTER TABLE {fq}.`{table}` ALTER COLUMN `{col}` COMMENT {q(comment)}")
                n_cols += 1
    cnt = spark.table(f"{fq}.`{table}`").count()
    summary.append((table, cnt, n_cols))
    print(f"  {table:<34} {cnt:>7,} rows  ({n_cols} column comments)")

# COMMAND ----------

if principal:
    spark.sql(f"GRANT USE CATALOG ON CATALOG `{catalog}` TO `{principal}`")
    spark.sql(f"GRANT USE SCHEMA, SELECT ON SCHEMA {fq} TO `{principal}`")
    print(f"Granted USE CATALOG / USE SCHEMA / SELECT on {fq} to {principal}")

dbutils.notebook.exit(json.dumps({"tables": len(summary)}))
