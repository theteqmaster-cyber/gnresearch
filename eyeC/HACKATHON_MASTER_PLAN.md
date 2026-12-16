# eyeC — BancABC Universities Hackathon 2026 Master Plan

> **Theme:** *Leveraging Data Analytics and Artificial Intelligence to Drive Customer Insights*  
> **Problem Statement:** *Gain customer insights from transactions data to identify customers at risk of churn, determine high-value customers for potential cross-selling opportunities, and generate actionable business insights.*  
> **Grand Finale:** Friday, **4 December 2026** @ **UZ Innovation Hub, Harare**  
> **Africa University Registration Deadline:** Friday, **13 November 2026** *(2 days from today, 11 Nov 2026)*

---

## 1. Forensic Dataset Intelligence (`BancABC_2026.csv`)

A full pass over all **`1,048,575` transaction rows** (`64` columns, `605 MB`) in [BancABC_2026.csv](file:///home/mphatic/Desktop/gnresearch/eyeC/BancABC_2026/BancABC_2026.csv) uncovered exact structural patterns and traps that naive teams will miss:

### Scale & Schema Structure
- **Transactions:** `1,048,575` rows (`Date` spanning `2022-10-01` to `2026-10-30`, 100% `Status = Completed`).
- **Customers:** `50,000` unique `Customer ID`s (`20–21` transactions per customer, avg `20.97`). Zero within-customer variation in `customer_status` or `products_held`.
- **Accounts:** `98,475` unique `Account ID`s (`1–8` accounts per customer: `19,500` hold 1; `17,750` hold 2; `8,625` hold 3; `3,375` hold 4; `750` hold 5–8). All accounts of a customer share the exact same `account_type`, `account_currency`, and `account_status`.
- **Segments (`50,000` customers):** `Retail` (`40,000` / `80%`), `SME` (`2,500` / `5%`), `Corporate` (`2,500` / `5%`), `Trust` (`2,500` / `5%`), `NGO/NPO` (`2,500` / `5%`).
- **Multi-Currency, Channel & Tx Mix:** `5` equal currencies (`USD`, `ZWG`, `ZAR`, `EUR`, `GBP` — `209,715` rows each), `7` equal channels (`ATM`, `POS`, `Branch`, `Internet Banking`, `Mobile App`, `USSD`, `API` — ~`149,796` each), and `6` equal transaction `Type`s (`SERVICE FEE`, `FOREX_PURCHASE`, `CASH_DEPOSIT` [only CR], `POS_PURCHASE`, `ATM_WITHDRAWAL`, `BILL_PAYMENT`), yielding **`83.3%` Debits (`DR`) vs `16.7%` Credits (`CR`)**. Transaction `Amount (USD)` averages `$1,005.02` (`$10.01–$1,999.93`).

### Critical Leakage Traps & Verified Risk Signals
1. **Must Aggregate to the `50,000`-Customer Grain:**  
   Splitting on `1,048,575` transaction rows puts the same customer in both train and test sets (`0` within-customer label variance), falsely inflating metrics. Furthermore, `account_status` (`Active`/`Dormant`/`Frozen`) is a **1-to-1 duplicate** of `customer_status` (`Active`/`Dormant`/`Restricted`), and `kyc_status` (`Verified`/`Review Due`/`Pending`) is a **1-to-1 duplicate** of `risk_rating` (`Low`/`Medium`/`High`). Models MUST drop `account_status` and explicitly prevent target leakage.
2. **Two Completely Distinct Churn / Attrition Cohorts (Not One Binary Label!):**
   - **Cohort A — Silent Attrition (`Dormant`: `10,000` customers / `20.0%`):**  
     All transactions ended on or before `2025-10-29`. Relative to `2026-10-31`, `customer_last_transaction` recency is cleanly separated at **`366–730` days** (vs `0–364` days for `Active`/`Restricted`), with average inter-transaction gaps **5.2× slower** (`46.8 days` vs `9.0 days`) and `last_service_interaction` recency also **`366–730` days**.  
     *Critical Early-Warning Hook:* The **`365`-day mark** is the exact dormancy cutoff. Inside `Active` (`30,039`), **`~25%` (`~7,500` customers) already sit at `273–364` days recency**, right on the **365-day Dormancy Cliff**!
   - **Cohort B — Acute Service Friction / Involuntary Churn (`Restricted` / `Frozen`: `9,961` customers / `19.9%`):**  
     Still transacted within `0–364` days (`mean_tx_gap = 9.2d`), **BUT**:
     - **100%** of `Restricted` service tickets fall strictly inside **6 high-friction `service_reasons`** (`Account closure request`, `Fee complaint`, `Payment reversal request`, `Card transaction dispute`, `Card activation assistance`, `Loan application enquiry`) — **`0%` of `Active` customers** appear in these 6 reasons (`Active` strictly occupies the other `18` reasons, while `Dormant` spans all `24`)!
     - **`0%`** of `Restricted` customers hold a `Credit Card` (vs `33.4%` of `Active`) and **`0%`** hold a `Mortgage`.
     - **78.9% of all `SME Working Capital` loans (`1,314 / 1,666`)** sit in `Restricted` / `Frozen` status!
3. **Massive Trapped Value & Cross-Sell Whitespace:**
   - Average customer total `account_current_balance` (`~$593.8k`, range `$499,023–$689,996`) and average `estimated_monthly_income_usd` (`~$5,170`, range `$350–$9,999`) are virtually **identical across `Active`, `Dormant`, and `Restricted`**!
   - That puts **`~$5.94B` in `Dormant` balances** and **`~$5.91B` in `Restricted/Frozen` balances** (`~$11.85B` total balance at risk / immobilized!) — making retention dramatically higher-ROI than new customer acquisition.
   - Cross-sell gaps across `50,000` customers:
     - **`33.3%` (`16,667`)** lack `Digital Banking` (`N`)
     - **`75.0%` (`37,500`)** lack a `Credit Card` (including `100%` of `Restricted`)
     - **`75.0%` (`37,500`)** hold no Loan (`13.3%` Personal Loan, `8.3%` Mortgage, `3.3%` SME Working Capital)
     - **`80.0%` (`40,000`)** lack a dedicated `Foreign Currency Account` despite multi-currency activity across `USD`, `ZWG`, `ZAR`, `EUR`, and `GBP`
     - **`19.4%` (`9,719`)** hold only **1 product** (`25,008` hold 2; `12,494` hold 3; `2,779` hold 4).
4. **Data Governance & Hygiene Findings (Enterprise Readiness Bonus):**
   - `Branch ID` maps inconsistently between `branch_name` and `branch_city`/`branch_province` (`511`: `Borrowdale` → `Mutare, Manicaland`; `517`: `Bulawayo Main` → `Gweru, Midlands`; `529`: `Gweru` → `Chitungwiza, Harare`).
   - `account_current_balance` is comma-formatted strings (`"293,051.44"`) while `balance_after` is numeric.
   - `tx` timestamps and amounts per customer show synthetic deterministic step sequences — important to audit transparently so models don't exploit generator artifacts while still proving clean data engineering.

---

## 2. Exact Deliverables Checklist (Stage by Stage)

| Stage | Timing | Required Deliverables (from Hackathon T&Cs) | Action Owner / Status |
| :--- | :--- | :--- | :--- |
| **Pre-Stage 1: Registration** | **By Fri, 13 Nov 2026** | Submit via Africa University QR form: Full name, Student ID, College, Project Idea (`eyeC`), Collaborators (**2–3 undergrads**; flyer encourages pairing CS/AI/SE with **Accounting/Finance**). | **URGENT — due in 2 days** |
| **Stage 1: Concept Paper** | Submission window (TBA) | Document covering **6 mandatory sections**:<br>1. Problem understanding<br>2. Proposed solution<br>3. Use of Artificial Intelligence & Data Analytics<br>4. Expected business value & impact<br>5. High-level solution architecture<br>6. Team composition (`2–3` undergraduate students) | Ready to draft immediately |
| **Stage 2: Virtual Demo** | Shortlisted teams (Nov 2026) | Live virtual pitch + **working prototype demo** + Q&A defending feasibility & innovation. | Interactive UI + live scored customer predictions |
| **Stage 3: Grand Finale** | **Fri, 4 Dec 2026** (UZ Innovation Hub) | 1. **Technical Solution:** Working prototype & demonstrable app<br>2. **Source Code & Supporting Documentation:** Clean repo, README, ETL pipeline, model card, data audit<br>3. **Presentation Deck (Max 15 min):** Problem understanding, Solution overview, Business value, Technical architecture, Live Demo, Implementation considerations. | Aligned 1:1 with the 100% judging rubric |

---

## 3. Winning Attack Plan (Mapped to the 100% Judging Rubric)

| Criterion | Weight | How `eyeC` Maximizes Score |
| :--- | :---: | :--- |
| **Technical Quality** | **30%** | Customer-360 ETL & Feature Store (`1.05M` rows → `50k` customer table via DuckDB/Polars/Pandas in `<5s`), strict zero-leakage train/val/test split (`Customer ID` grouped, target-leaky columns dropped/audited), Data Quality Firewall fixing `Branch ID` & string-currency types, modular FastAPI + interactive dashboard repo with tests & documentation. |
| **Use of AI & Data Analytics** | **30%** | **4-Model Integrated Intelligence Engine** directly closing the research gaps identified in `40.pdf` (NUST Zimbabwe banking churn study):<br>1. **Dual-Risk Churn Classifier (XGBoost / LightGBM / Random Forest):** Multi-class (`Active` vs `Dormant` vs `Restricted`) + **Early-Warning Attrition Risk Score** for `Active` customers approaching the 365-day cliff or displaying high-risk traits.<br>2. **Explainable AI (SHAP):** Per-customer & portfolio factor attribution (*why* each customer is flagged).<br>3. **High-Value Customer Segmentation (CLV & RFM+):** Composite value index weighting `estimated_monthly_income_usd` (`$350–$9,999`, `28.6×` spread), `account_current_balance`, account depth (`1–8`), interest yield (`account_interest_rate_pct`), FX volume, and product count (`1–4`).<br>4. **Next-Best-Offer Cross-Sell Engine:** Whitespace eligibility matrix × segment propensity × churn-reduction uplift (e.g., Digital Banking activation, Visa Credit Card, FCA/Diaspora account, SME Working Capital recovery, Fixed Deposit/Personal Loan). |
| **Innovation & Creativity** | **20%** | **"Close-the-Loop" Actionable Banking Workbench:**<br>• **Retention ROI Simulator:** Finance-ready simulator letting executives adjust save-rate & incentive cost to see Net USD Saved across *Restricted SMEs*, *Dormancy-Cliff High-Income Active*, and *High-Balance Dormant Reactivation*.<br>• **AI Relationship Manager (RM) Copilot:** Generates tailored retention briefs & WhatsApp/SMS/email outreach grounded in a customer's SHAP drivers, service complaint history (`Fee complaint`, `Payment reversal request`), currency mix, and preferred channel (`Mobile App | USSD` vs `Internet Banking` vs `Branch`).<br>• **Data Hygiene & Compliance Guardrail:** Automated anomaly detector flagging master-data branch mismatches (`Borrowdale/Mutare`) & KYC status sync (`Review Due` / `Pending`). |
| **UX, Design & Dashboards** | **10%** | Clean **eyeC Banking Command Center** (BancABC navy/gold theme) with 4 sharp views: *(1) Executive Value-at-Risk Overview*, *(2) Churn Radar & 365-Day Cliff Watchlist*, *(3) High-Value Cross-Sell Whitespace Explorer*, *(4) Customer 360° + SHAP + RM Copilot*. |
| **Presentation & Demo** | **10%** | Structured `12–13 min` narrative + `2–3 min` live offline-safe demo (`≤15 min` max), anchored by headline figures from `BancABC_2026.csv` and practical rollout steps (core banking sync, RBZ/data privacy compliance, human-in-the-loop RM triage). |

---

## 4. High-Impact Strategic Angles (Closing `40.pdf` Gaps + CSV Insights)

1. **Separate "Friction Churn" from "Silent Attrition" (Two Different Cures!):**  
   Treating churn as one bucket fails. `eyeC` proves BancABC faces **two equal-sized crises (~`10,000` customers & ~`$5.9B` balances each)**:
   - **Crisis 1 — Acute Friction (`Restricted/Frozen`, `9,961` customers):** Active within 365 days, zero Credit Cards, `78.9%` of SME Working Capital loans frozen, and **100% tied to 6 fixable complaints** (`Account closure request`, `Fee complaint`, `Payment reversal request`, `Card transaction dispute`, `Card activation assistance`, `Loan application enquiry`). **Cure:** Urgent RM dispute resolution + fee waiver + digital card reactivation.
   - **Crisis 2 — Silent Decay (`Dormant`, `10,000` customers + `~7,500` Cliff-Risk `Active`):** Recency past/approaching `365` days (`366–730d` Dormant; `273–364d` Danger Zone) and `5.2×` slower transaction cadence (`46.8d` vs `9.0d`). **Cure:** Proactive 60-day pre-cliff reactivation triggers before they cross 365 days.
2. **Solve Black-Box Rejection in Banking (`40.pdf` Gap #3 & #4):**  
   NUST researchers noted deep/ensemble models lack explainability and actionable intervention ROI. `eyeC` refuses to output bare scores: every prediction delivers **SHAP Top-3 Reasons + Next-Best-Action + Estimated USD Net Retention Value**.
3. **Zimbabwean Multi-Currency & Digital Adoption Lens (`40.pdf` Gap #1):**  
   Transaction fees (`SERVICE FEE` = 1/6th of all rows) and multi-currency exposure (`USD`, `ZWG`, `ZAR`, `GBP`, `EUR`) drive cross-sell logic (`80%` lack an FCA; `33.3%` still non-digital; `75%` lack a Credit Card). Bridging non-digital high-income earners (`>$5k/mo`) onto Mobile/Internet Banking reduces friction while lifting card/FX cross-sell conversion.
4. **Honest Methodology & Master-Data Audit (`Technical Quality` Differentiator):**  
   Explicitly preventing leakage (`account_status` / row-level splits) and surfacing the CSV's synthetic rules & branch-city master-data mismatches shows BancABC's engineering judges mature, production-grade thinking.

---

## 5. Execution Timeline (11 Nov → 4 Dec 2026)

1. **By Fri, 13 Nov (Days 1–2):** Lock `2–3` undergrad team (ideally CS/AI + Finance/Accounting) & submit registration via Africa University QR code.
2. **14–16 Nov (Days 3–5):** Finalize & submit **Stage 1 Concept Paper** (all 6 required sections + initial headline EDA insights from `BancABC_2026.csv`).
3. **17–21 Nov (Days 6–10):** Build production **Customer-360 Pipeline, Data Audit, Dual Churn + CLV + Cross-Sell Models, and SHAP outputs**.
4. **22–28 Nov (Days 11–17):** Build **eyeC Banking Command Center** (FastAPI + interactive dashboard + ROI Simulator + RM Copilot) ready for **Stage 2 Virtual Demo**.
5. **29 Nov – 3 Dec (Days 18–22):** Clean Git repository, full documentation, offline-tested live demo, and rehearsed **15-minute Grand Finale Deck**.
6. **Fri, 4 Dec 2026:** Grand Finale pitch @ **UZ Innovation Hub, Harare**.
