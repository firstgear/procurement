#!/usr/bin/env python3
"""
04_build_dashboard.py
=====================
Build the multi-page AI/BI (Lakeview) dashboard definition over the gold procurement
tables, using the vendored `lakeview_builder.LakeviewDashboard` helper, and write it to
``dashboards/procurement_overview.lvdash.json``.

Table names are left *unqualified*: the bundle's dashboard resource sets
``dataset_catalog`` / ``dataset_schema`` at deploy time, so the same JSON works in any
workspace. Deployment + publishing is done by ``databricks bundle deploy``.

  Page 1  IT Cost Overview        -> predictable IT cost levels across the stack
  Page 2  Spend per Application   -> spend per application, not just per supplier
  Page 3  Forecast & Workload     -> forecasts per business unit and total (manual today)
  Page 4  Risk & Compliance       -> ICT third-party risk in contracting (DORA, NIS2, GDPR, ...)
  Page 5  AI Value & Tokenomics   -> proven AI value vs token investment
  Page 6  Suppliers & Sourcing    -> concentration, asymmetry, vendor HQ region (sovereignty)

Usage:  python scripts/04_build_dashboard.py
"""
from __future__ import annotations

from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lakeview_builder import LakeviewDashboard  # noqa: E402
from procurement.persona import COMPANY_NAME  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "dashboards" / "procurement_overview.lvdash.json"
DISPLAY_NAME = f"{COMPANY_NAME} — IT Procurement"
COLORS = ["#FF3621", "#00A972", "#FFAB00", "#8BCAE7", "#AB4057", "#919191", "#BF7080", "#99DDB4"]

# 6-column grid row helpers
def full(y, h=6):  return {"x": 0, "y": y, "width": 6, "height": h}
def half_l(y, h=6): return {"x": 0, "y": y, "width": 3, "height": h}
def half_r(y, h=6): return {"x": 3, "y": y, "width": 3, "height": h}
def third(i, y, h=3): return {"x": i * 2, "y": y, "width": 2, "height": h}


def build() -> LakeviewDashboard:
    d = LakeviewDashboard(DISPLAY_NAME)

    # ---------------- datasets (dashboard-scoped, referenced by any page) ----------------
    ds = d.add_dataset
    ds("kpi_spend", "Total spend", f"SELECT spend_eur FROM gold_spend_by_category")
    ds("kpi_suppliers", "Suppliers", f"SELECT supplier_id FROM gold_supplier_360")
    ds("kpi_expiring", "Expiring", f"SELECT contract_id FROM gold_contract_expiry_calendar WHERE expiring_within_180d")
    ds("kpi_solesource", "Sole source", f"SELECT supplier_id FROM gold_supplier_360 WHERE is_sole_source")
    ds("cat_year", "By category / year", f"SELECT category, year, spend_eur FROM gold_spend_by_category")
    ds("cat_total", "By category", f"SELECT category, SUM(spend_eur) AS spend_eur FROM gold_spend_by_category GROUP BY category")
    ds("bu_total", "By business unit",
       f"SELECT business_unit_name, SUM(spend_eur) AS spend_eur FROM gold_spend_by_business_unit GROUP BY business_unit_name")
    ds("sup_region", "By vendor HQ region",
       "SELECT region, SUM(total_spend_eur) AS total_spend_eur FROM gold_supplier_360 GROUP BY region")
    ds("region_total", "By country",
       f"SELECT region, SUM(spend_eur) AS spend_eur FROM gold_spend_by_business_unit GROUP BY region")
    ds("top_apps", "Top applications",
       f"SELECT application_name, business_unit_name, category, criticality, spend_eur "
       f"FROM gold_spend_by_application ORDER BY spend_eur DESC LIMIT 15")
    ds("app_by_cat", "App spend by category",
       f"SELECT category, SUM(spend_eur) AS spend_eur FROM gold_spend_by_application GROUP BY category")
    ds("app_by_crit", "App spend by criticality",
       f"SELECT criticality, SUM(spend_eur) AS spend_eur FROM gold_spend_by_application GROUP BY criticality")
    ds("fc_cat", "Forecast by category",
       f"SELECT group_value, ds, yhat FROM gold_spend_forecast WHERE group_type='category' ORDER BY ds")
    ds("fc_bu", "Forecast by business unit",
       f"SELECT group_value, ds, yhat FROM gold_spend_forecast WHERE group_type='business_unit' ORDER BY ds")
    ds("fc_next12", "Forecast next 18m",
       f"SELECT group_value, ROUND(SUM(yhat),0) AS forecast_eur FROM gold_spend_forecast "
       f"WHERE is_forecast AND group_type IN ('category','total') GROUP BY group_value ORDER BY forecast_eur DESC")
    ds("risk_domain", "Risk by domain",
       f"SELECT risk_domain, SUM(assessments) AS assessments, SUM(open_items) AS open_items "
       f"FROM gold_risk_summary GROUP BY risk_domain")
    ds("risk_framework", "Risk by regulation",
       f"SELECT regulatory_framework, COUNT(*) AS assessments, "
       f"SUM(CASE WHEN status IN ('Open','In review') THEN 1 ELSE 0 END) AS open_items "
       f"FROM silver_risk GROUP BY regulatory_framework")
    ds("risk_time", "Time to assess",
       f"SELECT risk_domain, ROUND(AVG(days_to_complete),0) AS avg_days FROM silver_risk GROUP BY risk_domain")
    ds("risk_tbl", "Risk summary",
       f"SELECT risk_domain, risk_rating, assessments, suppliers, open_items FROM gold_risk_summary "
       f"ORDER BY open_items DESC")
    ds("ai_cost", "AI token cost", f"SELECT token_cost_eur FROM gold_ai_value")
    ds("ai_value", "AI value", f"SELECT estimated_value_eur FROM gold_ai_value")
    ds("ai_by_usecase", "AI by use case",
       f"SELECT use_case, SUM(token_cost_eur) AS token_cost_eur, SUM(estimated_value_eur) AS estimated_value_eur "
       f"FROM gold_ai_value GROUP BY use_case")
    ds("ai_roi", "AI ROI",
       f"SELECT use_case, ROUND(AVG(roi_multiple),2) AS roi_multiple FROM gold_ai_value "
       f"GROUP BY use_case ORDER BY roi_multiple DESC")
    ds("ai_tbl", "AI tokenomics",
       f"SELECT use_case, adoption_stage, token_cost_eur, estimated_value_eur, roi_multiple "
       f"FROM gold_ai_value ORDER BY estimated_value_eur DESC")
    ds("sup_top", "Top suppliers",
       f"SELECT supplier_name, SUM(spend_eur) AS spend_eur FROM gold_spend_by_supplier "
       f"GROUP BY supplier_name ORDER BY spend_eur DESC LIMIT 12")
    ds("s360", "Supplier 360",
       f"SELECT supplier_name, tier, primary_category, region, total_spend_eur, spend_share_pct, "
       f"asymmetry_flag, open_risks, customer_of_choice_score FROM gold_supplier_360 "
       f"ORDER BY total_spend_eur DESC")

    # ---------------- Page 1 — IT Cost Overview ----------------
    # (the builder created a default first page; rename it by using it directly)
    d.add_counter("kpi_spend", "spend_eur", "SUM", "Total IT spend (EUR)", third(0, 0))
    d.add_counter("kpi_suppliers", "supplier_id", "COUNT", "Active suppliers", third(1, 0))
    d.add_counter("kpi_expiring", "contract_id", "COUNT", "Contracts expiring < 180d", third(2, 0))
    d.add_line_chart("cat_year", "year", "spend_eur", "SUM", title="IT cost levels by category (2022–2026)",
                     position=full(3, 6), color_field="category")
    d.add_bar_chart("bu_total", "business_unit_name", "spend_eur", "SUM", "Spend by business unit",
                    half_l(9), colors=COLORS, sort_descending=True)
    d.add_pie_chart("region_total", "spend_eur", "region", "SUM", "Spend by country", half_r(9))

    # ---------------- Page 2 — Spend per Application ----------------
    d.add_page("Spend per Application")
    d.add_bar_chart("top_apps", "application_name", "spend_eur", "SUM",
                    "Top applications by spend (per-application, not per-supplier)",
                    full(0, 7), colors=COLORS, sort_descending=True)
    d.add_bar_chart("app_by_cat", "category", "spend_eur", "SUM", "Application spend by category",
                    half_l(7), colors=COLORS, sort_descending=True)
    d.add_bar_chart("app_by_crit", "criticality", "spend_eur", "SUM", "Application spend by criticality",
                    half_r(7), colors=COLORS, sort_descending=True)
    d.add_table("top_apps", [
        {"field": "application_name", "title": "Application", "type": "string"},
        {"field": "business_unit_name", "title": "Business unit", "type": "string"},
        {"field": "category", "title": "Category", "type": "string"},
        {"field": "criticality", "title": "Criticality", "type": "string"},
        {"field": "spend_eur", "title": "Spend (EUR)", "type": "float", "format": "#,##0"},
    ], "Top applications", full(13, 6))

    # ---------------- Page 3 — Forecast & Workload ----------------
    d.add_page("Forecast & Workload")
    d.add_line_chart("fc_cat", "ds", "yhat", "SUM", time_grain="MONTH",
                     title="Spend forecast by category (workload per category)",
                     position=full(0, 6), color_field="group_value")
    d.add_line_chart("fc_bu", "ds", "yhat", "SUM", time_grain="MONTH",
                     title="Spend forecast by business unit (workload per unit)",
                     position=full(6, 6), color_field="group_value")
    d.add_bar_chart("fc_next12", "group_value", "forecast_eur", "SUM",
                    "Forecast spend, next 18 months (category & total)",
                    full(12, 6), colors=COLORS, sort_descending=True)

    # ---------------- Page 4 — Risk & Compliance ----------------
    d.add_page("Risk & Compliance")
    d.add_bar_chart("risk_domain", "risk_domain", "open_items", "SUM", "Open risk items by domain",
                    half_l(0), colors=COLORS, sort_descending=True)
    d.add_bar_chart("risk_framework", "regulatory_framework", "assessments", "SUM",
                    "Risk assessments by regulatory framework (DORA, NIS2, GDPR, …)",
                    half_r(0), colors=COLORS, sort_descending=True)
    d.add_bar_chart("risk_time", "risk_domain", "avg_days", "SUM",
                    "Avg days to complete assessment (time-to-contract)",
                    half_l(6), colors=COLORS, sort_descending=True)
    d.add_table("risk_tbl", [
        {"field": "risk_domain", "title": "Domain", "type": "string"},
        {"field": "risk_rating", "title": "Rating", "type": "string"},
        {"field": "assessments", "title": "Assessments", "type": "integer"},
        {"field": "suppliers", "title": "Suppliers", "type": "integer"},
        {"field": "open_items", "title": "Open", "type": "integer"},
    ], "Risk assessments", half_r(6))

    # ---------------- Page 5 — AI Value & Tokenomics ----------------
    d.add_page("AI Value & Tokenomics")
    d.add_counter("ai_cost", "token_cost_eur", "SUM", "Total token cost (EUR)", third(0, 0))
    d.add_counter("ai_value", "estimated_value_eur", "SUM", "Estimated value (EUR)", third(1, 0))
    d.add_bar_chart("ai_by_usecase", "use_case", "estimated_value_eur", "SUM",
                    "Estimated business value by AI use case", half_l(3), colors=COLORS, sort_descending=True)
    d.add_bar_chart("ai_by_usecase", "use_case", "token_cost_eur", "SUM",
                    "Token cost by AI use case", half_r(3), colors=COLORS, sort_descending=True)
    d.add_bar_chart("ai_roi", "use_case", "roi_multiple", "SUM",
                    "ROI multiple by AI use case (value ÷ token cost)", half_l(9), colors=COLORS, sort_descending=True)
    d.add_table("ai_tbl", [
        {"field": "use_case", "title": "Use case", "type": "string"},
        {"field": "adoption_stage", "title": "Stage", "type": "string"},
        {"field": "token_cost_eur", "title": "Token cost (EUR)", "type": "float", "format": "#,##0"},
        {"field": "estimated_value_eur", "title": "Value (EUR)", "type": "float", "format": "#,##0"},
        {"field": "roi_multiple", "title": "ROI ×", "type": "float", "format": "#,##0.00"},
    ], "AI tokenomics", half_r(9))

    # ---------------- Page 6 — Suppliers & Sourcing ----------------
    d.add_page("Suppliers & Sourcing")
    d.add_bar_chart("sup_top", "supplier_name", "spend_eur", "SUM", "Top suppliers by spend",
                    half_l(0), colors=COLORS, sort_descending=True)
    d.add_pie_chart("sup_region", "total_spend_eur", "region", "SUM", "Spend by vendor HQ region (sovereignty view)", half_r(0))
    d.add_scatter_plot("s360", "spend_share_pct", "customer_of_choice_score",
                       title="Supplier asymmetry: concentration vs customer-of-choice",
                       position=full(6, 7), color_field="asymmetry_flag", colors=COLORS)
    d.add_table("s360", [
        {"field": "supplier_name", "title": "Supplier", "type": "string"},
        {"field": "tier", "title": "Tier", "type": "string"},
        {"field": "primary_category", "title": "Category", "type": "string"},
        {"field": "region", "title": "Region", "type": "string"},
        {"field": "total_spend_eur", "title": "Spend (EUR)", "type": "float", "format": "#,##0"},
        {"field": "spend_share_pct", "title": "Share %", "type": "float", "format": "#,##0.0"},
        {"field": "asymmetry_flag", "title": "Relationship", "type": "string"},
        {"field": "open_risks", "title": "Open risks", "type": "integer"},
        {"field": "customer_of_choice_score", "title": "Customer-of-choice", "type": "integer"},
    ], "Supplier 360 — concentration, asymmetry & sourcing", full(13, 7))

    return d


def main() -> None:
    d = build()
    OUT.write_text(d.to_json())
    print(f"Wrote {OUT.relative_to(OUT.parents[1])}  ({len(d.pages)} pages, {len(d.datasets)} datasets)")


if __name__ == "__main__":
    main()
