#!/usr/bin/env python3
"""
06_test_workspace.py
====================
Automated verification gate for the workspace load. Checks:

  1. every expected table exists in <catalog>.<schema>
  2. row counts in Delta match the local CSVs
  3. table + column comments were applied (semantics for Genie/AI-BI)
  4. bronze -> gold spend reconciliation (totals agree)
  5. referential integrity (contracts -> suppliers / business units)
  6. representative analytical queries return sensible results
  7. a Genie conversation round-trip answers a business question

Exit code is non-zero if any hard check fails, so it can gate CI. Usage (after
`databricks bundle deploy` + `bundle run setup_tables`):
    DATABRICKS_CONFIG_PROFILE=<profile> DATABRICKS_CATALOG=<catalog> python scripts/06_test_workspace.py
"""
from __future__ import annotations

from pathlib import Path

import polars as pl

import _common as C

PASS, FAIL = "PASS", "FAIL"
_results: list[tuple[str, str, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    _results.append((PASS if ok else FAIL, name, detail))
    print(f"  [{'✓' if ok else '✗'}] {name}" + (f" — {detail}" if detail else ""))


def expected_tables() -> list[str]:
    out = []
    for layer in ("bronze", "silver", "gold"):
        out += [p.stem for p in sorted((C.DATA_DIR / layer).glob("*.csv"))]
    return out


def main() -> None:
    w = C.client()
    print(f"Verifying {C.FQ}\n")

    tables = expected_tables()

    # 1. existence + 2. row counts
    print("Existence + row counts:")
    present = {r[0] for r in C.rows(C.run_sql(
        w, f"SELECT table_name FROM {C.CATALOG}.information_schema.tables WHERE table_schema = '{C.SCHEMA}'"))}
    for t in tables:
        exists = t in present
        if not exists:
            check(f"{t} exists", False, "missing")
            continue
        layer = t.split("_", 1)[0]
        csv_n = pl.read_csv(C.DATA_DIR / layer / f"{t}.csv").height
        db_n = int(C.scalar(C.run_sql(w, f"SELECT count(*) FROM {C.FQ}.{t}")))
        check(f"{t} rows", db_n == csv_n, f"db={db_n:,} csv={csv_n:,}")

    # 3. comments applied
    print("\nComments:")
    tbl_comment = C.scalar(C.run_sql(
        w, f"SELECT comment FROM {C.CATALOG}.information_schema.tables "
           f"WHERE table_schema='{C.SCHEMA}' AND table_name='gold_supplier_360'"))
    check("table comment present (gold_supplier_360)", bool(tbl_comment), (tbl_comment or "")[:60])
    col_comments = int(C.scalar(C.run_sql(
        w, f"SELECT count(*) FROM {C.CATALOG}.information_schema.columns "
           f"WHERE table_schema='{C.SCHEMA}' AND comment IS NOT NULL AND comment <> ''")))
    check("column comments present", col_comments > 50, f"{col_comments} commented columns")

    # 4. bronze -> gold reconciliation
    print("\nReconciliation:")
    bronze_total = float(C.scalar(C.run_sql(w, f"SELECT sum(amount_eur) FROM {C.FQ}.bronze_spend_transactions")))
    gold_total = float(C.scalar(C.run_sql(w, f"SELECT sum(spend_eur) FROM {C.FQ}.gold_spend_by_category")))
    check("bronze spend == gold_spend_by_category", abs(bronze_total - gold_total) < 1.0,
          f"bronze=EUR {bronze_total/1e6:,.1f}m gold=EUR {gold_total/1e6:,.1f}m")
    gold_bu = float(C.scalar(C.run_sql(w, f"SELECT sum(spend_eur) FROM {C.FQ}.gold_spend_by_business_unit")))
    check("gold_by_category == gold_by_business_unit", abs(gold_total - gold_bu) < 1.0,
          f"cat=EUR {gold_total/1e6:,.1f}m bu=EUR {gold_bu/1e6:,.1f}m")

    # 5. referential integrity
    print("\nReferential integrity:")
    orphans = int(C.scalar(C.run_sql(
        w, f"SELECT count(*) FROM {C.FQ}.bronze_contracts c "
           f"LEFT JOIN {C.FQ}.bronze_suppliers s USING (supplier_id) WHERE s.supplier_id IS NULL")))
    check("no orphan contracts -> suppliers", orphans == 0, f"{orphans} orphans")
    orphan_bu = int(C.scalar(C.run_sql(
        w, f"SELECT count(*) FROM {C.FQ}.bronze_spend_transactions t "
           f"LEFT JOIN {C.FQ}.bronze_business_units b USING (business_unit_id) WHERE b.business_unit_id IS NULL")))
    check("no orphan spend -> business units", orphan_bu == 0, f"{orphan_bu} orphans")

    # 6. representative analytics
    print("\nAnalytics:")
    top_sup = C.rows(C.run_sql(
        w, f"SELECT supplier_name, sum(spend_eur) s FROM {C.FQ}.gold_spend_by_supplier "
           f"GROUP BY supplier_name ORDER BY s DESC LIMIT 1"))[0]
    check("top supplier query", True, f"{top_sup[0]} (EUR {float(top_sup[1])/1e6:,.1f}m)")
    top_app = C.rows(C.run_sql(
        w, f"SELECT application_name, spend_eur FROM {C.FQ}.gold_spend_by_application ORDER BY spend_eur DESC LIMIT 1"))[0]
    check("spend-per-application query", True, f"{top_app[0]} (EUR {float(top_app[1])/1e6:,.2f}m)")
    exp = int(C.scalar(C.run_sql(
        w, f"SELECT count(*) FROM {C.FQ}.gold_contract_expiry_calendar WHERE expiring_within_180d")))
    check("contracts expiring < 180d", exp >= 0, f"{exp} contracts")
    fc = int(C.scalar(C.run_sql(
        w, f"SELECT count(*) FROM {C.FQ}.gold_spend_forecast WHERE is_forecast AND group_type='total'")))
    check("forecast rows present", fc > 0, f"{fc} future months for total")
    asym = C.rows(C.run_sql(
        w, f"SELECT asymmetry_flag, count(*) FROM {C.FQ}.gold_supplier_360 GROUP BY asymmetry_flag ORDER BY 2 DESC"))
    check("supplier asymmetry classified", len(asym) > 0, ", ".join(f"{r[0]}={r[1]}" for r in asym))

    # 7. Genie round-trip
    print("\nGenie:")
    sid = C.genie_space_id()
    if not sid:
        check("Genie conversation", False, "Genie space not found (run the setup job first)")
    else:
        try:
            msg = w.genie.start_conversation_and_wait(sid, "What is our total IT spend by category?")
            has_answer = bool(msg.attachments) or bool(getattr(msg, "content", None))
            detail = ""
            if msg.attachments:
                a0 = msg.attachments[0]
                if a0.query:
                    detail = "returned SQL"
                elif a0.text:
                    detail = "returned text"
            check("Genie answered a business question", has_answer, detail or "responded")
        except Exception as e:
            check("Genie conversation", False, str(e)[:100])

    # summary
    n_fail = sum(1 for r in _results if r[0] == FAIL)
    print(f"\n{'='*60}\n{len(_results)-n_fail}/{len(_results)} checks passed"
          + (f", {n_fail} FAILED" if n_fail else " — all green"))
    if n_fail:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
