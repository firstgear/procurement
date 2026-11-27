# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Create / update the IT-procurement Genie space
# MAGIC
# MAGIC Task 2 of the bundle's setup job. It builds the Genie space over the **gold** tables, taking the
# MAGIC instructions and sample questions from `context/genie_instructions.md`. The space is matched by
# MAGIC title, so re-runs update it in place. The app's service principal gets **CAN_RUN**.
# MAGIC
# MAGIC Why a job task and not a bundle resource? A Genie space can only be created once its tables
# MAGIC exist, and the tables are created by task 1.

# COMMAND ----------

dbutils.widgets.text("catalog", "")
dbutils.widgets.text("schema", "procurement")
dbutils.widgets.text("warehouse_id", "")
dbutils.widgets.text("bundle_root", "")       # ${workspace.file_path}
dbutils.widgets.text("parent_path", "")       # ${workspace.root_path}
dbutils.widgets.text("company_name", "Scaldis Bank Group")
dbutils.widgets.text("grant_principal", "")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
warehouse_id = dbutils.widgets.get("warehouse_id")
root = dbutils.widgets.get("bundle_root").rstrip("/")
parent_path = dbutils.widgets.get("parent_path")
company = dbutils.widgets.get("company_name")
principal = dbutils.widgets.get("grant_principal")

TITLE = f"{company} — IT Procurement"   # the app looks the space up by this exact title
DESCRIPTION = ("Ask natural-language questions about IT spend, suppliers, contracts, risk and "
               "AI value (synthetic demo data).")

# COMMAND ----------

import hashlib
import json
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.workspace import ExportFormat

w = WorkspaceClient()


def read_bundle_file(path: str) -> str:
    """FUSE first; Workspace API fallback (works with CMK-encrypted workspace files)."""
    try:
        return Path(path).read_text()
    except OSError:
        with w.workspace.download(path, format=ExportFormat.AUTO) as fh:
            return fh.read().decode()


md = read_bundle_file(f"{root}/context/genie_instructions.md")
docs = json.loads(read_bundle_file(f"{root}/src/procurement/table_docs.json"))


def bullets(section: str) -> list[str]:
    out, grab = [], False
    for line in md.splitlines():
        if line.startswith("## "):
            grab = line.strip() == f"## {section}"
            continue
        if grab and line.strip().startswith("- "):
            out.append(line.strip()[2:].replace("{COMPANY}", company))
    return out


def sid(text: str) -> str:
    return hashlib.md5(text.encode()).hexdigest()


space = {
    "version": 1,
    "config": {"sample_questions": sorted(
        [{"id": sid(x), "question": [x]} for x in bullets("Example questions")], key=lambda d: d["id"])},
    "data_sources": {"tables": [{"identifier": f"{catalog}.{schema}.{t}"} for t in sorted(docs["gold_tables"])]},
    "instructions": {"text_instructions": [{"id": sid("general"), "content": bullets("General instructions")}]},
}
serialized = json.dumps(space)

# COMMAND ----------


def find_space(title: str):
    token = None
    while True:
        resp = w.genie.list_spaces(page_token=token) if token else w.genie.list_spaces()
        for s in (resp.spaces or []):
            if s.title == title:
                return s.space_id
        token = getattr(resp, "next_page_token", None)
        if not token:
            return None


space_id = find_space(TITLE)
if space_id:
    w.genie.update_space(space_id, serialized_space=serialized, warehouse_id=warehouse_id,
                         title=TITLE, description=DESCRIPTION)
    print(f"Updated Genie space {space_id}")
else:
    space_id = w.genie.create_space(warehouse_id=warehouse_id, serialized_space=serialized, title=TITLE,
                                    description=DESCRIPTION, parent_path=parent_path).space_id
    print(f"Created Genie space {space_id}")

if principal:
    w.api_client.do("PATCH", f"/api/2.0/permissions/genie/{space_id}", body={
        "access_control_list": [{"service_principal_name": principal, "permission_level": "CAN_RUN"}]})
    print(f"Granted CAN_RUN to {principal}")

print(f"{w.config.host.rstrip('/')}/genie/rooms/{space_id}")
dbutils.notebook.exit(space_id)
