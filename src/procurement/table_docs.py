"""
table_docs.py
=============
Thin Python accessor over ``table_docs.json`` (the single source of truth for the table and
column COMMENTs that power Genie and AI/BI semantics). The setup-job notebook reads the
same JSON directly.
"""
from __future__ import annotations

import json
from pathlib import Path

from .persona import TOTAL_LABEL

_RAW = json.loads((Path(__file__).with_name("table_docs.json")).read_text()
                  .replace("{TOTAL_LABEL}", TOTAL_LABEL))

GOLD_TABLES: list[str] = _RAW["gold_tables"]
DATE_COLS: dict[str, list[str]] = _RAW["date_columns"]
TABLE_DOCS: dict[str, tuple[str, dict[str, str]]] = {
    k: (v["comment"], v["columns"]) for k, v in _RAW["tables"].items()}
