# Next-Gen IT Procurement on the Databricks Data + AI Platform

A deployable demo showing how the **Databricks Data + AI Platform** turns fragmented
IT-procurement data into one governed, AI-augmented solution for a **regulated financial
institution**. The default persona is *Scaldis Bank Group*, a **fictional** Benelux universal
bank (Brussels HQ, Dutch subsidiary, Luxembourg private bank).

What you get, deployed with one Databricks Asset Bundle:

- a governed **medallion** (bronze → silver → gold) of synthetic IT-procurement data in Unity
  Catalog, with table and column comments that give Genie and AI/BI their semantics;
- a **Prophet** spend forecast per business unit, per category and in total;
- a six-page **AI/BI (Lakeview) dashboard**;
- a **Genie** space with curated instructions and sample questions;
- a **React + FastAPI Databricks App** (Overview, Spend, Supplier 360 & asymmetry, Contracts &
  risk, Forecast & AI value, Ask-your-data via Genie);
- a **demo script** ([`DEMO_SCRIPT.md`](DEMO_SCRIPT.md), plus a presenter view
  [`demoscript.html`](demoscript.html)).

Themes covered: spend **per application**, forecasting, **DORA / EBA / NIS2 / GDPR / AI Act**
third-party risk, **concentration and digital sovereignty**, **asymmetrical supplier
relationships** (sole-source, customer of choice), renewal planning and uplift, and **AI
tokenomics** (token cost vs. value).

> **Disclaimer.** All data is **synthetic**. The company and the people are fictional.
> Supplier *names* are real vendors that were placed in the **Leaders** quadrant of a recent
> Gartner® Magic Quadrant™ (column `gartner_mq_leader`). That selection is illustrative only,
> Leader placements change with every edition, and nothing here is an endorsement by or of
> Gartner or any vendor. All spend, contract, risk, ESG and relationship attributes are made
> up and **do not describe real commercial relationships**. GARTNER and MAGIC QUADRANT are
> registered trademarks of Gartner, Inc. and/or its affiliates. Other names are trademarks of
> their respective owners.

---

## Architecture

```
 local (optional)                          Databricks workspace  (databricks bundle deploy)
 ┌───────────────────────────────┐        ┌────────────────────────────────────────────────┐
 │ 01 generate  -> data/bronze   │ commit │ Unity Catalog  <catalog>.procurement            │
 │              -> data/silver   │ ─────▶ │   bronze_* / silver_* / gold_*  (+ COMMENTs)    │
 │              -> data/gold     │  sync  │   landing volume                                │
 │ 02 forecast  -> gold_forecast │        │                                                 │
 │ 04 dashboard -> .lvdash.json  │        │ Job "setup tables + Genie" (serverless)         │
 └───────────────────────────────┘        │   01_load_tables  : CSV -> Delta + comments     │
                                          │   02_setup_genie  : Genie space + permissions   │
                                          │ AI/BI dashboard (published)                     │
                                          │ Databricks App  (FastAPI + React)               │
                                          │   SQL warehouse  -> gold tables                 │
                                          │   Genie API      -> "Ask your data"             │
                                          └────────────────────────────────────────────────┘
```

| Path | What |
|---|---|
| `databricks.yml`, `resources/*.yml` | Bundle: schema, volume, setup job, dashboard, app |
| `src/notebooks/` | Setup-job notebooks (table load + comments + grants; Genie space) |
| `src/procurement/` | Persona, `table_docs.json` (UC comments), helpers |
| `data/` | Committed synthetic CSVs (bronze / silver / gold, incl. forecast) |
| `dashboards/procurement_overview.lvdash.json` | Dashboard definition (catalog-agnostic) |
| `context/genie_instructions.md` | Genie instructions + sample questions (single source) |
| `context/uc_page_context.md` | Text for an optional Unity Catalog Page |
| `app/` | Databricks App: FastAPI backend (`server/`) + Vite/React frontend (`frontend/`) |
| `scripts/` | Local tooling: generate, forecast, build dashboard, workspace tests, demo HTML |

## Prerequisites

- Databricks workspace with **Unity Catalog**, **serverless** jobs, a **SQL warehouse**,
  **Genie** and **Databricks Apps** enabled.
- An existing catalog on which you can `CREATE SCHEMA`.
- A recent [Databricks CLI](https://docs.databricks.com/dev-tools/cli/) (tested with v1.26), authenticated
  (`databricks auth login --host <workspace-url> --profile <profile>`).
- Node 18+ / npm to build the frontend. Python 3.11+ only if you want to regenerate data
  or run the tests.

## Quick start

```bash
# 1) build the frontend (dist/ is deployed by the bundle, not committed)
cd app/frontend && npm install && npm run build && cd ../..

# 2) deploy everything (schema, volume, job, dashboard, app)
databricks bundle deploy -p <profile> --var catalog=<your_catalog>

# 3) load the tables + comments, create the Genie space, grant the app access
databricks bundle run setup_tables -p <profile> --var catalog=<your_catalog>

# 4) start the app (deploys the app source and starts compute)
databricks bundle run procurement_app -p <profile> --var catalog=<your_catalog>

# URLs of the dashboard, job and app
databricks bundle summary -p <profile> --var catalog=<your_catalog>
```

Bundle variables (`databricks.yml`):

| Variable | Default | Notes |
|---|---|---|
| `catalog` | *(required)* | Existing catalog |
| `schema` | `procurement` | Created by the bundle |
| `warehouse_id` | lookup of `Serverless Starter Warehouse` | Override with `--var warehouse_id=<id>` |
| `company_name` | `Scaldis Bank Group` | Persona in titles and Genie |
| `app_name` | `next-gen-procurement` | Databricks App name |

Tear down with `databricks bundle destroy -p <profile> --var catalog=<your_catalog>`. The Genie
space is created by the job, so delete it from the Genie UI.

### Design notes
- **Why the Genie space is created by a job, not as a bundle resource:** a Genie space can
  only be created once its tables exist, and the tables are created by the setup job. The
  app finds the space by its title (`<company_name> — IT Procurement`), so no IDs need wiring.
- **CMK-encrypted workspaces:** in some workspaces, serverless compute cannot read bundle
  files through the `/Workspace` FUSE mount. The setup notebooks fall back to the Workspace
  API, so the job works in either case.
- **App permissions:** the setup job grants the app's service principal `USE CATALOG`,
  `USE SCHEMA`, `SELECT` and Genie `CAN_RUN`. The SQL warehouse is attached as an app
  resource (`CAN_USE`).
- The setup job is **idempotent**: `CREATE OR REPLACE` for tables, and the Genie space is
  updated in place.

### Optional: Unity Catalog Page
Pages are created in the UI: *Discover → Pages → Create page*. Paste
[`context/uc_page_context.md`](context/uc_page_context.md) and `@`-tag the schema and its gold tables.

## Local development

```bash
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt

# regenerate the synthetic data (deterministic, seed 42) and the forecast
./.venv/bin/python scripts/01_generate_synthetic_data.py
./.venv/bin/python scripts/02_build_forecast.py
./.venv/bin/python scripts/04_build_dashboard.py        # rebuild the dashboard JSON
python3 scripts/build_demoscript_html.py                 # DEMO_SCRIPT.md -> demoscript.html

# run the app against the local CSVs (no workspace needed)
cd app && ../.venv/bin/python -m uvicorn app:app --reload --port 8000     # API + built SPA
cd app/frontend && npm run dev                                           # Vite on :5173 (proxies /api)
```

With `DATA_BACKEND=databricks`, `DATABRICKS_CONFIG_PROFILE`, `DATABRICKS_CATALOG` and
`DATABRICKS_WAREHOUSE_ID` set, the local app queries the workspace instead of the CSVs.

**Workspace verification** (row counts, comments, reconciliation, referential integrity,
analytics, Genie round-trip):

```bash
DATABRICKS_CONFIG_PROFILE=<profile> DATABRICKS_CATALOG=<your_catalog> \
  ./.venv/bin/python scripts/06_test_workspace.py
```

## Changing the persona

1. Set `company_name` in `databricks.yml` and `COMPANY_NAME` in `src/procurement/persona.py`.
2. Edit the business units, suppliers, applications, AI use cases and regulations at the top
   of `scripts/01_generate_synthetic_data.py`.
3. Regenerate the data, forecast and dashboard (see *Local development*), then redeploy and
   re-run the setup job.

The demo script has an appendix with talking points for re-skinning to an **insurer**
(Solvency II, EIOPA cloud outsourcing guidelines).

## Data model

- **Bronze** (raw): business units, suppliers (with `gartner_mq_leader`), applications,
  contracts (with renewal chain `renewal_of`), contract↔application bridge, spend
  transactions, risk assessments, AI usage.
- **Silver** (conformed): contracts, spend, suppliers, applications, risk. EUR-normalised,
  joined, with derived expiry and concentration fields.
- **Gold** (metric-ready): spend by category / business unit / supplier / application,
  supplier 360 (concentration, asymmetry, customer of choice, vendor HQ region), contract
  expiry calendar, risk summary, AI value (tokenomics), monthly spend, and the forecast.

Column semantics live in `src/procurement/table_docs.json` and are attached as UC comments.

## License

[Apache 2.0](LICENSE)
