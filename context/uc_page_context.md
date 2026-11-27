# IT Procurement — Unity Catalog Page context

> **How to use this file.** Unity Catalog **Pages** are created in the UI only
> (Discover → Pages → Create page). Paste the content below into a new Page in the
> catalog you deployed to, and `@`-tag the `procurement` schema and its gold tables so the
> business context is linked to the data. Everything here describes a **fictional**
> company and **synthetic** data.

---

## Purpose

This domain holds a **next-generation IT procurement** solution for *Scaldis Bank Group*,
a fictional Benelux universal bank, built on the Databricks Data + AI Platform. It turns
fragmented procurement data into a governed medallion (bronze → silver → gold), a Genie
natural-language space, an AI/BI dashboard and a Prophet-based cost forecast, all surfaced
through a Databricks App.

## The company (fictional)

A mid-size universal bank. Its headquarters are in **Brussels** and it has a **Dutch**
subsidiary and a **Luxembourg** private-banking arm. It is supervised as a significant
institution under the **ECB / SSM**, with national oversight by **NBB / FSMA** (BE),
**DNB / AFM** (NL) and **CSSF** (LU).

| Business unit | Segment | Country |
|---|---|---|
| Retail Banking Belgium | Retail Banking | BE |
| Retail Banking Netherlands | Retail Banking | NL |
| Digital Bank (NL) | Retail Banking (challenger brand) | NL |
| SME & Corporate Banking | Corporate Banking | BE |
| Private Banking & Wealth (LU) | Wealth Management | LU |
| Payments & Cards | Payments (acquiring & issuing) | BE |
| Markets & Treasury | Markets | BE |
| Leasing & Consumer Finance | Consumer Finance | NL |
| Group Operations & Technology | Group Functions | BE |
| Group Risk, Compliance & Finance | Group Functions | BE |

## What IT procurement cares about

- **Predictable IT cost levels** across the whole stack, at the right price/value ratio.
- **Spend per application**, not just per supplier, so cost can be tied to business services.
- **Forecasts per business unit and in total.** Today this is manual spreadsheet work.
- **ICT third-party risk** in contracting: the **DORA** register of information, **EBA
  Outsourcing Guidelines**, **NIS2**, **GDPR** and the **EU AI Act**. Plus the time it takes
  to complete an assessment before a contract can be signed.
- **Concentration and digital sovereignty**: dependence on a few (mostly non-EU) hyperscalers
  and platform vendors, and credible **exit strategies** for critical ICT services.
- **AI / GenAI**: proven value versus token investment (**tokenomics**), and how to contract
  for AI.

## How the data model answers these

| Need | Where it is answered |
|------|----------------------|
| Spend per application | `gold_spend_by_application` |
| Spend per business unit and total | `gold_spend_by_business_unit`, `gold_spend_monthly` |
| Forecast per unit / category / total | `gold_spend_forecast` (Prophet, 18-month horizon) |
| Concentration, sovereignty & asymmetrical relationships | `gold_supplier_360` (`spend_share_pct`, `region` = vendor HQ, `asymmetry_flag`, `customer_of_choice_score`) |
| ICT third-party risk | `gold_risk_summary`, `silver_risk` (DORA, EBA, NIS2, GDPR, AI Act) |
| Renewal planning & renewal uplift | `gold_contract_expiry_calendar`, `silver_contracts.renewal_of` |
| AI value vs. investment | `gold_ai_value` (`token_cost_eur` vs `estimated_value_eur`, `roi_multiple`) |

## Business glossary

- **Spend categories**: *IT Applications* (software / SaaS / licences), *IT Services*
  (people delivering IT), *IT Hosting* (cloud and infrastructure), *IT Security*.
- **ACV / TCV**: Annual / Total Contract Value, in EUR.
- **Asymmetry flag**: the power balance of a supplier relationship.
  - *Supplier-dominant*: sole-source or few alternatives, so concentration and lock-in risk.
  - *Buyer-dominant*: we are a very large customer of a small supplier, so supplier-viability risk.
  - *Balanced*: a healthy two-way relationship.
- **Customer-of-choice score (0–100)**: a proxy for how attractive we are to a supplier
  (payment terms, ESG, strategic status). A higher score means better access, priority
  support and better pricing.
- **Sole-source**: no viable alternative supplier exists today.
- **Gartner MQ Leader** (`gartner_mq_leader`): the Gartner Magic Quadrant in which the vendor
  was placed in the Leaders quadrant. Informational only; Leader status changes per edition.
- **Register of information (DORA)**: the mandatory inventory of all ICT third-party
  contractual arrangements, with criticality and dependencies.

## Managing asymmetrical supplier relationships

Asymmetrical relationships, where one party holds far more power, create risk for both
sides.
- **When a supplier dominates** (monopoly or sole-source): become a *customer of choice*
  (pay on time, forecast clearly, reduce admin friction), pool volume across business units,
  and redesign towards standard, substitutable components. Keep a tested exit plan, which
  DORA requires for critical services anyway.
- **When we dominate** a small supplier: protect continuity with fair payment terms and
  shared-reward contracts.

`gold_supplier_360` puts this into practice.

## Industry context

Procurement is shifting from transactional order-taking to a strategic, AI-augmented
function. Industry studies estimate that agentic AI can make procurement 25–40% more
efficient, freeing category managers to focus on strategy, relationships and
negotiations. This solution reflects that direction: automated forecasting, AI value
tracking, and natural-language access through Genie.

## Tables in this domain

Bronze (raw): `bronze_business_units`, `bronze_suppliers`, `bronze_applications`,
`bronze_contracts`, `bronze_contract_applications`, `bronze_spend_transactions`,
`bronze_risk_assessments`, `bronze_ai_usage`.
Silver (conformed): `silver_contracts`, `silver_spend`, `silver_suppliers`,
`silver_applications`, `silver_risk`.
Gold (metric-ready): `gold_spend_by_category`, `gold_spend_by_business_unit`,
`gold_spend_by_supplier`, `gold_spend_by_application`, `gold_supplier_360`,
`gold_contract_expiry_calendar`, `gold_risk_summary`, `gold_ai_value`,
`gold_spend_monthly`, `gold_spend_forecast`.
