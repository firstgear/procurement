# Demo script: Next-Gen IT Procurement on the Databricks Data + AI Platform
### For procurement, sourcing and vendor-management teams at a regulated financial institution (Benelux) · ~30 min + discussion

> This is a speaking script. The tone is conversational, so say it in your own words rather than reading it out.
> Cues: **[OPEN …]** = what to show on screen · ⏱ = rough timing · 💬 = turn it into a dialogue · 💡 = a thought-provoking beat.
>
> Everything shown is **synthetic**. The customer, *Scaldis Bank Group*, is fictional: a mid-size Benelux universal bank with a Brussels HQ, a Dutch subsidiary and a Luxembourg private bank. The vendors are real names (each one a Gartner Magic Quadrant Leader), but every euro, contract, risk rating and relationship is made up.
> Presenting to an insurer instead? See the [re-skin sidebar](#appendix-c-re-skin-for-an-insurer) at the end.

---

## Contents

| # | Part | Time |
|---|------|------|
| 0 | Before they walk in: pre-flight checklist | *(prep, 15 min ahead)* |
| 1 | Welcome & framing | **± 3 min** |
| 2 | The foundation: medallion & Unity Catalog | **± 4 min** |
| 3 | Seeing it: the AI/BI dashboard | **± 6 min** |
| 4 | The centrepiece: plain-language questions with Genie | **± 8 min** |
| 5 | Bringing it together: the App | **± 4 min** |
| 6 | The signature moment: the SAP renewal | **± 2 min** |
| 7 | The bigger conversation: the future of procurement | **± 5 min + discussion** |
| 8 | Close & next steps | **± 2 min** |
| — | Appendix: recovery playbook, numbers cheat-sheet, insurer re-skin | *(reserve)* |

**Total: ± 34 min of material.** That's more than you need, so you can cut sections or spend longer on questions.

---

## 0 · Pre-flight checklist (do this 15 min early)

- [ ] **Start the app.** It may be stopped to save compute: `databricks bundle run procurement_app -p <profile>`. Wait until it reports *App started successfully*.
- [ ] **Warm the SQL warehouse** so Genie and the dashboard don't cold-start in front of the room. Ask the Genie space one throwaway question.
- [ ] Open these **five tabs** in order, logged in to Databricks in each:
  1. Unity Catalog → your catalog → `procurement` schema
  2. The **Unity Catalog Page**, if you published one from `context/uc_page_context.md`
  3. The **AI/BI dashboard**, published view (`databricks bundle summary` prints the URL)
  4. The **Genie space** *"Scaldis Bank Group — IT Procurement"*
  5. The **App** (`databricks apps get next-gen-procurement` → `url`)
- [ ] Zoom the browser to ~110–125% so the back of the room can read the charts.
- [ ] Keep one **known-good Genie question** ready: *"What is our total IT spend by category?"*

---

## 1 · Welcome & framing ⏱ ~3 min
*(No screen yet, or just a title slide. Talk to the room.)*

> "Thanks for making the time. Here's the plan for the next half hour. I'm **not** going to pitch a product. I've built a small working example of what a *next-generation procurement workspace* could look like for IT procurement in a bank. I'll walk you through it, but mostly I want to **hear what you think**.
>
> Everything you'll see is **synthetic**. The bank is fictional: we call it Scaldis Bank Group, after the old name of the Scheldt. It has a Brussels HQ, a Dutch subsidiary, a Luxembourg private bank, and ten business units from retail to markets. The vendors are real, recognisable names: Microsoft, AWS, SAP, Salesforce, ServiceNow, CrowdStrike, Capgemini and so on. We picked Leaders from Gartner's Magic Quadrants, so the landscape feels like yours. The spend, contracts and risk ratings are invented."

💬 **Open the room:** "Before I show anything, a quick round: what's the one procurement question you *wish* you could answer in ten seconds, but today it takes days? Just shout out a couple." *(Write them down. You'll answer some of them live in the Genie section, which hooks the room straight away.)*

💡 Set the frame:
> "Two forces are squeezing procurement in financial services right now. One is **regulation**. DORA made ICT third-party risk a board topic, with a register of information, exit strategies and concentration risk. The other is **AI**. Industry studies put the efficiency upside of AI agents in procurement at **25 to 40 percent**. So the real question today isn't 'can we build a nice dashboard'. It's *what does the procurement team do with the time that frees up, and how do we stay in control while it happens?*"

---

## 2 · The foundation: medallion & Unity Catalog ⏱ ~4 min
**[OPEN Tab 1: Unity Catalog, `procurement` schema table list]**

> "Everything starts with data. The boring truth is that most procurement pain is a *data* problem: contracts in a CLM, invoices in the ERP, applications in the CMDB, risk assessments in spreadsheets, the DORA register in yet another tool. So step one is to bring it into one governed place."

Point at the table list and explain the **medallion architecture** simply:

> "There are three layers: bronze, silver and gold. Think of a kitchen.
> - **Bronze** is the raw groceries: data exactly as it arrives. Suppliers, contracts, invoices, applications, risk assessments, AI usage.
> - **Silver** is the *mise en place*: cleaned, converted to euro, joined up, and linked into renewal chains.
> - **Gold** is the finished dish, ready to use: spend per category, spend *per application*, a supplier 360, a contract expiry calendar and a cost forecast."

**[Click into `gold_supplier_360` → Overview / column descriptions]**

> "Every table and *every column* has a plain-language description. This matters in a minute when people ask questions in natural language, because the AI reads these descriptions to understand the business. There's even a column with the Gartner Magic Quadrant each vendor leads, so market context sits right next to our own data."

💬 **Dialogue:** "In your organisation today, how many systems would this data be spread across? … Right. The platform's job is to make that plumbing invisible."

**[OPEN Tab 2: the Unity Catalog Page (optional)]**

> "This is a **Unity Catalog Page**: living documentation that sits *next to* the data. It holds the definitions: what 'sole-source' means, how we score 'customer of choice', and which rules apply (DORA, EBA outsourcing, NIS2, GDPR, the AI Act). The human context and the data live in the same governed place, and the AI uses it too."

💡
> "Governance isn't the fun part of a demo, but it's what makes the fun part *trustworthy*. Every number you'll see and every answer the AI gives can be traced back to a governed source, with permissions and lineage. When your supervisor asks 'how did you arrive at this concentration figure?', you can show them."

---

## 3 · Seeing it: the AI/BI dashboard ⏱ ~6 min
**[OPEN Tab 3: the published AI/BI dashboard, page 1]**

> "Let's look at something. This AI/BI dashboard is built directly on those gold tables: no export, and no separate BI tool to keep in sync. It has six pages, each built around a pain point procurement teams keep telling us about."

Walk the pages at about a minute each:

**Page 1: IT Cost Overview.**
> "The top line: total IT spend, active suppliers, and contracts expiring in the next 180 days. Below that, cost levels *by category over time*. This answers 'is our cost trajectory predictable?'. Hosting and applications have grown by more than half since 2022, and security even faster. Then spend by business unit and by country: Belgium, the Netherlands, Luxembourg."

**Page 2: Spend per Application.**
> "Spend is easy to see at *supplier* level. It's much harder *per application*, and that's what you need if you want to talk about the cost of a business service like mobile banking or AML monitoring. Here you can see which applications cost the most, which business units own them, and how critical they are."

💬 "Can you get this view today? How long would it take?"

**Page 3: Forecast & Workload.**
> "Forecasting per business unit is still spreadsheet work in most banks. This forecast was generated by a model, per category *and* per business unit, 18 months out, with a confidence band. Nobody built it by hand, and it refreshes whenever the data does."

**Page 4: Risk & Compliance.**
> "Open risk items by domain, with ICT third-party risk (DORA) and data privacy at the top, and assessments by regulatory framework. And the average time to complete an assessment: that's your *time-to-contract* lever. Every week an assessment sits in a queue is a week the business waits."

**Page 5: AI Value & Tokenomics.**
> "For me this is the most interesting page for where procurement is heading. It compares what we *spend* on AI, the token cost, with the *value* it delivers, per use case: KYC screening, a credit-decisioning copilot, complaint triage. Each one gets an ROI multiple. We'll come back to why this matters."

**Page 6: Suppliers & Sourcing.**
> "Top suppliers, and spend by **vendor headquarters region**. About **two-thirds of IT spend goes to vendors headquartered in the US**. That's not a judgement, but it is a sovereignty and concentration fact your board will ask about. The scatter plots supplier concentration against how attractive we are as a customer. The *supplier-dominant* dots are the relationships where the power sits on the other side of the table."

💡
> "Here's the limit of dashboards, though. They're great at answering the questions *you already knew to ask*. They're a rear-view mirror with good lighting. The moment you have a *new* question, you file a ticket and wait two weeks for someone to build a chart. So let me show you what happens when that wait disappears."

---

## 4 · The centrepiece: plain-language questions with Genie ⏱ ~8 min
**[OPEN Tab 4: the Genie space]**

> "This is Genie, a natural-language interface on exactly the same governed gold data. No SQL needed. You ask a business question, and it writes the query, runs it, and shows you both the answer *and* the query. So it's auditable, not a black box."

Start simple so they see it work. Type it live:

> **"What is our total IT spend by category?"**

> "There it is. It understood 'category', summed the spend and sorted it. It also shows the SQL it wrote. A buyer never needs to read that, but your data team, or your auditors, can verify it."

Now build momentum with one question every 30–45 seconds. The sample questions are pinned in the space; pick from these:

**Spend & concentration**
- "Which suppliers have the highest spend, and what share of total spend do the top 5 represent?" *(≈ half)*
- "Compare IT spend of Retail Banking Belgium and Retail Banking Netherlands in 2025."
- "Which applications cost us the most, and which business units own them?"
- "How has IT Security spend grown since 2022?"

**Sovereignty, risk & asymmetry**
- "How much of our IT spend goes to vendors headquartered outside EMEA?"
- "Which suppliers are sole-source or supplier-dominant, and how much do we spend with them?"
- "Which business units spend the most with supplier-dominant vendors?"
- "Which risk domains have the most open assessments?"
- "How many suppliers have open DORA-related risks?"

**Contracts & renewals**
- "Which contracts expire within the next 180 days, and who is the procurement owner?"
- "Which expiring contracts auto-renew, and what is their notice period?"
- "What was the average price uplift on renewed contracts per supplier?" *(uses the renewal chain)*

**Forecast & AI value**
- "What is the forecast total IT spend for the next 12 months?"
- "What is the ROI multiple of our AI use cases, and which are already in production?"

💬 **This is the dialogue moment, so make it theirs.** After 4–5 of your own, stop:
> "I've been asking my questions. Remember the ones you shouted out at the start? Let's try them. Give me a question in *your* words, the way you'd phrase it to a colleague."
>
> *(Take 2–3 from the room and type them live. This is the highlight of the demo. If an answer isn't perfect, say: "Good: it's honest when it isn't sure, and that's exactly the behaviour you want in a regulated institution. Let me rephrase.")*

💡 While Genie is answering one of them:
> "Think about what just happened. The gap between a question in someone's head and a governed answer on screen went from *two weeks and a ticket* to *ten seconds and a sentence*. That's not a reporting improvement. It changes *who* gets to ask questions. The category manager going into a renewal can now pull up the spend history, the concentration and the alternatives on their own, *before* the call."

---

## 5 · Bringing it together: the App ⏱ ~4 min
**[OPEN Tab 5: the App]**

> "Dashboards and Genie are powerful, but they still feel like analytics tools. The last piece is delivering this *as a product*, something a buyer opens like any other business app. This is a custom app running on the platform, on the same governed data, with the same security and single sign-on."

Walk the six views briefly, narrating the *experience*:

- **Overview**: "The morning-coffee view: total spend, what's expiring, AI ROI, sole-source count, and the group forecast."
- **Spend Analytics**: "Drill from category to business unit to the individual application, filtering live." *(change the category filter)*
- **Supplier 360 & Asymmetry**: "Every supplier as a bubble: concentration against customer-of-choice, coloured by the power balance."
- **Contracts, Expiry & Risk**: "The renewal calendar with the accountable owner, plus the risk matrix."
- **Cost Forecast & AI Value**: "The forecast for any unit or category, and the AI tokenomics."
- **Ask Your Data**: "Genie, embedded in the app, so the buyer never leaves their workflow to ask a question."

💡
> "The strategic point: this app, that dashboard and Genie are **not three products**. They're three faces of one platform, with one copy of the data and one governance model. That's usually where these initiatives die. You buy a spend-analytics tool, a contract tool and a risk tool, and now *you* own the integration problem and the data drifts out of sync."

💬 "If your team opened this on Monday morning, which view would they live in?"

---

## 6 · The signature moment: the SAP renewal ⏱ ~2 min
*(Back to Genie or the App's contract view. This is the story they'll retell.)*

Ask Genie: **"Which sole-source contracts expire in the next 180 days, do they auto-renew, and what is the notice period?"**

> "Look at this. Three **SAP** contracts, sole-source, about **€8.5 million in annual value combined**, expiring between July and September. Two of them **auto-renew**. One has a **60-day notice period**, and its notice deadline is *today*, our as-of date.
>
> That's asymmetry in practice. SAP is supplier-dominant, we have no ready alternative, and if nobody acts this week we roll over at whatever uplift is in the contract. The data was always there. What was missing was someone looking at it at the right moment.
>
> Now imagine an agent that watches this calendar every day, sees the deadline 90 days out, pulls the spend history, the renewal uplift from the last three cycles and the open risk items, drafts the negotiation brief, and puts it on Lotte's desk. That's where this is going."

---

## 7 · The bigger conversation: the future of procurement ⏱ ~5 min + open discussion
*(Step away from the screen. This is the part they'll remember.)*

> "Let me zoom out, because the technology is the easy part. The interesting question is what this does to the *job*."

💡 **Three provocations: pose them, then genuinely discuss.**

1. **From rear-view mirror to co-pilot.**
   > "Everything I showed answers questions. The next step is a system that *asks them for you*: an agent that spots the expiring sole-source contract, assembles the evidence and drafts the brief. The efficiency numbers are 25–40%, but the point isn't headcount. Routine work gets done *for* you, and buyers move up to strategy, relationships and the deals that matter."
   >
   > 💬 "If half your transactional work disappeared tomorrow, where would you *want* to spend that time?"

2. **Tokenomics: the new unit cost.**
   > "You saw the AI value page. Here's a genuinely new procurement category: you're going to be buying *intelligence*, meaning tokens, model calls and AI services. You'll apply the same discipline you use with every vendor (what's the value, what's the real cost, where's the lock-in) to AI itself. Procurement doesn't just *use* AI; it will *govern the spend on* AI. And under the AI Act, someone has to own the supplier side of that. Who in your organisation owns that conversation today?"

3. **Sovereignty and concentration, both ways.**
   > "Two-thirds of the spend goes to US-headquartered vendors, and a handful of them are supplier-dominant. AI can *reduce* that asymmetry: instant market intelligence, always knowing your alternatives, never walking into a renewal unprepared. But it can also *create* new concentration, if a few AI providers become the sole source of the intelligence itself. Under DORA that's a concentration-risk conversation waiting to happen, and procurement will see it first."

💡 **The platform point, said plainly:**
> "Why does the *platform* matter for all this, rather than point solutions? Because AI is only as good as the data and governance underneath it. An agent acting on your behalf in a supervised bank has to be *trustworthy*: traceable, permissioned and auditable. You can't bolt that on afterwards. It's the foundation you saw in the first five minutes. The unglamorous Unity Catalog work is exactly what makes the glamorous AI work safe to use."

💬 **Open floor:**
> "So I'll stop talking. What resonates, and what doesn't? Where would this break in *your* reality? And what's the one use case that would change your week if it worked?"

---

## 8 · Close & next steps ⏱ ~2 min

> "A quick recap of what you saw: realistic synthetic procurement data in a governed medallion architecture; a six-page AI/BI dashboard built around real pain points; Genie answering procurement questions in plain language; a forecast nobody built by hand; and an app that brings it together for the buyer. All on one platform, all governed.
>
> None of this is a mock-up video. It's running right now, deployed from a single Asset Bundle. The data is fake; the capability is real.
>
> The obvious next step is to take *one* real question, one real pain point, and do this properly with *your* data in a short proof of concept. You pick the question; we'll show you the answer."

> "Thank you, merci, dank je wel. Let's keep talking over coffee."

---

## Appendix A · Recovery playbook
- **Genie is slow or spinning:** "It's starting compute; in production this stays warm." Move on to the dashboard view of the same question and come back.
- **A Genie answer looks off:** own it. "Good: it flagged uncertainty instead of guessing, which is what you want in a regulated shop." Then rephrase more explicitly, e.g. name the table: "...using the supplier 360".
- **The app shows a login loop or "app not available":** it's stopped. Run `databricks bundle run procurement_app -p <profile>` and give it ~60 s.
- **A dashboard widget is blank:** refresh once; the warehouse was cold.
- **Always keep one safe question** ready: *"What is our total IT spend by category?"*

## Appendix B · Numbers cheat-sheet (default seed)
| Fact | Value |
|---|---|
| IT spend 2025 | ≈ €311m (2022: ≈ €217m) |
| Forecast next 12 months | ≈ €376m |
| Suppliers / contracts | 48 suppliers (all Gartner MQ Leaders) · 351 contracts incl. renewals |
| Top-5 supplier share | ≈ 53% (Microsoft Azure, Salesforce, SAP, AWS, Capgemini) |
| Spend with US-HQ vendors / outside EMEA | ≈ 68% / ≈ 75% |
| Supplier-dominant relationships | SAP, Microsoft, ServiceNow, Splunk, CyberArk, OutSystems |
| Contracts expiring < 180 days | 23 (≈ €42m ACV), incl. 3 sole-source SAP contracts (≈ €8.5m ACV) |
| Most open risk items | Data privacy (GDPR), ICT third-party risk (DORA) |
| AI tokenomics | ≈ €124k token cost vs ≈ €466k estimated value (≈ 3.7×) |

*(Numbers change if you edit the generator or the seed. Re-check them with Genie before the meeting.)*

## Appendix C · Re-skin for an insurer
The storyline carries over almost unchanged. Swap these talking points:
- **Persona:** set `company_name` in `databricks.yml` and `COMPANY_NAME` in `src/procurement/persona.py`. Change the business units in `scripts/01_generate_synthetic_data.py` to, for example, Life & Pensions, Non-life (P&C), Health, Asset Management and Group Functions.
- **Regulation:** add **Solvency II** (system of governance, outsourcing requirements) and the **EIOPA Guidelines on outsourcing to cloud service providers** next to DORA. The supervisors become NBB / DNB for prudential oversight and FSMA / AFM for conduct.
- **Applications and AI use cases:** policy administration, claims, underwriting copilot, actuarial engines, broker portals, claims-fraud detection.
- **Signature moment:** a sole-source core policy-admin platform renewal works just as well as the SAP one.
