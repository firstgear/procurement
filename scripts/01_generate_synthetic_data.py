#!/usr/bin/env python3
"""
01_generate_synthetic_data.py
=============================
Generate synthetic IT-procurement data for a *fictional* regulated Benelux financial
institution (default: "Scaldis Bank Group", see ``persona.py``) and materialise it as a
local medallion (bronze / silver / gold) of CSV files under ``data/``.

Design goals
------------
* Reproducible (fixed seed) so the frontend, forecast and workspace load are stable.
* Realistic: suppliers are real vendors that were placed in the *Leaders* quadrant of a
  recent Gartner Magic Quadrant (spread across hosting, applications, security and
  services). All spend, contracts, risk ratings and relationships are **synthetic**.
* Themed around common procurement pain points in regulated financial services:
    - spend per *application* (not just per supplier)
    - spend forecasting per business unit and in total
    - third-party / ICT risk in contracting (DORA, EBA outsourcing, NIS2, GDPR, AI Act)
    - asymmetrical supplier relationships (sole-source / concentration / customer-of-choice)
    - AI / GenAI tokenomics (cost vs proven value)

Pure-Python + Polars (no Spark) so it runs anywhere. Silver and Gold are *derived* from
Bronze in this same script so the medallion lineage is explicit and re-runnable.
``gold_spend_forecast`` is produced separately by ``02_build_forecast.py`` (Prophet).
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import polars as pl

# --------------------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------------------
SEED = 42
rng = np.random.default_rng(SEED)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
BRONZE, SILVER, GOLD = DATA_DIR / "bronze", DATA_DIR / "silver", DATA_DIR / "gold"
for d in (BRONZE, SILVER, GOLD):
    d.mkdir(parents=True, exist_ok=True)

# Monthly spend history window (Prophet forecasts forward from here)
HISTORY_START = dt.date(2022, 1, 1)
HISTORY_END = dt.date(2026, 6, 1)  # "as-of" date of the demo

CATEGORIES = ["IT Applications", "IT Services", "IT Hosting", "IT Security"]

# FX -> EUR (illustrative fixed rates for the demo)
FX_TO_EUR = {"EUR": 1.00, "USD": 0.92, "GBP": 1.17, "CHF": 1.04}

# --------------------------------------------------------------------------------------
# Reference data
# --------------------------------------------------------------------------------------
# Fictional Benelux universal bank: Brussels HQ, Dutch subsidiary, Luxembourg private bank.
BUSINESS_UNITS = [
    # bu_name, segment, country, region, currency, it_fte
    ("Retail Banking Belgium",          "Retail Banking",       "Belgium",     "Belgium",     "EUR", 480),
    ("Retail Banking Netherlands",      "Retail Banking",       "Netherlands", "Netherlands", "EUR", 360),
    ("Digital Bank (NL)",               "Retail Banking",       "Netherlands", "Netherlands", "EUR", 220),
    ("SME & Corporate Banking",         "Corporate Banking",    "Belgium",     "Belgium",     "EUR", 290),
    ("Private Banking & Wealth (LU)",   "Wealth Management",    "Luxembourg",  "Luxembourg",  "EUR", 130),
    ("Payments & Cards",                "Payments",             "Belgium",     "Belgium",     "EUR", 210),
    ("Markets & Treasury",              "Markets",              "Belgium",     "Belgium",     "EUR", 150),
    ("Leasing & Consumer Finance",      "Consumer Finance",     "Netherlands", "Netherlands", "EUR", 95),
    ("Group Operations & Technology",   "Group Functions",      "Belgium",     "Belgium",     "EUR", 650),
    ("Group Risk, Compliance & Finance", "Group Functions",     "Belgium",     "Belgium",     "EUR", 170),
]

# Suppliers -- vendors named as a Leader in a recent Gartner Magic Quadrant (illustrative;
# Leader placement changes per edition -- see README disclaimer). All commercial data is synthetic.
# name, primary_category, hq_country, region, tier, sole_source, alternatives, esg(A-E), founded, gartner_mq
SUPPLIERS = [
    # --- IT Hosting / infrastructure ---
    ("AWS",                 "IT Hosting",      "United States",  "Americas", "Strategic", False, 3, "B", 2006, "Strategic Cloud Platform Services"),
    ("Microsoft Azure",     "IT Hosting",      "United States",  "Americas", "Strategic", False, 3, "B", 2010, "Strategic Cloud Platform Services"),
    ("Google Cloud",        "IT Hosting",      "United States",  "Americas", "Preferred", False, 3, "A", 2008, "Strategic Cloud Platform Services"),
    ("Oracle Cloud Infrastructure", "IT Hosting", "United States", "Americas", "Preferred", False, 3, "C", 2016, "Strategic Cloud Platform Services"),
    ("Dell Technologies",   "IT Hosting",      "United States",  "Americas", "Preferred", False, 3, "C", 1984, "Enterprise Storage Platforms"),
    ("NetApp",              "IT Hosting",      "United States",  "Americas", "Preferred", False, 3, "B", 1992, "Enterprise Storage Platforms"),
    ("Pure Storage",        "IT Hosting",      "United States",  "Americas", "Tactical",  False, 3, "A", 2009, "Enterprise Storage Platforms"),
    ("HPE (Aruba)",         "IT Hosting",      "United States",  "Americas", "Preferred", False, 2, "B", 2015, "Enterprise Wired and Wireless LAN Infrastructure"),
    ("Juniper Networks",    "IT Hosting",      "United States",  "Americas", "Tactical",  False, 2, "B", 1996, "Enterprise Wired and Wireless LAN Infrastructure"),
    # --- IT Applications ---
    ("Microsoft",           "IT Applications", "United States",  "Americas", "Strategic", True,  1, "B", 1975, "Unified Communications as a Service"),
    ("SAP",                 "IT Applications", "Germany",        "EMEA",     "Strategic", True,  1, "B", 1972, "Cloud ERP for Service-Centric Enterprises"),
    ("Workday",             "IT Applications", "United States",  "Americas", "Preferred", False, 2, "A", 2005, "Cloud HCM Suites for 1,000+ Employee Enterprises"),
    ("Salesforce",          "IT Applications", "United States",  "Americas", "Strategic", False, 2, "A", 1999, "Sales Force Automation Platforms"),
    ("ServiceNow",          "IT Applications", "United States",  "Americas", "Strategic", True,  1, "B", 2004, "Enterprise Low-Code Application Platforms"),
    ("Databricks",          "IT Applications", "United States",  "Americas", "Preferred", False, 2, "A", 2013, "Data Science and Machine Learning Platforms"),
    ("Informatica",         "IT Applications", "United States",  "Americas", "Preferred", False, 2, "B", 1993, "Integration Platform as a Service"),
    ("Boomi",               "IT Applications", "United States",  "Americas", "Tactical",  False, 3, "B", 2000, "Integration Platform as a Service"),
    ("Atlassian",           "IT Applications", "Australia",      "APAC",     "Preferred", False, 3, "B", 2002, "DevOps Platforms"),
    ("GitLab",              "IT Applications", "United States",  "Americas", "Tactical",  False, 3, "A", 2014, "DevOps Platforms"),
    ("OutSystems",          "IT Applications", "Portugal",       "EMEA",     "Preferred", True,  1, "B", 2001, "Enterprise Low-Code Application Platforms"),
    ("Mendix",              "IT Applications", "Netherlands",    "EMEA",     "Tactical",  False, 2, "A", 2005, "Enterprise Low-Code Application Platforms"),
    ("Appian",              "IT Applications", "United States",  "Americas", "Niche",     False, 3, "B", 1999, "Enterprise Low-Code Application Platforms"),
    ("Genesys",             "IT Applications", "United States",  "Americas", "Preferred", False, 2, "C", 1990, "Contact Center as a Service"),
    ("NiCE",                "IT Applications", "Israel",         "EMEA",     "Tactical",  False, 2, "B", 1986, "Contact Center as a Service"),
    ("Zoom",                "IT Applications", "United States",  "Americas", "Tactical",  False, 3, "B", 2011, "Unified Communications as a Service"),
    ("Coupa",               "IT Applications", "United States",  "Americas", "Preferred", False, 2, "B", 2006, "Source-to-Pay Suites"),
    ("Ivalua",              "IT Applications", "France",         "EMEA",     "Niche",     False, 3, "A", 2000, "Source-to-Pay Suites"),
    ("Sirion",              "IT Applications", "United States",  "Americas", "Niche",     False, 3, "B", 2012, "Contract Life Cycle Management"),
    ("Qlik",                "IT Applications", "United States",  "Americas", "Tactical",  False, 3, "B", 1993, "Analytics and BI Platforms"),
    ("Datadog",             "IT Applications", "United States",  "Americas", "Preferred", False, 3, "B", 2010, "Observability Platforms"),
    ("Dynatrace",           "IT Applications", "United States",  "Americas", "Tactical",  False, 3, "B", 2005, "Observability Platforms"),
    # --- IT Security ---
    ("CrowdStrike",         "IT Security",     "United States",  "Americas", "Preferred", False, 3, "A", 2011, "Endpoint Protection Platforms"),
    ("SentinelOne",         "IT Security",     "United States",  "Americas", "Tactical",  False, 3, "B", 2013, "Endpoint Protection Platforms"),
    ("Palo Alto Networks",  "IT Security",     "United States",  "Americas", "Preferred", False, 3, "B", 2005, "Security Service Edge"),
    ("Zscaler",             "IT Security",     "United States",  "Americas", "Preferred", False, 2, "B", 2007, "Security Service Edge"),
    ("Netskope",            "IT Security",     "United States",  "Americas", "Tactical",  False, 2, "B", 2012, "Security Service Edge"),
    ("Fortinet",            "IT Security",     "United States",  "Americas", "Preferred", False, 3, "C", 2000, "Enterprise Wired and Wireless LAN Infrastructure"),
    ("Okta",                "IT Security",     "United States",  "Americas", "Preferred", False, 3, "B", 2009, "Access Management"),
    ("Ping Identity",       "IT Security",     "United States",  "Americas", "Tactical",  False, 3, "B", 2002, "Access Management"),
    ("CyberArk",            "IT Security",     "Israel",         "EMEA",     "Preferred", True,  1, "B", 1999, "Privileged Access Management"),
    ("BeyondTrust",         "IT Security",     "United States",  "Americas", "Niche",     False, 2, "B", 1985, "Privileged Access Management"),
    ("Splunk",              "IT Security",     "United States",  "Americas", "Preferred", True,  1, "B", 2003, "Security Information and Event Management"),
    # --- IT Services ---
    ("Accenture",           "IT Services",     "Ireland",        "EMEA",     "Strategic", False, 3, "A", 1989, "Public Cloud IT Transformation Services"),
    ("Capgemini",           "IT Services",     "France",         "EMEA",     "Strategic", False, 3, "B", 1967, "Public Cloud IT Transformation Services"),
    ("Deloitte",            "IT Services",     "United Kingdom", "EMEA",     "Preferred", False, 3, "B", 1845, "Public Cloud IT Transformation Services"),
    ("TCS",                 "IT Services",     "India",          "APAC",     "Strategic", False, 3, "B", 1968, "Public Cloud IT Transformation Services"),
    ("Infosys",             "IT Services",     "India",          "APAC",     "Preferred", False, 3, "B", 1981, "Public Cloud IT Transformation Services"),
    ("Cognizant",           "IT Services",     "United States",  "Americas", "Preferred", False, 3, "B", 1994, "Public Cloud IT Transformation Services"),
]

# Procurement owners -- fictional Belgian / Dutch names (any match to a real person is coincidental).
PROCUREMENT_OWNERS = [
    "Lotte Verbeke", "Thomas Janssens", "Sanne de Vries", "Pieter Claes", "Elise Dubois",
    "Bram Willems", "Nora El Amrani", "Jeroen Bakker", "Camille Lambert", "Daan Smit",
    "Ines Peeters", "Maxime Renard", "Femke Visser", "Arnaud Lejeune", "Yara Hendriks",
]
# Category leads own the strategic platform vendors (drives a "key-person" talking point).
OWNER_OVERRIDES = {"Databricks": "Lotte Verbeke", "ServiceNow": "Lotte Verbeke",
                   "SAP": "Lotte Verbeke", "Microsoft": "Thomas Janssens",
                   "Microsoft Azure": "Thomas Janssens", "AWS": "Thomas Janssens"}

CONTRACT_TYPE_BY_CAT = {
    "IT Applications": ["SaaS subscription", "Software license", "Support & maintenance"],
    "IT Services":     ["Professional services", "Managed service", "Staff augmentation"],
    "IT Hosting":      ["Cloud consumption", "Hosting & infrastructure", "Software license"],
    "IT Security":     ["SaaS subscription", "Managed service", "Software license"],
}
COST_TYPE_BY_CAT = {
    "IT Applications": ["Subscription", "License", "Support"],
    "IT Services":     ["Professional services", "Managed service"],
    "IT Hosting":      ["Usage", "Hosting", "License"],
    "IT Security":     ["Subscription", "Managed service", "License"],
}
RISK_DOMAINS = ["Cyber security", "ICT third-party risk (DORA)", "Data privacy (GDPR)",
                "Financial viability", "Concentration", "ESG / Responsible procurement",
                "Business continuity / exit"]
REG_FRAMEWORKS = ["DORA", "EBA Outsourcing Guidelines", "NIS2", "GDPR", "EU AI Act", "ISO 27001"]
AI_USE_CASES = ["KYC / AML screening", "Credit decisioning copilot", "Contract analysis",
                "Customer service assistant", "Payment fraud detection", "Document intelligence",
                "Code generation", "Complaint triage", "Spend analytics"]
MODEL_FAMILIES = ["Claude", "GPT-class", "Gemini", "Llama (self-hosted)", "Mistral"]
HOSTING_MODELS = ["SaaS", "Public cloud", "Private cloud", "On-premise"]
DATA_CLASS = ["Public", "Internal", "Confidential", "Restricted"]
CRITICALITY = ["Critical", "High", "Medium", "Low"]
# Vendors through which GenAI tokens are consumed
AI_VENDORS = ["Microsoft Azure", "AWS", "Google Cloud", "Databricks"]


def tier_acv_range(tier: str) -> tuple[float, float]:
    return {"Strategic": (1.2e6, 7.0e6), "Preferred": (3.0e5, 1.6e6),
            "Tactical": (1.5e5, 8.0e5), "Niche": (4.0e4, 3.0e5)}[tier]


# --------------------------------------------------------------------------------------
# Bronze
# --------------------------------------------------------------------------------------
def build_business_units() -> pl.DataFrame:
    rows = []
    for i, (name, seg, country, region, ccy, itfte) in enumerate(BUSINESS_UNITS, start=1):
        rows.append(dict(
            business_unit_id=f"BU{i:03d}", business_unit_name=name, segment=seg,
            country=country, region=region, local_currency=ccy, it_fte=itfte,
        ))
    return pl.DataFrame(rows)


def build_suppliers() -> pl.DataFrame:
    rows = []
    for i, (name, cat, hq, region, tier, sole, alts, esg, founded, mq) in enumerate(SUPPLIERS, start=1):
        rows.append(dict(
            supplier_id=f"SUP{i:03d}", supplier_name=name, primary_category=cat,
            hq_country=hq, region=region, tier=tier, is_sole_source=sole,
            market_alternatives=alts, esg_rating=esg, founded_year=founded,
            gartner_mq_leader=mq,
            relationship_since=int(rng.integers(2005, 2023)),
            diversity_owned=bool(rng.random() < 0.12),
        ))
    return pl.DataFrame(rows)


def _app_name(verbs: list[str], nouns: list[str]) -> str:
    noun = str(rng.choice(nouns))
    verb = str(rng.choice([v for v in verbs if v not in noun]))   # avoid "Core Core Banking"
    return f"{verb} {noun} {int(rng.integers(1, 9))}"


def build_applications(bus: pl.DataFrame, sups: pl.DataFrame, n: int = 180) -> pl.DataFrame:
    bu_ids = bus["business_unit_id"].to_list()
    # applications only for the three "asset" categories; services aren't app-bound
    app_sups = sups.filter(pl.col("primary_category") != "IT Services")
    sup_ids = app_sups["supplier_id"].to_list()
    sup_cat = dict(zip(app_sups["supplier_id"], app_sups["primary_category"]))
    verbs = ["Core", "Digital", "Cloud", "Data", "Secure", "Smart", "Unified", "Group", "Retail", "Open"]
    nouns = ["Core Banking", "Payments Hub", "CRM", "General Ledger", "Data Platform", "Identity",
             "Mobile Banking", "KYC Onboarding", "AML Monitoring", "Credit Decisioning", "Card Issuing",
             "Mortgage Origination", "Contact Center", "Regulatory Reporting", "Risk Engine",
             "Treasury", "Wealth Portal", "Lease Admin"]
    rows = []
    for i in range(1, n + 1):
        sup = sup_ids[int(rng.integers(0, len(sup_ids)))]
        cat = sup_cat[sup]
        bu = bu_ids[int(rng.integers(0, len(bu_ids)))]
        crit = str(rng.choice(CRITICALITY, p=[0.15, 0.35, 0.35, 0.15]))
        rows.append(dict(
            application_id=f"APP{i:04d}",
            application_name=_app_name(verbs, nouns),
            business_unit_id=bu, supplier_id=sup, category=cat, criticality=crit,
            hosting_model=str(rng.choice(HOSTING_MODELS, p=[0.45, 0.30, 0.15, 0.10])),
            data_classification=str(rng.choice(DATA_CLASS, p=[0.1, 0.35, 0.35, 0.2])),
            user_count=int(rng.integers(20, 8000)),
            go_live_year=int(rng.integers(2012, 2026)),
            contains_pii=bool(rng.random() < 0.55),
            ai_enabled=bool(rng.random() < 0.30),
        ))
    return pl.DataFrame(rows)


BU_NAME: dict[str, str] = {f"BU{i:03d}": b[0] for i, b in enumerate(BUSINESS_UNITS, start=1)}


def build_contracts(bus: pl.DataFrame, sups: pl.DataFrame, apps: pl.DataFrame,
                    n: int = 150):
    """Contract portfolio with renewal chains: ~88% of contracts that end before the as-of
    date are renewed into a follow-on contract (same supplier / BU / apps, 1-6% price uplift),
    so spend stays steady-state and renewal uplift becomes an analysable fact."""
    bu_ids = bus["business_unit_id"].to_list()
    sup_rows = sups.to_dicts()
    apps_by_sc: dict[tuple[str, str], list[str]] = {}
    for a in apps.iter_rows(named=True):
        apps_by_sc.setdefault((a["supplier_id"], a["category"]), []).append(a["application_id"])

    # strategic vendors carry more contracts (hyperscalers / platforms dominate real IT spend)
    tier_w = {"Strategic": 3.0, "Preferred": 1.6, "Tactical": 1.0, "Niche": 0.6}
    w = np.array([tier_w[s["tier"]] for s in sup_rows]); w = w / w.sum()
    as_of = HISTORY_END
    contracts, links = [], []  # links: contract_id -> application_id
    counter = [0]

    def add(sup, bu, start, acv, ccy, app_ids, renewal_of=None):
        counter[0] += 1
        cat = sup["primary_category"]
        term_years = int(rng.choice([1, 2, 3, 3, 4, 5]))
        end = dt.date(start.year + term_years, start.month, 1) - dt.timedelta(days=1)
        tcv = float(np.round(acv * term_years, -3))
        status = ("Expired" if end < as_of
                  else "In renewal" if end <= as_of + dt.timedelta(days=180)
                  else "Active")
        owner = OWNER_OVERRIDES.get(sup["supplier_name"],
                                    PROCUREMENT_OWNERS[int(rng.integers(0, len(PROCUREMENT_OWNERS)))])
        contract_id = f"CTR{counter[0]:04d}"
        bu_name = BU_NAME[bu]
        contracts.append(dict(
            contract_id=contract_id, contract_name=f"{sup['supplier_name']} - {cat} ({bu_name})",
            supplier_id=sup["supplier_id"], business_unit_id=bu, category=cat,
            contract_type=str(rng.choice(CONTRACT_TYPE_BY_CAT[cat])),
            start_date=start, end_date=end, term_years=term_years,
            acv_original=float(np.round(acv / FX_TO_EUR[ccy], 2)),
            tcv_original=float(np.round(tcv / FX_TO_EUR[ccy], 2)),
            acv_eur=acv, tcv_eur=tcv, currency=ccy,
            payment_terms_days=int(rng.choice([30, 30, 45, 60, 90, 120])),
            auto_renew=bool(rng.random() < 0.55),
            notice_period_days=int(rng.choice([30, 60, 90, 90, 180])),
            status=status, procurement_owner=owner,
            sole_source=sup["is_sole_source"], renewal_of=renewal_of,
        ))
        for app_id in app_ids:
            links.append(dict(contract_id=contract_id, application_id=str(app_id)))
        return contract_id, end

    for _ in range(n):
        sup = sup_rows[int(rng.choice(len(sup_rows), p=w))]
        cat = sup["primary_category"]
        bu = bu_ids[int(rng.integers(0, len(bu_ids)))]
        lo, hi = tier_acv_range(sup["tier"])
        acv = float(np.round(rng.uniform(lo, hi), -3))
        # most of the portfolio is in place from the start; some contracts are net-new later on
        offset = int(rng.integers(-1200, 0)) if rng.random() < 0.75 else int(rng.integers(0, 1500))
        start = (HISTORY_START + dt.timedelta(days=offset)).replace(day=1)
        # mostly EUR; US / UK vendors sometimes invoice in USD / GBP
        ccy = str(rng.choice(["EUR", "USD", "GBP"], p=[0.75, 0.2, 0.05])) \
            if sup["region"] != "EMEA" else str(rng.choice(["EUR", "GBP"], p=[0.92, 0.08]))
        pool = apps_by_sc.get((sup["supplier_id"], cat), [])
        app_ids = (list(rng.choice(pool, size=min(len(pool), int(rng.integers(1, 4))), replace=False))
                   if pool else [])
        cid, end = add(sup, bu, start, acv, ccy, app_ids)
        # renewal chain up to (and past) the as-of date
        while end < as_of and rng.random() < 0.88:
            acv = float(np.round(acv * rng.uniform(1.01, 1.06), -3))
            cid, end = add(sup, bu, end + dt.timedelta(days=1), acv, ccy, app_ids, renewal_of=cid)
    return pl.DataFrame(contracts), pl.DataFrame(links)


def build_spend_transactions(contracts: pl.DataFrame, links: pl.DataFrame) -> pl.DataFrame:
    """Spread each contract's ACV across its active months with trend + seasonality + noise."""
    months = pl.date_range(HISTORY_START, HISTORY_END, interval="1mo", eager=True).to_list()
    links_by_ctr: dict[str, list[str]] = {}
    for r in links.iter_rows(named=True):
        links_by_ctr.setdefault(r["contract_id"], []).append(r["application_id"])

    # per-category annual growth (cost pressure themes): hosting & apps rising, security rising fast, services flat
    growth = {"IT Applications": 0.06, "IT Services": 0.02, "IT Hosting": 0.11, "IT Security": 0.14}
    rows = []
    tid = 0
    for c in contracts.iter_rows(named=True):
        cat = c["category"]
        base_monthly = c["acv_eur"] / 12.0
        g = growth[cat]
        app_pool = links_by_ctr.get(c["contract_id"], [])
        for m in months:
            if not (c["start_date"] <= m <= c["end_date"]):
                continue
            years_elapsed = (m.year - HISTORY_START.year) + (m.month - 1) / 12.0
            trend = (1 + g) ** years_elapsed
            # mild seasonality: Q4 true-ups + summer dip; hosting usage peaks late year
            seasonal = 1.0 + 0.10 * np.sin((m.month / 12.0) * 2 * np.pi) + (0.08 if m.month == 12 else 0)
            noise = rng.normal(1.0, 0.06)
            amount_eur = float(np.round(base_monthly * trend * seasonal * max(noise, 0.4), 2))
            app_id = str(rng.choice(app_pool)) if app_pool else None
            tid += 1
            rows.append(dict(
                transaction_id=f"TXN{tid:07d}", transaction_date=m,
                contract_id=c["contract_id"], supplier_id=c["supplier_id"],
                business_unit_id=c["business_unit_id"], application_id=app_id,
                category=cat, cost_type=str(rng.choice(COST_TYPE_BY_CAT[cat])),
                currency=c["currency"],
                amount_original=float(np.round(amount_eur / FX_TO_EUR[c["currency"]], 2)),
                amount_eur=amount_eur,
                invoice_id=f"INV{tid:07d}",
                po_number=f"PO{int(rng.integers(100000, 999999))}",
            ))
    return pl.DataFrame(rows)


def build_risk_assessments(contracts: pl.DataFrame, sups: pl.DataFrame) -> pl.DataFrame:
    sup_ids = contracts["supplier_id"].unique().to_list()
    sole = dict(zip(sups["supplier_id"], sups["is_sole_source"]))
    rows = []
    aid = 0
    for sup in sup_ids:
        # 2-5 assessments per active supplier across domains
        for domain in rng.choice(RISK_DOMAINS, size=int(rng.integers(2, 6)), replace=False):
            aid += 1
            base = rng.integers(1, 6)
            # sole-source suppliers skew higher on concentration risk
            if domain == "Concentration" and sole.get(sup):
                base = max(base, 4)
            rating = {1: "Low", 2: "Low", 3: "Medium", 4: "High", 5: "Critical"}[int(base)]
            status = str(rng.choice(["Open", "In review", "Mitigated", "Accepted"],
                                    p=[0.2, 0.2, 0.45, 0.15]))
            rows.append(dict(
                assessment_id=f"RA{aid:05d}", supplier_id=sup,
                assessment_date=HISTORY_END - dt.timedelta(days=int(rng.integers(0, 540))),
                risk_domain=str(domain), risk_score=int(base), risk_rating=rating,
                status=status, regulatory_framework=str(rng.choice(REG_FRAMEWORKS)),
                reviewer=PROCUREMENT_OWNERS[int(rng.integers(0, len(PROCUREMENT_OWNERS)))],
                days_to_complete=int(rng.integers(5, 95)),
            ))
    return pl.DataFrame(rows)


def build_ai_usage(bus: pl.DataFrame, apps: pl.DataFrame, sups: pl.DataFrame) -> pl.DataFrame:
    ai_apps = apps.filter(pl.col("ai_enabled")).to_dicts()
    ai_vendor_ids = sups.filter(
        pl.col("supplier_name").is_in(AI_VENDORS)
    )["supplier_id"].to_list()
    months = pl.date_range(dt.date(2024, 1, 1), HISTORY_END, interval="1mo", eager=True).to_list()
    rows = []
    rid = 0
    for a in ai_apps:
        use_case = str(rng.choice(AI_USE_CASES))
        vendor = str(rng.choice(ai_vendor_ids))
        stage_start = rng.integers(0, len(months) // 2)
        for idx, m in enumerate(months):
            if idx < stage_start:
                continue
            ramp = (idx - stage_start + 1)
            tokens = int(rng.normal(1_200_000, 250_000) * ramp)
            tokens = max(tokens, 50_000)
            cost = float(np.round(tokens / 1000 * rng.uniform(0.002, 0.010), 2))
            value = float(np.round(cost * rng.uniform(1.5, 6.0), 2))  # efficiency gains > token cost
            stage = "Pilot" if ramp <= 2 else "Scaling" if ramp <= 6 else "Production"
            rid += 1
            rows.append(dict(
                usage_id=f"AI{rid:06d}", month=m, application_id=a["application_id"],
                business_unit_id=a["business_unit_id"], supplier_id=vendor,
                use_case=use_case, model_family=str(rng.choice(MODEL_FAMILIES)),
                tokens_consumed=tokens, token_cost_eur=cost,
                estimated_value_eur=value, adoption_stage=stage,
            ))
    return pl.DataFrame(rows)


# --------------------------------------------------------------------------------------
# Silver  (clean / conform / join / EUR-normalise / derive)
# --------------------------------------------------------------------------------------
def build_silver(bronze: dict[str, pl.DataFrame]) -> dict[str, pl.DataFrame]:
    bus, sups = bronze["business_units"], bronze["suppliers"]
    contracts, apps = bronze["contracts"], bronze["applications"]
    spend, risk = bronze["spend_transactions"], bronze["risk_assessments"]
    as_of = HISTORY_END

    silver_contracts = (
        contracts
        .join(sups.select("supplier_id", "supplier_name", "tier", "region", "esg_rating"),
              on="supplier_id", how="left")
        .join(bus.select("business_unit_id", "business_unit_name", "segment", "country"),
              on="business_unit_id", how="left")
        .with_columns(
            days_to_expiry=(pl.col("end_date") - pl.lit(as_of)).dt.total_days().cast(pl.Int64),
            expiring_within_180d=((pl.col("end_date") - pl.lit(as_of)).dt.total_days().cast(pl.Int64) <= 180)
                                 & ((pl.col("end_date") - pl.lit(as_of)).dt.total_days().cast(pl.Int64) >= 0),
        )
    )

    silver_spend = (
        spend
        .join(sups.select("supplier_id", "supplier_name", "tier"), on="supplier_id", how="left")
        .join(bus.select("business_unit_id", "business_unit_name", "segment", "region"),
              on="business_unit_id", how="left")
        .join(apps.select("application_id", "application_name", "criticality"),
              on="application_id", how="left")
        .with_columns(
            year=pl.col("transaction_date").dt.year(),
            month_num=pl.col("transaction_date").dt.month(),
        )
    )

    # supplier rollups (spend + risk + concentration)
    spend_by_sup = spend.group_by("supplier_id").agg(
        total_spend_eur=pl.col("amount_eur").sum(),
        transaction_count=pl.len(),
    )
    total_spend = float(spend["amount_eur"].sum())
    risk_by_sup = risk.group_by("supplier_id").agg(
        max_risk_score=pl.col("risk_score").max(),
        open_risks=(pl.col("status").is_in(["Open", "In review"])).sum(),
        avg_risk_score=pl.col("risk_score").mean().round(2),
    )
    contracts_by_sup = contracts.group_by("supplier_id").agg(
        contract_count=pl.len(),
        avg_payment_terms=pl.col("payment_terms_days").mean().round(0),
    )
    silver_suppliers = (
        sups
        .join(spend_by_sup, on="supplier_id", how="left")
        .join(risk_by_sup, on="supplier_id", how="left")
        .join(contracts_by_sup, on="supplier_id", how="left")
        .with_columns(
            total_spend_eur=pl.col("total_spend_eur").fill_null(0.0),
            contract_count=pl.col("contract_count").fill_null(0),
            open_risks=pl.col("open_risks").fill_null(0),
            spend_share_pct=(pl.col("total_spend_eur").fill_null(0.0) / total_spend * 100).round(2),
        )
        .with_columns(
            # customer-of-choice proxy: faster payment + strong ESG = we are easier to work with
            customer_of_choice_score=(
                (pl.lit(120) - pl.col("avg_payment_terms").fill_null(60)) / 90 * 50
                + pl.when(pl.col("esg_rating").is_in(["A", "B"])).then(30).otherwise(10)
                + pl.when(pl.col("tier") == "Strategic").then(20).otherwise(10)
            ).round(0).clip(0, 100),
        )
    )

    silver_applications = (
        apps
        .join(sups.select("supplier_id", "supplier_name", "tier"), on="supplier_id", how="left")
        .join(bus.select("business_unit_id", "business_unit_name", "region"),
              on="business_unit_id", how="left")
        .join(spend.group_by("application_id").agg(app_spend_eur=pl.col("amount_eur").sum()),
              on="application_id", how="left")
        .with_columns(app_spend_eur=pl.col("app_spend_eur").fill_null(0.0))
    )

    silver_risk = (
        risk
        .join(sups.select("supplier_id", "supplier_name", "tier", "is_sole_source"),
              on="supplier_id", how="left")
    )

    return dict(contracts=silver_contracts, spend=silver_spend, suppliers=silver_suppliers,
                applications=silver_applications, risk=silver_risk)


# --------------------------------------------------------------------------------------
# Gold  (metric-ready aggregates)
# --------------------------------------------------------------------------------------
def build_gold(silver: dict[str, pl.DataFrame], bronze: dict[str, pl.DataFrame]) -> dict[str, pl.DataFrame]:
    spend = silver["spend"]

    gold_spend_by_category = spend.group_by(["category", "year"]).agg(
        spend_eur=pl.col("amount_eur").sum().round(2), transactions=pl.len()
    ).sort(["category", "year"])

    gold_spend_by_business_unit = spend.group_by(["business_unit_name", "segment", "region", "year"]).agg(
        spend_eur=pl.col("amount_eur").sum().round(2)
    ).sort(["business_unit_name", "year"])

    gold_spend_by_supplier = spend.group_by(["supplier_name", "tier", "year"]).agg(
        spend_eur=pl.col("amount_eur").sum().round(2), transactions=pl.len()
    ).sort(["year", "spend_eur"], descending=[False, True])

    gold_spend_by_application = (
        spend.filter(pl.col("application_id").is_not_null())
        .group_by(["application_id", "application_name", "business_unit_name", "category", "criticality"])
        .agg(spend_eur=pl.col("amount_eur").sum().round(2))
        .sort("spend_eur", descending=True)
    )

    gold_supplier_360 = silver["suppliers"].select(
        "supplier_id", "supplier_name", "primary_category", "gartner_mq_leader", "region", "tier",
        "is_sole_source", "market_alternatives", "esg_rating", "total_spend_eur",
        "spend_share_pct", "contract_count", "avg_payment_terms", "avg_risk_score",
        "max_risk_score", "open_risks", "customer_of_choice_score",
    ).with_columns(
        # asymmetry flag: high spend share AND sole source / few alternatives = supplier-dominant risk
        asymmetry_flag=pl.when(
            (pl.col("is_sole_source")) | (pl.col("market_alternatives") <= 1)
        ).then(pl.lit("Supplier-dominant"))
        .when(pl.col("spend_share_pct") < 0.5)
        .then(pl.lit("Buyer-dominant"))
        .otherwise(pl.lit("Balanced")),
    ).sort("total_spend_eur", descending=True)

    gold_contract_expiry_calendar = silver["contracts"].select(
        "contract_id", "contract_name", "supplier_name", "business_unit_name", "category",
        "contract_type", "end_date", "days_to_expiry", "expiring_within_180d",
        "acv_eur", "tcv_eur", "auto_renew", "notice_period_days", "status",
        "procurement_owner", "sole_source", "renewal_of",
    ).sort("end_date")

    gold_risk_summary = silver["risk"].group_by(["risk_domain", "risk_rating"]).agg(
        assessments=pl.len(),
        suppliers=pl.col("supplier_id").n_unique(),
        open_items=(pl.col("status").is_in(["Open", "In review"])).sum(),
    ).sort(["risk_domain", "risk_rating"])

    ai = bronze["ai_usage"]
    gold_ai_value = (
        ai.join(bronze["business_units"].select("business_unit_id", "business_unit_name"),
                on="business_unit_id", how="left")
        .group_by(["use_case", "adoption_stage"])
        .agg(
            tokens=pl.col("tokens_consumed").sum(),
            token_cost_eur=pl.col("token_cost_eur").sum().round(2),
            estimated_value_eur=pl.col("estimated_value_eur").sum().round(2),
        )
        .with_columns(roi_multiple=(pl.col("estimated_value_eur") / pl.col("token_cost_eur")).round(2))
        .sort("estimated_value_eur", descending=True)
    )

    # monthly series used as the Prophet input by 02_build_forecast.py
    gold_spend_monthly = spend.group_by(["transaction_date", "category", "business_unit_name"]).agg(
        spend_eur=pl.col("amount_eur").sum().round(2)
    ).sort("transaction_date")

    return dict(
        spend_by_category=gold_spend_by_category,
        spend_by_business_unit=gold_spend_by_business_unit,
        spend_by_supplier=gold_spend_by_supplier,
        spend_by_application=gold_spend_by_application,
        supplier_360=gold_supplier_360,
        contract_expiry_calendar=gold_contract_expiry_calendar,
        risk_summary=gold_risk_summary,
        ai_value=gold_ai_value,
        spend_monthly=gold_spend_monthly,
    )


# --------------------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------------------
def write_layer(prefix: str, folder: Path, frames: dict[str, pl.DataFrame]) -> None:
    for name, df in frames.items():
        path = folder / f"{prefix}_{name}.csv"
        df.write_csv(path)
        print(f"  {path.relative_to(DATA_DIR.parent)}  ({df.height:,} rows, {df.width} cols)")


def main() -> None:
    print("Generating bronze layer ...")
    bus = build_business_units()
    sups = build_suppliers()
    apps = build_applications(bus, sups)
    contracts, links = build_contracts(bus, sups, apps)
    spend = build_spend_transactions(contracts, links)
    risk = build_risk_assessments(contracts, sups)
    ai = build_ai_usage(bus, apps, sups)
    bronze = dict(business_units=bus, suppliers=sups, applications=apps,
                  contracts=contracts, contract_applications=links,
                  spend_transactions=spend, risk_assessments=risk, ai_usage=ai)
    write_layer("bronze", BRONZE, bronze)

    print("Deriving silver layer ...")
    silver = build_silver(bronze)
    write_layer("silver", SILVER, silver)

    print("Deriving gold layer ...")
    gold = build_gold(silver, bronze)
    write_layer("gold", GOLD, gold)

    total = float(spend["amount_eur"].sum())
    print("\nSummary")
    print(f"  business units : {bus.height}")
    print(f"  suppliers      : {sups.height}")
    print(f"  applications   : {apps.height}")
    print(f"  contracts      : {contracts.height}")
    print(f"  spend txns     : {spend.height:,}")
    print(f"  total IT spend : EUR {total/1e6:,.1f}m over {HISTORY_START} .. {HISTORY_END}")
    print(f"  ~annual spend  : EUR {total/1e6/4.5:,.1f}m")
    print("Done.")


if __name__ == "__main__":
    main()
