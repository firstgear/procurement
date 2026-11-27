# Genie space — IT Procurement

General instructions and curated example questions for the **IT Procurement** Genie space.
`scripts/05_build_genie_space.py` turns this file into `resources/genie_space.yml`
(the bundle's `genie_spaces` resource): every bullet under *General instructions* becomes a
text instruction, every bullet under *Example questions* becomes a sample question.
`{COMPANY}` is replaced by the persona name from `src/procurement/persona.py`.

## Attached tables (gold semantic layer)

All in `<catalog>.<schema>` (bundle variables, default schema `procurement`):
`gold_spend_by_category`, `gold_spend_by_business_unit`, `gold_spend_by_supplier`,
`gold_spend_by_application`, `gold_supplier_360`, `gold_contract_expiry_calendar`,
`gold_risk_summary`, `gold_ai_value`, `gold_spend_monthly`, `gold_spend_forecast`.

## General instructions

- This space covers the IT procurement of {COMPANY}, a fictional Benelux universal bank (synthetic demo data). All monetary amounts are in EUR; use the spend_eur / *_eur columns.
- The reporting as-of date is 1 June 2026. 'Now' or 'current' refers to that date.
- IT spend has four categories: IT Applications, IT Services, IT Hosting, IT Security.
- Business units are Retail Banking Belgium, Retail Banking Netherlands, Digital Bank (NL), SME & Corporate Banking, Private Banking & Wealth (LU), Payments & Cards, Markets & Treasury, Leasing & Consumer Finance, Group Operations & Technology and Group Risk, Compliance & Finance. In gold_spend_by_business_unit the region column is the country (Belgium, Netherlands, Luxembourg).
- For spend per application use gold_spend_by_application (not just supplier-level); per business unit gold_spend_by_business_unit; per supplier gold_spend_by_supplier; per category gold_spend_by_category.
- For future spend use gold_spend_forecast: filter is_forecast = true for future months; group_type is total / category / business_unit and group_value is the series label (the group total is '{COMPANY} (total)'); yhat is the forecast with yhat_lower / yhat_upper as the 80% interval.
- For renewals use gold_contract_expiry_calendar; expiring_within_180d = true flags contracts up for renewal; days_to_expiry is relative to the as-of date; renewal_of points to the predecessor contract_id, so renewal price uplift = acv_eur / predecessor acv_eur - 1 (self-join).
- In gold_supplier_360, spend_share_pct is the supplier's share of total IT spend; asymmetry_flag is Supplier-dominant, Buyer-dominant or Balanced; customer_of_choice_score (0-100) proxies how attractive {COMPANY} is as a customer; region is the vendor's HQ region (EMEA, Americas, APAC) — use it for digital-sovereignty / concentration questions; gartner_mq_leader names the Gartner Magic Quadrant in which the vendor is a Leader.
- gold_risk_summary aggregates supplier risk assessments by risk_domain (incl. 'ICT third-party risk (DORA)', 'Data privacy (GDPR)', 'Concentration', 'Business continuity / exit', 'ESG / Responsible procurement') and risk_rating; open_items are unresolved.
- gold_ai_value compares token_cost_eur with estimated_value_eur and roi_multiple by use_case and adoption_stage.
- When asked for 'top' items, rank by the relevant *_eur column descending; if no year is given for spend, sum across all years.

## Example questions

- What is our total IT spend by category?
- Which suppliers have the highest spend, and what share of total spend do the top 5 represent?
- Which applications cost us the most, and which business units own them?
- Compare IT spend of Retail Banking Belgium and Retail Banking Netherlands in 2025.
- Which contracts expire within the next 180 days, and who is the procurement owner?
- Which suppliers are sole-source or supplier-dominant, and how much do we spend with them?
- How much of our IT spend goes to vendors headquartered outside EMEA?
- What is the forecast total IT spend for the next 12 months?
- Which risk domains have the most open assessments?
- What is the ROI multiple of our AI use cases, and which are already in production?
