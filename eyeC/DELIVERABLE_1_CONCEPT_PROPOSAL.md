# BancABC 2026 Universities Hackathon — Refined Stage 1 Concept Proposal

- **Project Title:** **`eyeC` — Evidence-Aware Customer Inactivity Early-Warning & Policy-Gated Cross-Sell Engine**
- **Challenge Track:** Challenge 1 — AI-Powered Customer Insights & Next-Best-Action Engine
- **Institution:** National University of Science and Technology (NUST), Faculty of Applied Sciences — Department of Computer Science (Part 2.2)
- **Team #7 (`eyeC`):** Mphathisi Ndlovu (`N02529052A`), Siyabonga P. Khumalo, Vongai Mukwakwami

---

## 1. Executive Summary & Core Operational Thesis

Retail and commercial banks lose relationship value silently long before an account reaches the statutory 365-day dormancy cliff. However, applying a black-box machine learning score or a naive "days since last transaction" rule directly to a raw banking ledger creates three severe failure modes:

1. **Multi-Row Balance Inflation:** Summing account balances at the raw transaction grain (`1,048,575` rows) inflates portfolio figures by **13.53×** (`$401.66B` naive sum vs. `$29.69B` deduplicated across `50,000` customers and `98,475` accounts).
2. **Target & Status Conflation:** Treating `Account_Status = "Restricted"` (`9,961` customers) as historical churn or including `Days_Since_Last_Transaction` in a static random split creates circular target leakage (`AUC = 1.000`). Furthermore, counting automated bank `SERVICE FEE` debits (`174,763` rows) as customer activity masks real behavioral silence.
3. **Unsafe Commercial Cross-Sell:** Standard recommenders push credit lines or fee-bearing cards to high-income customers who are currently **Restricted**, **KYC-Pending** (`33,333` customers), or awaiting a **Payment Reversal / Dispute** resolution (`29,828` open service tickets).

**`eyeC`** resolves all three failure modes through a **3-Stage Evidence-Aware Architecture**:
- **Stage A — Forensic 3-Grain Deduplication & Synthetic Artefact Quarantine:** Collapses `1,048,575` raw ledger rows (`873,812` customer-initiated + `174,763` `SERVICE FEE` rows) $\to$ `98,475` unique accounts $\to$ `50,000` deduplicated Customer 360 profiles (`DuckDB` + `Parquet`).
- **Stage B — Chronological Point-in-Time Early-Warning Model (`T₁ → T₂`):** Trains a **Calibrated LightGBM** classifier with **TreeSHAP** explanations on historical behavioral rhythms in `T₁ = 2026-05-03 → 2026-08-01` (`n = 44,705`) to predict **future 90-day customer-initiated inactivity** in held-out `T₂ = 2026-08-02 → 2026-10-31` (`n = 42,207`), achieving **ROC-AUC = 0.9788 [0.9778, 0.9799]**, **PR-AUC = 0.9939**, **Precision@100 = 1.000**, **Lift@100 = 1.29×**, and **Brier Score = 0.0453** (**6.97× lower calibration error** than a simple recency rule).
- **Stage C — Deterministic Policy-Gated State Machine (`Heal → Retain → Expand`):** Enforces hard eligibility gates *before* any commercial offer is shown, guaranteeing **0% unsafe credit cross-sell** across `37,500` friction-impacted customers while ranking outreach by **RM Daily Capacity (`Top-K`)**.

---

## 2. Forensic Dataset Audit, 3-Grain Deduplication & Leakage Safeguards

Before fitting any model, `eyeC` conducts an automated audit (`data/dataset_audit.json`) of `BancABC_2026.csv`:

| Audit Dimension | Raw / Naive Observation | Verified `eyeC` Finding | Engineering Quarantine Rule |
| :--- | :--- | :--- | :--- |
| **1. Ledger vs. Account vs. Customer Grain** | `1,048,575` rows summed naively = **`$401.66B`** | `98,475` unique accounts $\to$ **`50,000` customers** = **`$29.69B`** (**13.53× inflation removed**) | Deduplicate balances at account grain first, then aggregate to `Customer_ID`. Caveat synthetic `~$593.8k` mean balance in all financial claims. |
| **2. Excel Row-Cap Truncation (`2²⁰ − 1`)** | Every customer has `20` (`1,425`) or `21` (`48,575`) rows | `48,575 × 21 + 1,425 × 20 = 1,048,575` (`1,048,576` Excel limit minus header) | Exclude raw transaction count (`tx_cnt_pre`) and unrounded `k/N` denominators so trees cannot memorize the 21-row cap. |
| **3. Automated `SERVICE FEE` Noise** | `174,763` rows (`16.67%`) are automated monthly bank fees | Counting `SERVICE FEE` rows makes silent accounts appear active every month | Separate `873,812` **customer-initiated** rows from `174,763` `SERVICE FEE` rows when computing recency and inter-transaction gaps. |
| **4. Status vs. Churn Conflation** | `30,039` Active, `10,000` Dormant (`≥365d`), `9,961` Restricted | `Restricted` spans `0–364d` inactivity and indicates KYC/compliance or dispute holds, **not** voluntary churn | Never use `Restricted` as a churn label; route `Restricted`, `KYC != Verified`, or open tickets to **Gate 1: Heal**. |
| **5. Branch-City Mapping Anomaly** | Branch `511 Borrowdale` mapped to `Mutare` (`49.9%`); `517 Bulawayo Main` to `Gweru` (`49.5%`) | Synthetic generator shuffled city labels on two branch codes | Group all branch watchlists and governance KPIs strictly by canonical `Branch_Code`. |

---

## 3. Chronological Point-in-Time Evaluation & 4-Model Benchmark (`T₁ → T₂`)

To eliminate circular recency leakage, we split the ledger chronologically across time:
- **Observation / Feature Window (`T₁`):** `2026-05-03` to `2026-08-01` (`n = 44,705` active/restricted customers with prior customer-initiated history). All behavioral features are computed **strictly on or before the cutoff date** without `Days_Since_Last_Transaction` or status flags.
- **Held-Out Evaluation Window (`T₂`):** `2026-08-02` to `2026-10-31` (`n = 42,207` out-of-time test cohort; base 90-day forward customer-initiated inactivity rate = `77.29%`).
- **Key Behavioral Signal — Personal Rhythm Ratio (`Silence / Mean Inter-Transaction Gap`):** A weekly transactor (`mean_gap = 7d`) who is silent for `35d` is at `5.0×` their personal rhythm (high risk), whereas a quarterly transactor (`mean_gap = 60d`) silent for `35d` is at `0.58×` their rhythm (normal behavior).

| Model / Baseline (Evaluated Out-of-Time on Held-Out `T₂`, `n = 42,207`) | ROC-AUC (95% Bootstrap CI) | PR-AUC | P@50 | P@100 | Lift@100 | Brier Score ↓ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **1. Simple Recency Rule (`Days_Silent / 365`)** | `0.9639 [0.9625, 0.9651]` | `0.9904` | `1.000` | `1.000` | `1.29×` | `0.3156` |
| **2. Personal Rhythm Ratio (`Silence / Personal Gap`)** | `0.9701 [0.9687, 0.9711]` | `0.9925` | `1.000` | `1.000` | `1.29×` | `0.1298` |
| **3. Regularized Logistic Regression (`L2`)** | `0.9719 [0.9706, 0.9729]` | `0.9928` | `1.000` | `1.000` | `1.29×` | `0.0619` |
| **4. Calibrated LightGBM + Isotonic (`eyeC` Proposed)** | **`0.9788 [0.9778, 0.9799]`** | **`0.9939`** | **`1.000`** | **`1.000`** | **`1.29×`** | **`0.0453`** |

**Why Calibrated LightGBM Wins:** Beyond improving out-of-time ROC-AUC by **+149 bps** over the Simple Recency Rule (`0.9788` vs. `0.9639`), isotonic probability calibration reduces **Brier calibration error by 6.97×** (`0.0453` vs. `0.3156`). Accurate probability calibration is essential because RM queues are ranked by expected value (`Priority_Score = P(90d Inactivity) × Estimated_Monthly_Income_USD`).

---

## 4. Policy-Gated Next-Best-Action State Machine (`Heal → Retain → Expand`)

`eyeC` decouples **risk prediction** from **action prescription** via a deterministic 3-Gate Policy Engine (`src/policy_engine.py`):

1. **Gate 1 — HEAL (`37,500` customers / `75.0%`):** Triggered if `Account_Status != "Active"` OR `KYC_Status != "Verified"` OR an unresolved friction ticket exists OR `fee_to_income_ratio >= 3.0×`. **Hard Rule:** `is_credit_allowed = False`. All loan, overdraft, and credit-card cross-sell offers are **explicitly suppressed**; the client is routed to KYC compliance or dispute resolution first.
2. **Gate 2 — RETAIN (`11,793` customers / `23.6%`):** Triggered for `Active` + `KYC-Verified` clients with elevated forward 90-day inactivity probability or late-cycle silence (`270–364d` watchlist). Commercial cross-sell is deferred until the RM completes a targeted retention check-in.
3. **Gate 3 — EXPAND (`707` customers / `1.4%`):** Triggered **only** when the client is `Active`, `KYC-Verified`, friction-free, and at low inactivity risk (`<35%`), matching empirical product whitespace (e.g., **Foreign Currency Account (FCA)** for clients executing repeated USD/ZAR/GBP/EUR transactions without an FCA).

### Concrete Customer-Level Judge Proof Cases (`data/judge_proof_cases.json`)

| Judge Proof Case | Customer Profile | Personal Rhythm & ML vs. Rule | Policy Gate & Suppressed / Prescribed Action |
| :--- | :--- | :--- | :--- |
| **Proof 1: Restricted & Pending-KYC SME Offer Suppression** | **`#573952` (`Gumbo E***`)**<br>SME • Bulawayo Main<br>`Restricted` • `KYC: Pending`<br>Ticket: `Payment reversal request`<br>Income: `$9,883/mo` (`0` loans) | `38d` silent vs `23.9d` gap (`1.59×` rhythm)<br>Calibrated ML Risk: **`88.1%`**<br>Simple Recency Rule: `10.4%` | **Gate 1: Heal (`is_credit_allowed = False`)**<br>⛔ **Suppressed:** *SME Working Capital Facility; Visa Credit Card; FCA*<br>✅ **Prescribed:** *Resolve Payment Reversal & Complete KYC Verification* |
| **Proof 2: Anomalous Personal Rhythm Silence Detection** | **`#577454` (`Vimbai S***`)**<br>Retail • Victoria Falls<br>`Active` • `KYC: Verified`<br>Income: `$4,650/mo` | `245d` silent vs `9.2d` gap (**`26.54×` rhythm**)<br>Calibrated ML Risk: **`100.0%`**<br>Simple Recency Rule: `67.1%` | **Gate 2: Retain (`is_credit_allowed = True`, Cross-Sell Deferred)**<br>⛔ **Suppressed:** *Commercial Cross-Sell Deferred Until Re-Engaged*<br>✅ **Prescribed:** *RM Priority Retention Call & Fee-Waiver Reactivation* |
| **Proof 3: Normal Rhythm + Verified FCA Whitespace** | **`#637429` (`Chirume T***`)**<br>Trust • Mutare<br>`Active` • `KYC: Verified`<br>`18` FX tx without FCA (`$871` spread) | `10d` silent vs `17.8d` gap (**`0.56×` rhythm**)<br>Calibrated ML Risk: **`10.7%` (Low)**<br>Simple Recency Rule: `2.7%` | **Gate 3: Expand (`is_credit_allowed = True`)**<br>✅ **Suppressed:** *None (All Policy Gates Passed)*<br>✅ **Prescribed:** *Multi-Currency FCA Onboarding (Saves Est. $871 FX Spread)* |

---

## 5. Scenario-Based Impact Framework & Responsible AI Governance

Because `BancABC_2026.csv` is a single retrospective extract without historical RM intervention logs and exhibits synthetic balance scaling (`~$593.8k` mean balance), `eyeC` strictly separates **Observed Dataset Counts** (`37,500` Gate 1 Heal; `11,793` Gate 2 Retain; `707` Gate 3 Expand) from **User-Controlled Scenario Assumptions** in the interactive ROI Simulator (`/api/simulate-roi`). Under a conservative base scenario (`60` RM calls/day across 15 branches, `20%` retention conversion, `$450/yr` realistic net margin per retained client, `15%` FCA conversion, and `$180k` annual program cost), `eyeC` projects **2,359 retained clients (`$1.06M` retained margin)**, **86 new FCA accounts**, and **`$1.16M` net annual benefit (`1.6-month` payback)**.

- **100% Local Offline Execution & PII Masking:** All names (`Gumbo E***`), emails, phone numbers, and national IDs are masked at ingestion; no customer data ever leaves the local environment.
- **Human-in-the-Loop RM Audit Trail:** The prototype includes a live local **RM Action Audit Logger** (`POST /api/action-log` $\to$ `data/rm_action_log.json`) recording every RM approval, suppression, or abstention alongside TreeSHAP reason codes and evidence confidence badges.
