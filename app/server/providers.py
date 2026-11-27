"""
Data providers.

`DataProvider` is the contract the API depends on. Two implementations:

* `LocalCsvProvider` — reads the gold CSVs (mockup / offline demo).
* `DatabricksProvider` — queries the gold Delta tables via the SQL Statement
  Execution API and answers NL questions via the Genie conversation API.

Both return plain Python dicts/lists so the FastAPI routes are backend-agnostic.
`get_provider()` picks one based on config.
"""
from __future__ import annotations

import functools
from typing import Any

import pandas as pd

from . import config


# --------------------------------------------------------------------------------------
# Base contract
# --------------------------------------------------------------------------------------
class DataProvider:
    def table(self, name: str) -> pd.DataFrame:  # gold_* without needing the prefix duplicated
        raise NotImplementedError

    # --- shared analytics built on top of table() so both providers reuse them ---
    def kpis(self) -> dict[str, Any]:
        cat = self.table("gold_spend_by_category")
        s360 = self.table("gold_supplier_360")
        exp = self.table("gold_contract_expiry_calendar")
        ai = self.table("gold_ai_value")
        fc = self.table("gold_spend_forecast")
        latest_year = int(cat["year"].max())
        fc_total = fc[(fc["group_type"] == "total") & (fc["is_forecast"])]
        return {
            "total_spend_eur": float(cat["spend_eur"].sum()),
            "spend_latest_year_eur": float(cat.loc[cat["year"] == latest_year, "spend_eur"].sum()),
            "latest_year": latest_year,
            "supplier_count": int(s360.shape[0]),
            "sole_source_count": int(_as_bool(s360["is_sole_source"]).sum()),
            "contracts_expiring_180d": int(_as_bool(exp["expiring_within_180d"]).sum()),
            "avg_ai_roi_multiple": round(float(ai["roi_multiple"].mean()), 2),
            "forecast_next12_total_eur": float(fc_total.sort_values("ds").head(12)["yhat"].sum()),
            "supplier_dominant_count": int((s360["asymmetry_flag"] == "Supplier-dominant").sum()),
        }

    def spend_by_category(self) -> list[dict]:
        return _records(self.table("gold_spend_by_category"))

    def spend_by_business_unit(self) -> list[dict]:
        return _records(self.table("gold_spend_by_business_unit"))

    def spend_by_supplier(self) -> list[dict]:
        return _records(self.table("gold_spend_by_supplier"))

    def spend_by_application(self) -> list[dict]:
        return _records(self.table("gold_spend_by_application"))

    def spend_monthly(self) -> list[dict]:
        df = self.table("gold_spend_monthly").copy()
        df["transaction_date"] = df["transaction_date"].astype(str)
        return _records(df)

    def suppliers(self) -> list[dict]:
        return _records(self.table("gold_supplier_360"))

    def contracts_expiry(self) -> list[dict]:
        df = self.table("gold_contract_expiry_calendar").copy()
        df["end_date"] = df["end_date"].astype(str)
        return _records(df)

    def risk_summary(self) -> list[dict]:
        return _records(self.table("gold_risk_summary"))

    def ai_value(self) -> list[dict]:
        return _records(self.table("gold_ai_value"))

    def forecast(self, group_type: str | None = None, group_value: str | None = None) -> list[dict]:
        df = self.table("gold_spend_forecast").copy()
        if group_type:
            df = df[df["group_type"] == group_type]
        if group_value:
            df = df[df["group_value"] == group_value]
        df["ds"] = df["ds"].astype(str)
        return _records(df)

    def meta(self) -> dict[str, Any]:
        cat = self.table("gold_spend_by_category")
        bu = self.table("gold_spend_by_business_unit")
        fc = self.table("gold_spend_forecast")
        return {
            "categories": sorted(cat["category"].unique().tolist()),
            "business_units": sorted(bu["business_unit_name"].unique().tolist()),
            "years": sorted(int(y) for y in cat["year"].unique()),
            "forecast_series": (
                fc[["group_type", "group_value"]].drop_duplicates()
                .sort_values(["group_type", "group_value"]).to_dict("records")
            ),
            "backend": config.DATA_BACKEND,
            "company_name": config.COMPANY_NAME,
            "total_label": config.TOTAL_LABEL,
        }

    def ask(self, question: str) -> dict[str, Any]:
        raise NotImplementedError


def _records(df: pd.DataFrame) -> list[dict]:
    import math
    recs = df.to_dict("records")
    for r in recs:
        for k, v in r.items():
            if isinstance(v, float) and math.isnan(v):
                r[k] = None
    return recs


def _as_bool(s: pd.Series) -> pd.Series:
    if s.dtype == bool:
        return s
    return s.astype(str).str.lower().isin(["true", "1"])


# --------------------------------------------------------------------------------------
# Local CSV provider (mockup)
# --------------------------------------------------------------------------------------
class LocalCsvProvider(DataProvider):
    @functools.lru_cache(maxsize=64)
    def table(self, name: str) -> pd.DataFrame:
        path = config.GOLD_DIR / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found — run scripts 01 and 02 first.")
        return pd.read_csv(path)

    def ask(self, question: str) -> dict[str, Any]:
        """Deterministic mock 'Genie' for the static demo: keyword-routes to a real
        gold answer so the NL panel is functional offline. The Databricks provider
        replaces this with the actual Genie conversation API."""
        q = question.lower()
        if "application" in q:
            rows = self.spend_by_application()[:10]
            return _ask_result(question, "Top applications by spend",
                               rows, ["application_name", "business_unit_name", "category", "spend_eur"])
        if "expir" in q or "renew" in q:
            rows = [r for r in self.contracts_expiry() if _truthy(r.get("expiring_within_180d"))][:10]
            return _ask_result(question, "Contracts expiring within 180 days",
                               rows, ["contract_name", "supplier_name", "end_date", "acv_eur", "procurement_owner"])
        if "forecast" in q or "next" in q or "predict" in q:
            rows = [r for r in self.forecast("total") if _truthy(r.get("is_forecast"))][:12]
            return _ask_result(question, f"Forecast — {config.TOTAL_LABEL} (next 12 months)",
                               rows, ["ds", "yhat", "yhat_lower", "yhat_upper"])
        if "risk" in q:
            return _ask_result(question, "Risk assessments by domain",
                               self.risk_summary(), ["risk_domain", "risk_rating", "assessments", "open_items"])
        if "ai" in q or "roi" in q or "token" in q:
            return _ask_result(question, "AI value by use case",
                               self.ai_value(), ["use_case", "adoption_stage", "token_cost_eur", "estimated_value_eur", "roi_multiple"])
        if "supplier" in q or "vendor" in q or "asymmetr" in q or "concentr" in q:
            rows = sorted(self.suppliers(), key=lambda r: r["total_spend_eur"], reverse=True)[:10]
            return _ask_result(question, "Top suppliers (spend, share & relationship)",
                               rows, ["supplier_name", "tier", "total_spend_eur", "spend_share_pct", "asymmetry_flag"])
        rows = sorted(self.spend_by_category(), key=lambda r: r["spend_eur"], reverse=True)
        return _ask_result(question, "IT spend by category", rows,
                           ["category", "year", "spend_eur"])


def _truthy(v) -> bool:
    return str(v).lower() in ("true", "1")


def _ask_result(question, title, rows, cols) -> dict:
    return {"question": question, "title": title, "columns": cols,
            "rows": [{c: r.get(c) for c in cols} for r in rows], "source": "mock"}


# --------------------------------------------------------------------------------------
# Databricks provider (workspace)
# --------------------------------------------------------------------------------------
class DatabricksProvider(DataProvider):
    """Queries gold Delta tables via the SQL Statement Execution API and uses Genie
    for NL questions. Auth: service principal inside Databricks Apps, CLI profile locally."""

    def __init__(self) -> None:
        from databricks.sdk import WorkspaceClient
        self._w = (WorkspaceClient() if config.IN_DATABRICKS_APP
                   else WorkspaceClient(profile=config.DATABRICKS_PROFILE))

    def _query(self, sql: str) -> pd.DataFrame:
        from databricks.sdk.service.sql import StatementState
        import time
        r = self._w.statement_execution.execute_statement(
            statement=sql, warehouse_id=config.WAREHOUSE_ID,
            catalog=config.CATALOG, schema=config.SCHEMA, wait_timeout="30s")
        while r.status and r.status.state in (StatementState.PENDING, StatementState.RUNNING):
            time.sleep(1)
            r = self._w.statement_execution.get_statement(r.statement_id)
        cols = [c.name for c in r.manifest.schema.columns]
        data = r.result.data_array if (r.result and r.result.data_array) else []
        df = pd.DataFrame(data, columns=cols)
        # statement API returns everything as strings; coerce genuinely-numeric
        # columns to numbers, leaving text/date columns untouched.
        for c in df.columns:
            conv = pd.to_numeric(df[c], errors="coerce")
            mask = df[c].notna()
            if mask.any() and conv[mask].notna().all():
                df[c] = conv
        return df

    @functools.lru_cache(maxsize=64)
    def table(self, name: str) -> pd.DataFrame:
        return self._query(f"SELECT * FROM {config.CATALOG}.{config.SCHEMA}.{name}")

    @functools.cached_property
    def _space_id(self) -> str:
        """GENIE_SPACE_ID if set, else look the space up by title (created by the setup job)."""
        if config.GENIE_SPACE_ID:
            return config.GENIE_SPACE_ID
        try:
            for s in (self._w.genie.list_spaces().spaces or []):
                if s.title == config.GENIE_TITLE:
                    return s.space_id
        except Exception:  # noqa: BLE001 -- surface as "not configured" in the UI
            pass
        return ""

    def ask(self, question: str) -> dict[str, Any]:
        space_id = self._space_id
        if not space_id:
            return {"question": question, "title": "Genie not configured",
                    "columns": [], "rows": [], "source": "genie",
                    "message": "Genie space not found -- run the setup job (or set GENIE_SPACE_ID)."}
        msg = self._w.genie.start_conversation_and_wait(space_id, question)
        title, cols, rows, text = "Genie", [], [], None
        for a in (msg.attachments or []):
            if a.text:
                text = a.text.content
            if a.query:
                title = a.query.description or a.query.query or "Genie result"
                res = self._w.genie.get_message_attachment_query_result(
                    space_id, msg.conversation_id, msg.id, a.attachment_id)
                sr = res.statement_response
                if sr and sr.manifest and sr.manifest.schema and sr.result:
                    cols = [c.name for c in sr.manifest.schema.columns]
                    rows = [dict(zip(cols, r)) for r in (sr.result.data_array or [])]
        return {"question": question, "title": title, "columns": cols,
                "rows": rows[:50], "text": text, "source": "genie"}


@functools.lru_cache(maxsize=1)
def get_provider() -> DataProvider:
    if config.DATA_BACKEND == "databricks":
        return DatabricksProvider()
    return LocalCsvProvider()
