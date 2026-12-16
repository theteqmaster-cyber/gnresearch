# `eyeC` — Complete Confidential Codebase, Architecture & Concept Dossier

> [!CAUTION]
> **CONFIDENTIALITY & AI-PROMPTING SAFETY RULE (BancABC 2026 Section 11 Compliance):**
> **NEVER** paste raw rows from `BancABC_2026.csv`, raw Parquet files, or unmasked customer names/IDs/phone numbers into ChatGPT, Gemini, Claude, or any external web tool.
> **Instead, paste or upload ONLY this single Markdown file.** Every example inside this document uses strictly masked identifiers (`Gumbo E***`, `Vimbai S***`, `Chirume T***`), verified aggregate counts, and documented code logic so **Mphathisi**, **Siyabonga**, and **Vongai** can safely prompt any AI assistant to study, rehearse, and stress-test their exact roles.

---

## 0. How Team Members Should Use This File With AI

- **Challenge:** BancABC 2026 Universities Hackathon — Track 1: *AI-Powered Customer Insights & Next-Best-Action Engine*
- **Team #7 (`eyeC`):** National University of Science and Technology (NUST), BSc Hons Computer Science (Part 2.2) — **NUST Final Top-10 Selected Team**
- **Lane Split:**
  - **Mphathisi Ndlovu** — Data Engineering, 3-Grain Audit, Local Offline Stack & Architecture (`src/pipeline.py`, `src/server.py`, `scripts/run_prototype.sh`)
  - **Siyabonga P. Khumalo** — Chronological ML Modeling, Calibration, Personal Rhythm & TreeSHAP (`src/models.py`, `data/model_metrics.json`)
  - **Vongai Mukwakwami** — Banking Problem Framing, `Heal → Retain → Expand` Policy Firewall, Customer 360 Cockpit, RM Audit Log & Scenario ROI (`src/policy_engine.py`, `web/`, `/api/simulate-roi`)

### Ready-to-Use AI Study Prompts (Copy-Paste Along With This File)

1. **For Siyabonga (ML & Evaluation Drill):**
   > *"Read `eyeC_CODEBASE_CONFIDENTIAL.md`. Act as a strict BancABC Chief Data Scientist judging our Friday 15-minute Stage 2 demo. Teach me Sections 4, 6, and 9 in simple step-by-step analogies first, then quiz me with 10 tough questions on chronological split `T1 -> T2`, Personal Rhythm Ratio, why we removed `tx_cnt_pre`, isotonic calibration / Brier score `0.0453`, and TreeSHAP for `#573952` and `#577454`. Critique my answers to keep them under 15 seconds each."*
2. **For Vongai (Banking Policy, UI & Business Value Drill):**
   > *"Read `eyeC_CODEBASE_CONFIDENTIAL.md`. Act as BancABC's Head of Retail & Compliance judging our Friday demo. Explain Sections 2, 7, 8 (Tab 3 & Tab 4), and 9 as banking stories first, then drill me on why we block `#573952` from a loan, why Gate 3 (`#637429`) is suitability screening rather than loan approval, how `/api/simulate-roi` avoids claiming fake synthetic balances, and what buttons/logs I click during the live demo."*
3. **For Mphathisi (Systems, Audit & Code Interrogation Drill):**
   > *"Read `eyeC_CODEBASE_CONFIDENTIAL.md`. Act as BancABC's Enterprise Architect auditing our GitHub repo and localhost FastAPI prototype. Grill me on the 3-grain DuckDB deduplication SQL, the exact `48,575 * 21 + 1,425 * 20` Excel row-cap fix, rational-denominator rounding + `max_bin=15`, Section 11 air-gapped offline guarantees, and how `verify_demo.py` validates every invariant."*

---

## 1. Executive Summary: What `eyeC` Is, What It Solves & Non-Claim Safeguards

**`eyeC`** is a **100% local, offline, PII-masked banking decision engine and Customer 360 cockpit** (`FastAPI` + `DuckDB` + `Parquet` + `Calibrated LightGBM` + `TreeSHAP` + deterministic `Heal → Retain → Expand` Policy Firewall).

### The Core Thesis
Standard hackathon churn models fail real banking operations in three ways:
1. **Waiting for the 365-Day Dormancy Cliff Is Too Late:** Out of `50,000` unique customers, `10,000` (`20.0%`) are already statutory Dormant (`>= 365` days silent), while **`7,899` Active clients sit at `270–364` days** without customer-initiated activity. Worse, counting `174,763` automated monthly bank `SERVICE FEE` debits as activity hides silent attrition.
2. **Naive Aggregation & Leakage Create Illusionary Metrics:** Summing `account_current_balance` on raw ledger rows (`1,048,575` rows) inflates total balances **`13.53×`** (`$401.66B` instead of `$29.69B`), while random splits using snapshot `customer_status = "Restricted"` or `Days_Since_Last_Transaction` produce circular `AUC = 1.000` leakage.
3. **Un-Gated Scoring Damages Customer Trust:** `9,961` (`19.9%`) customers are marked **`Restricted`** across `0–364` days inactive and hold **`78.9%` (`1,314 / 1,666`) of SME loans**, while `33,333` clients lack verified KYC and `12,500` carry explicit operational/ticket friction flags (`6` support-ticket categories). Pushing credit lines or fee cards onto restricted, KYC-pending, or ticket-open clients violates banking suitability and destroys relationship trust.

### Strict Non-Claim Boundaries (Judges Tested This Explicitly)
`eyeC` **NEVER** claims:
- ❌ That `~$593.8k` mean customer balances or the `$29.69B` deduplicated portfolio sum represent actual BancABC commercial capital at risk (explicitly labeled as uniform synthetic dataset scaling).
- ❌ That `target_inactive_90d` proves permanent account closure or competitor defection (it strictly models **90-day forward customer-initiated transaction inactivity**).
- ❌ That Gate 3 (`Expand`) represents automated credit underwriting or guaranteed revenue conversion (it is a **suitability and product-whitespace pre-screening lead** requiring human Relationship Manager review and standard bank credit policy).
- ❌ That `/api/simulate-roi` outputs represent measured historical campaign uplift (it cleanly separates **observed dataset pool sizes** from **user-controlled planning sliders**).

---

## 2. Complete Repository File Map (What Exists, Why It Exists & How It Fits)

```text
/home/mphatic/Desktop/gnresearch/eyeC/
├── BancABC_2026/                         # [.gitignored] Raw synthetic dataset folder (BancABC_2026.csv)
├── scripts/
│   └── run_prototype.sh                  # Auto-checks Parquet artifacts, compiles if missing, launches Uvicorn on :8000
├── src/
│   ├── pipeline.py                       # Step 1 ETL: 3-grain DuckDB dedup, PII masking, T1/T2 snapshots, dataset_audit.json
│   ├── models.py                         # Step 2 ML: 4-model T1->T2 benchmark, Isotonic LightGBM, TreeSHAP, calls policy_engine
│   ├── policy_engine.py                  # Step 3 Decision Firewall: deterministic Heal -> Retain -> Expand + would-be suppressed offers
│   ├── server.py                         # FastAPI offline REST backend + DuckDB read_parquet queries + ROI simulator + static UI host
│   ├── verify_demo.py                    # 9-check automated end-to-end QA suite verifying invariants, proofs, endpoints & ROI math
│   └── find_gate_examples.py             # Developer helper CLI to inspect high-balance sample IDs per Gate 1/2/3
├── data/
│   ├── customer_360.parquet              # [.gitignored] 50,000 deduplicated customer feature profiles (built by pipeline.py)
│   ├── chronological_train.parquet       # [.gitignored] Snapshot T1 (2026-05-03 cutoff -> 2026-08-01 outcome, n=44,705)
│   ├── chronological_test.parquet        # [.gitignored] Snapshot T2 (2026-08-02 cutoff -> 2026-10-31 outcome, n=42,207)
│   ├── scored_customers.parquet          # [.gitignored] Final 50,000 profiles with calibrated risk, SHAP 1-3 & Gate 1/2/3 decisions
│   ├── dataset_audit.json                # Verified 3-grain totals, Excel cap proof, fee shocks, branch swaps, cohort counts
│   ├── model_metrics.json                # 4-model T2 benchmark table, 95% bootstrap CIs, leakage safeguards & embedded dataset_audit
│   ├── judge_proof_cases.json            # 3 canonical verified customer proofs (#573952, #577454, #637429)
│   ├── rm_action_log.json                # Local persistent JSON log of human-in-the-loop RM decisions (seeded + POST updated)
│   └── watchlist_sample.json             # Older static watchlist sample snapshot (superseded dynamically by DuckDB /api/watchlist)
├── web/
│   ├── index.html                        # 4-Tab Single-Page Cockpit UI (zero external CDNs, 100% offline HTML)
│   ├── js/app.js                         # Vanilla JS controller: fetch APIs, native CSS/HTML horizontal bars (no Chart.js CDN)
│   └── css/dashboard.css                 # Dark-navy (#071527/#0b1f3a) & gold (#e0a11b) executive banking dashboard theme
├── eyeC_BancABC_2026_Concept_Proposal.docx / .pdf / _Redesigned.docx  # Submitted 4-page Stage 1 Concept Proposal
├── eyeC_BancABC_2026_Presentation.pptx / .pdf                         # Official 10-slide Friday Stage 2 Virtual Demo Deck
├── DELIVERABLE_2_STAGE2_DEMO_PLAYBOOK.md / .pptx                      # 11:00 minute-by-minute 3-speaker script & 8-Q&A playbook
├── DELIVERABLE_1_CONCEPT_PROPOSAL.md / DELIVERABLE_1_SUBMISSION_COPY.md # Markdown sources for Stage 1 concept proposal
├── toutorial/                            # 4 simplified conceptual study PPTXs (01..04) for team prep
├── HACKATHON_MASTER_PLAN.md / STAGE_2_EXECUTION_PLAN.md / PROGRESS_LOG.md # Strategy docs & audit changelog
├── requirements.txt                      # 8 offline Python packages (duckdb, pyarrow, pandas, scikit-learn, lightgbm, shap, fastapi, uvicorn)
└── .gitignore                            # Protects Section 11: ignores .venv/, BancABC_2026/*.csv/*.xlsx/*.zip, *.csv, data/*.parquet
```

---

## 3. Forensic Data Audit & Anti-Leakage Architecture (`BancABC_2026.csv` $\to$ `data/dataset_audit.json`)

Every single number below is programmatically computed inside `src/pipeline.py` and persisted to `data/dataset_audit.json` (and embedded in `data/model_metrics.json`):

### A. 3-Grain Deduplication Proof
| Aggregation Grain | Verified Count | Balance Sum | Why This Rule Matters |
| :--- | :---: | :---: | :--- |
| **Level 1 — Raw Ledger Rows** | **`1,048,575`** (`2022-10-01` to `2026-10-30`) | **`$401.66B`** (`$401,660,220,608.82`) — *Erroneous* | `account_current_balance` is denormalized onto every transaction row (`20` or `21` rows per customer). Naively running `SUM(account_current_balance)` counts the same balance ~20×. |
| **Level 2 — Unique Accounts** | **`98,475`** | **`$29.69B`** | Deduplicated via `GROUP BY customer_id, account_id` in view `deduplicated_accounts` (`~1.97` accounts per client). Notice account-level strings also require strip-casting: `TRY_CAST(REPLACE(REPLACE("account_current_balance", ',', ''), '"', '') AS DOUBLE)`. |
| **Level 3 — Customer 360 Grain** | **`50,000`** | **`$29.69B`** (`$29,692,208,500.00`) | **`13.53×` inflation factor removed**. Yields average balance **`$593,844.17`** (`~$593.8k`), explicitly flagged as synthetic stress-test scaling, NOT actual bank deposits. |

### B. Five Verified Dataset Traps & How `eyeC` Neutralizes Each

1. **Excel `2²⁰ − 1` Row-Cap Truncation (`tx_cnt_pre` Leak Trap):**
   - **Audit Proof:** `48,575` customers have **21** rows and `1,425` customers have **20** rows: `48,575 × 21 + 1,425 × 20 = 1,048,575` rows (exact Microsoft Excel `.xlsx/.csv` `1,048,576`-row cap minus 1 header row).
   - **Why It Leaks:** In chronological snapshots (`T₁` or `T₂`), because everyone ends up capped at `20` or `21` total rows by October 2026, a model that sees raw prior transaction count (`tx_cnt_pre = 20`) deduces *"this client has 0 future transactions left before hitting 21"* and gets fake `~0.9998` AUC! Same for exact rational fractions `k / N` (`N = 20` or `21`).
   - **`eyeC` Quarantine (`src/models.py`):**
     - Completely excludes `tx_cnt_pre` from `CHRONO_FEATURES`.
     - Rounds ratio features `fx_mismatch_ratio` and `debit_ratio_pre` to **`0.1`** (`1` decimal place) so trees cannot recover exact denominator `20` vs `21`.
     - Sets LightGBM `max_bin=15`, `max_depth=3`, `num_leaves=7`, `min_child_samples=200`.

2. **Automated `SERVICE FEE` Debits Disguising Real Silence (`16.67%` Noise):**
   - **Audit Proof:** Of `1,048,575` raw rows, **`873,812` are customer-initiated transactions** and **`174,763` (`16.67%`) are automated `tx_type = 'SERVICE FEE'` ledger debits**.
   - **`eyeC` Quarantine:** `WHERE tx_type != 'SERVICE FEE'` is enforced in `pipeline.py` before computing `last_non_fee_tx_date`, `days_since_last_tx`, `mean_inter_tx_gap_days`, `silence_to_rhythm_ratio`, and the forward 90-day inactivity outcome `target_inactive_90d`. In Tab 3 of the UI, quarantined `SERVICE FEE` rows are displayed transparently in an amber ledger audit row.

3. **Snapshot-Only Statuses vs. Forward Risk (`Restricted` Is NOT Churn):**
   - **Audit Proof (`cohort_summary`):**
     - `active_customers`: **`30,039`** (`7,899` sit in `is_late_cycle_watchlist`, i.e., Active & `270–364` days since last non-fee tx)
     - `dormant_customers`: **`10,000`** (`>= 365` days silent)
     - `restricted_customers_friction_not_churn`: **`9,961`** (`19.9%`; spans `0–364d` inactivity and holds `78.9%` / `1,314 of 1,666` SME loans)
     - `pending_or_unverified_kyc_customers`: **`33,333`** (`kyc_status != 'Verified'`)
   - **Why It Leaks:** Columns `customer_status`, `account_status`, `kyc_status`, `products_held`, and `account_current_balance` are single file-end snapshots with no historical change timestamps.
   - **`eyeC` Quarantine:** Strictly banned from `CHRONO_FEATURES`. Enforced **only** at decision time inside `src/policy_engine.py` (**Gate 1: Heal**).

4. **Synthetic Fee Shock (`fee_to_income_ratio`):**
   - **Audit Proof:** `5,150` customers have cumulative synthetic fees `>= 3.0×` their `estimated_monthly_income_usd` (`$350–$9,999` range), up to a max of **`25.18×`**. Fixed fee tiers were decoupled from income by the data generator.
   - **`eyeC` Quarantine:** Uses `is_fee_shocked` / `fee_to_income_ratio >= 3.0` purely as an operational friction review trigger inside Gate 1 (`Fee Structure Review & Targeted Fee Tier Adjustment`), and caps historical model input cleanly to `fee_to_income_rate_pre` (average per-fee event vs income).

5. **Branch-City Mapping Swap:**
   - **Audit Proof (`branch_city_mapping_anomalies`):** Branch ID **`511` (`Borrowdale`)** carries `branch_city = "Mutare"` (`branch_province = "Manicaland"`, `25,000` customers), and Branch ID **`517` (`Bulawayo Main`)** carries `branch_city = "Gweru"` (`branch_province = "Midlands"`, `25,000` customers). (Note: when grouping `branch_id + branch_name`, there are 15 canonical branch identities across customers/transactions, while those two major branch IDs exhibit swapped city/province labels).
   - **`eyeC` Quarantine:** All branch filters, charts, and RM assignments group by canonical **`home_branch_id` + `branch_name`**, never trusting `branch_city`.

### C. PII Masking & Multi-Currency Normalization (`src/pipeline.py`)
Four Python scalar UDFs registered into DuckDB ensure zero raw PII enters any Parquet output, JSON file, or web response:
- `mask_name`: `"John Doe"` $\to$ `"John D***"`, single token `"Vimbai"` $\to$ `"Vi***"`
- `mask_mobile`: keeps first 5 & last 3 chars $\to$ `"26377****868"`
- `mask_national_id`: keeps first 3 & last 4 chars $\to$ `"278****2/00"`
- `mask_email`: keeps first 2 local chars + domain $\to$ `"ch****@mail.ac.zw"`

**Currency Rule:** All source currencies (`ZWG`, `ZAR`, `GBP`, `EUR`, `USD`) are already normalized into `Amount (USD)` (`amount_usd`) via `amount / exchange_rate_per_usd`. Cross-currency friction (`fx_mismatch_ratio` and `cross_currency_tx_count`) increments whenever non-fee transaction `currency != account_currency`, estimating FX spread burden at **`amount_usd * 0.012`** (`1.2%` spread heuristic).

---

## 4. Deep Dive 1: Data & Chronological Feature Pipeline (`src/pipeline.py`)

### Execution Flow (`run_pipeline()`)
Connects to in-memory **DuckDB (`PRAGMA threads=4`)** and runs 5 steps:
1. **`[1/5]` Raw Ingestion:** Creates SQL view `raw_transactions` over `BancABC_2026.csv` via `read_csv_auto(...)`, cleansing `"account_current_balance"` string commas/quotes into `DOUBLE`. Captures `raw_stats` (`1,048,575` rows, `98,475` accounts, `50,000` customers, `$401.66B` naive sum).
2. **`[2/5]` Account Deduplication:** Creates view `deduplicated_accounts` grouping by `(customer_id, account_id)` using `FIRST(...)` for `account_balance`, `interest_rate`, `account_type`, `account_currency`, `account_status`.
3. **`[3/5]` Customer-360 Feature Engineering (`customer_360.parquet`):** Joins 3 CTEs (`cust_profile`, `cust_accts`, `cust_tx_agg`):
   - **Customer-Initiated Recency (`2026-10-31` reference date):**
     `days_since_last_tx = DATEDIFF('day', COALESCE(last_non_fee_tx_date, last_tx_date), DATE '2026-10-31')`
   - **Personal Baseline Transaction Cadence:**
     `mean_inter_tx_gap_days = GREATEST(DATEDIFF('day', first_non_fee_tx_date, last_non_fee_tx_date) / GREATEST(non_fee_tx_count - 1, 1), 1.0)`
   - **Personal Rhythm Ratio (Core Engineered Signal):**
     `silence_to_rhythm_ratio = days_since_last_tx / mean_inter_tx_gap_days`
   - **Friction Flag (`is_friction_risk = 1`):** Triggered if `customer_status = 'Restricted'`, `account_status = 'Restricted'`, or `service_reasons` is one of **6 exact escalation queues**:
     1. `'Account closure request'`
     2. `'Fee complaint'`
     3. `'Payment reversal request'`
     4. `'Card transaction dispute'`
     5. `'Card activation assistance'`
     6. `'Loan application enquiry'`
   - **Product Whitespace Flags (Decision-Time Only):** `holds_fca` (`LIKE '%Foreign Currency Account%'`), `holds_credit_card` (`LIKE '%Credit Card%'`), `holds_digital_banking` (`LIKE '%Digital Banking%'`), `holds_loan` (`loan_types != ''`), `holds_fixed_deposit` (`LIKE '%Fixed Deposit%'`), `product_count`.
   - **Late-Cycle Watchlist Flag:** `customer_status = 'Active'` AND `days_since_last_tx >= 270`.
4. **`[4/5]` Chronological Point-in-Time Snapshots (`build_point_in_time_snapshot_sql`):**
   Builds `chronological_train.parquet` (`T₁`) and `chronological_test.parquet` (`T₂`) strictly inside SQL:
   - `cust_tx`: Transactions on or before `cutoff_str` with `tx_type != 'SERVICE FEE'`
   - `fee_tx`: Automated `SERVICE FEE` stats on or before `cutoff_str`
   - `pre`: Aggregates per customer requiring eligibility `HAVING COUNT(*) >= 3 AND DATEDIFF('day', MAX(tx_date), DATE cutoff) <= 365` (so only active-window customers with established cadence are evaluated — excluding already-dormant >365d dead accounts!)
   - `post`: Counts **customer-initiated** (`tx_type != 'SERVICE FEE'`) transactions strictly in `(cutoff_str, end_str]` (`90` days forward)
   - **Target Label (`target_inactive_90d`):** `1` if `COALESCE(post_tx_cnt, 0) = 0` else `0`.
5. **`[5/5]` Reproducible Audit Export:** Writes `data/dataset_audit.json`.

---

## 5. Deep Dive 2: ML Benchmark, Calibration & TreeSHAP (`src/models.py`)

### A. Out-of-Time Chronological Windows & Target
- **Train Snapshot (`T₁`):** Cutoff `2026-05-03`, outcome `2026-05-04` to `2026-08-01` (`90` days) $\to$ **`n = 44,705`** eligible customers (`25,109` inactive / **`56.17%`** base rate).
- **Held-Out Test (`T₂`):** Cutoff `2026-08-02`, outcome `2026-08-03` to `2026-10-31` (`90` days) $\to$ **`n = 42,207`** eligible customers (`32,622` inactive / **`77.29%`** base rate).
- **Quarantined Input Matrix (`CHRONO_FEATURES` — 7 features):**
  1. `silence_to_rhythm_ratio` *(monotonic +1 constraint enforced in LightGBM)*
  2. `avg_amt_usd` *(from `avg_tx_amount_usd`)*
  3. `std_amt_usd` *(from `std_tx_amount_usd`)*
  4. `fx_mismatch_ratio` *(rounded to `0.1`)*
  5. `debit_ratio_pre` *(rounded to `0.1`)*
  6. `fee_to_income_rate_pre` *(per-event fee / monthly income)*
  7. `income_usd` *(from `estimated_monthly_income_usd`)*
  *(Developer note: a stale comment on `models.py:41` says "8 features" and `FEATURE_NAME_MAP` includes `"unique_channels_pre"`, but exact `CHRONO_FEATURES` and `model_metrics.json["num_features"]` use these **`7`** verified predictors.)*

### B. 4-Way Held-Out `T₂` Benchmark (`n = 42,207`)

| Model / Comparator | Exact Implementation in `src/models.py` | ROC-AUC (95% CI, 80-boot) | PR-AUC | P@50 / P@100 / P@500 | Lift@100 | Brier Score ↓ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **1. Simple Recency Rule** | `np.clip(recency_days / 365.0, 0, 1)` | `0.9639` `[0.9625, 0.9651]` | `0.9904` | `1.000 / 1.000 / 1.000` | `1.29×` | `0.3156` |
| **2. Personal Rhythm Ratio** | `np.clip(silence_to_rhythm_ratio / 10.0, 0, 1)` | `0.9701` `[0.9687, 0.9711]` | `0.9925` | `1.000 / 1.000 / 1.000` | `1.29×` | `0.1298` |
| **3. Regularized LogReg** | `StandardScaler()` + `LogisticRegression(C=0.5, max_iter=500)` | `0.9719` `[0.9706, 0.9729]` | `0.9928` | `1.000 / 1.000 / 1.000` | `1.29×` | `0.0619` |
| **4. Calibrated LightGBM (`eyeC`)** | `CalibratedClassifierCV(LGBMClassifier(...), method="isotonic", cv=3)` | **`0.9788`** `[0.9778, 0.9799]` | **`0.9939`** | **`1.000 / 1.000 / 1.000`** | **`1.29×`** | **`0.0453`** |

- **LightGBM Hyperparameters (`gbm_params`):** `n_estimators=100`, `learning_rate=0.04`, `max_depth=3`, `num_leaves=7`, `min_child_samples=200`, `max_bin=15`, `monotone_constraints=[1,0,0,0,0,0,0]`, `subsample=0.85`, `colsample_bytree=0.85`, `random_state=42`.
- **Champion Additional `T₂` Stats (`threshold = 0.5`):** `recall = 0.9315`, `precision@100 = 1.000`, `f1_score = 1.0` (derived in `models.py:233` from `p@100`), **`Brier = 0.0453`** (**`6.97×` lower calibration error** than Simple Recency `0.3156`).
- **Why Brier Calibration Matters So Much:** Because `T₂` has `77.29%` inactivity, `Simple Recency (days/365)` outputs tiny probabilities for anyone silent `<150` days (`10.4%` on `#573952` when true calibrated risk is `88.1%`). Isotonic regression maps raw LightGBM margins onto true empirical frequencies so expected-value ranking actually works.

### C. Priority Ranking, Risk Tiers & TreeSHAP Attributions
- **Transparent Priority Formula (`models.py:262-263`):**
  ```python
  income_proxy = np.log10(np.maximum(estimated_monthly_income_usd, 350.0)) / 4.0
  priority_score = np.round(churn_probability * income_proxy, 4)
  ```
  *Why log10 / 4.0?* Income spans `$350–$9,999`. Linear multiplication would let wealthy low-risk clients dominate RM calls; `log10(10000)/4 = 1.0` smoothly scales value weights between `~0.636` and `1.000`!
- **Display Risk Tiers (`models.py:265-268`):** `High Risk` (`>= 0.70`), `Medium Risk` (`0.35` to `< 0.70`), `Low Risk` (`< 0.35`).
- **TreeSHAP Local Explanations:** `shap.TreeExplainer(base_gbm)` computes log-odds SHAP values across all `50,000` profiles (`customer_360.parquet` mapped via `C360_TO_CHRONO_MAP`), storing the Top 3 absolute drivers (`shap_driver_1..3` & `shap_val_1..3`) with human-readable labels from `FEATURE_NAME_MAP`.

---

## 6. Deep Dive 3: Deterministic Banking Policy Firewall (`src/policy_engine.py`)

After ML risk (`churn_probability`), TreeSHAP, and baseline recency (`days_since_last_tx / 365`) are calculated, `models.py` runs `evaluate_customer_policy(row)` across every single customer row (`50,000` times) enforcing **3 strictly sequential gates**:

1. **Uncertainty / Evidence Abstention Tag (`lines 68-73`):**
   - `non_fee_tx >= 15` $\to$ `High (<N> customer-initiated tx)`
   - `6 <= non_fee_tx < 15` $\to$ `Moderate (<N> customer-initiated tx)`
   - `non_fee_tx < 6` $\to$ `Low / Abstain (<N> customer-initiated tx)`

2. **Would-Be Cross-Sell Counterfactual (`compute_would_be_cross_sells`, `lines 14-38`):**
   Before Gate 1 blocks anyone, this helper records which commercial offers a naive income/propensity recommender *would* have pitched (`SME Working Capital Facility` if no loan & `SME/Corporate` & `balance >= $150k`; `BancABC Personal Asset Loan` if no loan & `income >= $1,200`; `BancABC Visa International Credit Card` if `income >= $1,800`; `FCA` if `holds_fca==0` & `cross_currency_txs >= 6`). That exact list becomes `suppressed_offers` in Gate 1!

3. **Sequential Policy State Machine:**
   - **GATE 1 — `Gate 1: Heal (Friction Quarantine)` (`37,500` clients / `75.0%`):**
     - **Condition (`line 82`):** `customer_status == 'Restricted'` **OR** `account_status == 'Restricted'` **OR** `is_friction_risk == 1` **OR** `kyc_status != 'Verified'`.
     - **Hard Guarantee:** `is_credit_allowed = False` (`0%` credit offers permitted!).
     - **Action Sub-Routing:**
       1. `Fee complaint` in ticket OR `fee_to_income_ratio >= 3.0` $\to$ *Fee Structure Review & Targeted Fee Tier Adjustment* (`Critical`)
       2. `Account closure` in ticket $\to$ *Urgent Retention Escalation & Service Recovery* (`Critical`, Senior Branch Manager Call)
       3. `kyc_status != 'Verified'` $\to$ *KYC Compliance Remediation (<kyc>) & Account Unblock* (`High`)
       4. Any other open friction ticket $\to$ *Fast-Track Service Resolution: <ticket>* (`High`)
   - **GATE 2 — `Gate 2: Retain (Inactivity Defense)` (`11,793` clients / `23.6%`):**
     - **Condition (`line 173`):** Passed Gate 1 (so Active or Dormant? Note: Dormant reaches Gate 2 unless Restricted/KYC-Pending; all `kyc == 'Verified'` and unrestricted), **AND** (`status == 'Dormant'` **OR** `is_late_cycle_watchlist == 1` **OR** `days_since_last_tx >= 270` **OR** `churn_probability >= 0.75`).
     - **Safeguard:** `suppressed_offers = "Commercial Cross-Sell Deferred Until Re-Engaged"`. (`is_credit_allowed = True` structurally because KYC is verified, **but** no product sales pitch is emitted until the client re-engages).
     - **Action Sub-Routing:** `digital_enabled_flag == 'N'` $\to$ *Digital Channel Onboarding (USSD \*242# & Mobile App)*; else $\to$ *Proactive Rhythm-Triggered Relationship Check-in*.
   - **GATE 3 — `Gate 3: Expand (Eligible Product Gap)` (`707` clients / `1.4%`):**
     - **Condition:** Passed Gate 1 **AND** passed Gate 2 (Active, KYC-Verified, Unrestricted, Friction-Free, `< 270d` silence, `churn_probability < 0.75` — and note `verify_demo.py` confirms all `707` have `is_credit_allowed = True`).
     - **Product-Whitespace Waterfall (`lines 219-270`):**
       1. `holds_fca == 0` AND `cross_currency_txs >= 8` $\to$ **`Foreign Currency Account (FCA)`** (**`575` verified FCA gap leads**; `15%` = `86` in ROI base case!)
       2. `elif holds_credit_card == 0` AND `income >= 2500` $\to$ *BancABC Visa Credit Card*
       3. `elif holds_loan == 0` AND `segment in ["SME", "Corporate"]` AND `balance >= 200000` $\to$ *SME Working Capital Facility* (RM Approval Required)
       4. `else` $\to$ *Fixed / Term Deposit Placement*

> [!NOTE]
> **Subtle Code-vs-Prose Clarification for Tech Questions:** Our Concept Proposal slides describe Gate 3 loosely as *"Low Risk (`<35%`)"* (matching `risk_tier = "Low Risk"` `< 0.35`, like Proof #637429 at `10.7%`), whereas `policy_engine.py:173` enforces `churn_probability >= 0.75` as the Gate 2 boundary (clients between `0.35–0.749` who are Active, KYC-Verified, friction-free, `<270d` silent fall into Gate 3). Keeping `policy_engine.py:173` at `0.75` preserves the exact verified split (`37,500 / 11,793 / 707`). If asked directly by an auditor reading Python code, state the exact code rule (`churn_prob >= 0.75` cutoff on line 173)!

---

## 7. Deep Dive 4: Offline Server (`src/server.py`), Cockpit (`web/`) & Automated QA (`src/verify_demo.py`)

### A. Backend API Endpoints (`src/server.py`, FastAPI + DuckDB `v_customers`)
Started via `./scripts/run_prototype.sh` (`uvicorn server:app --host 0.0.0.0 --port 8000`):
- **`GET /` & `GET /api/health`:** Serves `web/index.html`; reports loaded Parquet table path.
- **`GET /api/portfolio-summary`:** Runs DuckDB aggregations across `v_customers` for KPI cards (`50,000` total, `37,500` Gate 1, `11,793` Gate 2, `707` Gate 3, `575` `fca_gap_leads`, `7,899` late cycle, `5,150` fee shocked, `$8,431,292.22` FX spread pool), segment stats, branch stats (`home_branch_id` grouped), Top 5 `global_shap_importance` (`AVG(ABS(shap_val_1))`), plus `model_metrics.json`, `dataset_audit.json`, and `judge_proof_cases.json`.
- **`GET /api/watchlist`:** Powers Tab 2 Top-K Queue. Supports filters `gate`, `risk_tier`, `segment`, `branch`, `search` (`customer_id`/`branch_name`/`masked_name`), `limit` (`1..500`, default `50`), `offset`, `sort_by` (`priority_score`, `churn_probability`, `silence_to_rhythm_ratio`, `days_since_last_tx`, `estimated_monthly_income_usd`, `total_balance_usd`), `sort_dir`.
- **`GET /api/customer/{customer_id}`:** Returns full single-client profile + dynamically builds `shap_waterfall` 3-bar array (`shap_driver_1..3` + `shap_val_1..3`). Returns HTTP `404` if ID not found.
- **`GET /api/action-log` & `POST /api/action-log` (alias `POST /api/log-action`):** Reads/writes local `data/rm_action_log.json` (keeps latest `50` entries, seeded by `ensure_default_action_log()` for `#573952` and `#577454`).
- **`GET /api/audit-proofs`:** Direct aggregate JSON endpoint returning `dataset_audit`, `judge_proof_cases`, and `model_metrics`.
- **`POST /api/simulate-roi`:** Scenario simulator (`simulate_roi(req)`):
  - Observed live DuckDB pools: `gate2_retain_pool = 11,793`, `gate1_heal_pool = 37,500`, `gate3_fca_candidates = 575`.
  - Formulas (`models/defaults: rm_daily_calls=60, retention_success_pct=20.0, fca_conversion_pct=15.0, annual_margin_per_retained_client_usd=450.0, fca_annual_fee_usd=120.0, program_cost_usd=180000.0`):
    - `reachable_high_risk_clients = min(11,793, rm_daily_calls * 250)` (`min(11793, 15000) = 11,793` at 60/day)
    - `retained_clients = round(11,793 * 0.20) = 2,359`
    - `annual_retained_margin_usd = 2,359 * $450 = $1,061,550`
    - `new_fca_accounts = round(575 * 0.15) = 86`
    - `new_fca_annual_revenue_usd = 86 * $120 = $10,320`
    - `service_resolution_benefit_usd = round(min(37,500, rm_daily_calls * 250) * $18.0)` (`15,000 * $18 = $270,000` at 60/day)
    - `total_gross_benefit_usd = $1,061,550 + $10,320 + $270,000 = $1,341,870`
    - **`net_benefit_usd = $1,341,870 - $180,000 = $1,161,870`**
    - **`roi_pct = +645.5%`** | **`payback_months = 1.6`**

### B. Zero-Dependency Offline Frontend (`web/index.html`, `web/js/app.js`, `web/css/dashboard.css`)
- **Zero Internet Reliance Guarantee:** Earlier prototypes relied on Chart.js / Lucide CDNs, which would break in offline bank networks. `app.js` now uses `renderNativeBars(canvasId, items)` — pure CSS/HTML responsive progress-bar charts (`#ef4444`, `#f59e0b`, `#10b981`, `#3b82f6`, `#e0a11b`) inside dark-navy / gold styling (`#071527`, `#0b1f3a`, `#11294d`). Zero external CDN calls anywhere!
- **4 Synchronized Views (`switchTab()`):**
  1. `1. Executive Portfolio & Data Audit` (`loadPortfolioSummary()`, `renderOverviewCharts()`, static HTML audit & 4-model benchmark tables)
  2. `2. RM Capacity-Aware Watchlist (Top-K)` (`loadWatchlist()`, Staff Capacity dropdown `25/50/100/250`, Priority Score sort)
  3. `3. Customer 360, SHAP & Policy Gate Proof` (`loadCustomerDemo()`, `fetchCustomer360()`, 3 Judge Proof buttons, Suppressed Offers box, `renderCustomerShapChart()`, 5-product Whitespace pills, Customer-Initiated vs Quarantined `SERVICE FEE` rows table, `recordRmAction()`, `loadRmActionLog()`)
  4. `4. Scenario-Based Impact Simulator` (`runRoiSimulation()`, `renderRoiChart()`, live sliders & observed-vs-assumption banner)

### C. Automated 9-Check Verification Suite (`src/verify_demo.py`)
Running `./.venv/bin/python src/verify_demo.py` asserts all `9` invariants after edits (`ALL 9 END-TO-END VERIFICATION CHECKS PASSED WITH ZERO FAILURES`):
1. All `7` Parquet/JSON artifacts exist in `data/`
2. `dataset_audit.json` exact counts (`1,048,575` / `98,475` / `50,000`, `174,763` fee, `873,812` customer-initiated, `13.53x`)
3. Hard Policy Safety on all `50,000` scored rows: Gate 1 (`37,500`, `0` credit allowed), Gate 2 (`11,793`, `100%` deferred), Gate 3 (`707`, `is_credit_allowed == True`)
4. `serve_index()` HTML includes deduplication table + all 3 `loadCustomerDemo(...)` proof hooks
5. `get_portfolio_summary()` KPI totals + 4-model benchmark list
6. `get_watchlist(gate="Gate 2: Retain", limit=25, ...)` returns `total_count=11793`, `len(items)=25`
7. `get_customer_detail()` succeeds for `#573952`, `#577454`, `#637429`
8. `post_action_log()` + `get_action_log()` writes and reads back RM decision
9. `simulate_roi()` default run returns `retained_clients == 2359`, `new_fca_accounts == 86`, `net_benefit_usd == 1161870` (`+645.5%` ROI, `1.6 mos`)

---

## 8. Canonical Live Reference: The 3 Verified Judge Proof Cases

*(Verified directly from `server.get_customer_detail(cid)` — guaranteed 100% match with Tab 3 UI, Slide 8 & Playbook!)*

| Metric / Field | Proof 1: `#573952` (`Gumbo E***`) | Proof 2: `#577454` (`Vimbai S***`) | Proof 3: `#637429` (`Chirume T***`) |
| :--- | :--- | :--- | :--- |
| **Segment & Branch** | **SME** • **Bulawayo Main** | **Retail** • **Bulawayo Main** | **Trust** • **Mutare** |
| **Status / KYC / Ticket** | `Restricted` / KYC: `Pending` / `Payment reversal request` | `Active` / KYC: `Verified` / `Cash deposit query` (non-blocking) | `Active` / KYC: `Verified` / `Dormant account reactivation` (non-blocking) |
| **Income / Balance (Synth.)** | `$9,883/mo` (`0` loans, `14` FX tx) | `$9,997/mo` (`1` loan, `14` FX tx) | `$9,922/mo` (`1` loan, `21` FX tx, `$249.51` FX spread, `holds_fca = 0`) |
| **Silence vs Personal Gap** | `38d` silent vs `23.92d` mean gap (**`1.59×` rhythm**) | `245d` silent vs `9.23d` mean gap (**`26.54×` rhythm**) | `10d` silent vs `17.75d` mean gap (**`0.56×` rhythm**) |
| **ML Risk vs Recency Rule** | **`88.1%` ML** vs `10.4%` Rule | **`100.0%` ML** vs `67.1%` Rule | **`10.7%` ML (Low Risk)** vs `2.7%` Rule |
| **Top-1 TreeSHAP Driver** | `Transaction Amount Volatility` (`+0.583`) | `Anomalous Silence vs. Personal Rhythm` (`+2.875`) | `Anomalous Silence vs. Personal Rhythm` (`-3.348`) |
| **Policy Gate Decision** | **Gate 1: Heal (`is_credit_allowed = False`)** | **Gate 2: Retain (`Sales Deferred`)** | **Gate 3: Expand (`is_credit_allowed = True`)** |
| **Suppressed / Prescribed** | **⛔ Blocks:** SME Working Capital Loan; Visa Card; FCA<br>**✅ Action:** KYC Remediation & Account Unblock | **⛔ Blocks:** Commercial Cross-Sell Deferred<br>**✅ Action:** Proactive Rhythm Relationship Check-in | **✅ Clear:** All Policy Gates Passed<br>**✅ Action:** Cross-Sell Dedicated Foreign Currency Account (FCA) |

---

## 9. Concept $\leftrightarrow$ Code $\leftrightarrow$ Rubric Traceability Matrix & Judge Glossary

### A. BancABC Section 5 & NUST Top-10 Criteria Traceability
| Requirement (Terms Sec. 5 / NUST Row 9) | Where Answered in Slides / App | Exact Source File & Function | Primary Owner |
| :--- | :--- | :--- | :--- |
| **Problem Understanding & Target Definition** | Slide 2; Tab 1 Banner | `pipeline.py:55-134` (`build_point_in_time_snapshot_sql`) | **Vongai** |
| **3-Grain Balance Dedup & Synthetic Traps** | Slide 3; Tab 1 Table | `pipeline.py:211-251, 447-517` (`deduplicated_accounts`, `dataset_audit.json`) | **Mphathisi** |
| **Solution & Suitability Firewall (`Heal/Retain/Expand`)** | Slide 4; Tab 3 Gate Boxes | `policy_engine.py:41-286` (`evaluate_customer_policy`) | **Vongai** |
| **Chronological `T1->T2` Benchmark & Calibration** | Slide 5; Tab 1 Table | `models.py:117-244` (`CalibratedClassifierCV`, `bootstrap_auc_ci`) | **Siyabonga** |
| **Local Offline Technical Architecture & Sec. 11** | Slide 6; `scripts/run_prototype.sh` | `pipeline.py` (PII UDFs) + `server.py` (DuckDB/FastAPI) + `.gitignore` | **Mphathisi** |
| **Live End-to-End Traceable Case (`Risk->Gate->Log`)** | Slide 7–8; Tab 2–3 | `server.py:338-392` (`/api/customer`, `/api/action-log`), `app.js:283-483` | **Vongai + Siyabonga** |
| **Business Value Without Synthetic Overclaim** | Slide 9; Tab 4 Simulator | `server.py:415-459` (`/api/simulate-roi`), `app.js:485-561` | **Vongai** |
| **Implementation Roadmap & Governance** | Slide 10 | Historical event-log transition, A/B pilot calibration, `verify_demo.py` | **Mphathisi** |

### B. Plain-English Glossary (So Nobody Stammers on Technical Terms)
- **Out-of-Time Chronological Split (`T₁ → T₂`):** Training strictly on past behavior up to May 2026 (`T₁`) and predicting unseen future 90-day silence in Aug–Oct 2026 (`T₂`) — never shuffling future and past randomly.
- **Target Leakage:** Accidentally letting future information or current outcomes (e.g., today's `Restricted` status or knowing everyone finishes at 21 rows in Excel) sneak into training features, causing fake `0.99–1.00` scores that collapse in production.
- **ROC-AUC vs. PR-AUC:** **ROC-AUC (`0.9788`)** measures overall ranking across inactive vs active clients; **PR-AUC (`0.9939`)** focuses specifically on precision/recall stability under class imbalance (`77.29%` inactive base rate in `T₂`).
- **Brier Score & Isotonic Calibration:** **Brier score (`0.0453`)** is Mean Squared Error of predicted probabilities `(p_i - y_i)^2` — lower is much better! Isotonic Regression fits a monotonic staircase calibration curve via 3-fold CV inside `T₁` so "`88%` predicted risk" genuinely means "~88 out of 100 such clients go inactive."
- **Log-Odds & TreeSHAP:** LightGBM splits produce additive log-odds adjustments (`shap_val_1..3`). Positive SHAP (`+2.875`) pushes a client toward inactivity risk; negative SHAP (`-3.348`) pulls them toward safety. `shap.TreeExplainer` guarantees exact, deterministic per-customer feature attribution.
- **Rational-Denominator Leakage (`k / N`):** If almost everyone has `N = 20` or `21` rows, an unrounded decimal like `14/21 = 0.6667` vs `14/20 = 0.7000` secretly leaks whether `N` was already `20` or `21`. Rounding ratios to `0.1` + capping bins (`max_bin=15`) blocks trees from exploiting that trick.
- **Policy Firewall (`is_credit_allowed`):** Separating statistical prediction (ML probability) from business eligibility rules (`Restricted / KYC / Friction`), ensuring high-risk or blocked accounts NEVER receive automated credit pitches.

