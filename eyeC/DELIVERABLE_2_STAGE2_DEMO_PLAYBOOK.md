# Team `eyeC` — Friday 20 Nov Stage 2 Virtual Demo & Q&A Playbook

- **Total Cap (Official BancABC Rules, Section 5):** `15:00` maximum total presentation + live demo
- **Target Pacing:** **`6:00` Slides + `5:00` Live Demo = `11:00` Delivered**, leaving **`4:00` clean buffer for Judge Q&A**
- **Deck Files:** [eyeC_BancABC_2026_Presentation.pptx](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Presentation.pptx) & [eyeC_BancABC_2026_Presentation.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Presentation.pdf)
- **Live Offline App:** `http://localhost:8000` (started via `./scripts/run_prototype.sh`)

---

## 1. Pre-Flight Checklist (15 Minutes Before Joining the Call)

Run in one terminal before screen-sharing:
```bash
cd /home/mphatic/Desktop/gnresearch/eyeC
./.venv/bin/python src/verify_demo.py
./scripts/run_prototype.sh
```
1. Confirm `ALL 9 END-TO-END VERIFICATION CHECKS PASSED WITH ZERO FAILURES`.
2. Open two browser tabs / windows ready on the presenter's machine (`Mphathisi` shares screen):
   - **Window A:** [eyeC_BancABC_2026_Presentation.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Presentation.pdf) in Full-Screen Presentation Mode (`Slide 1`).
   - **Window B:** `http://localhost:8000` in Firefox, hard-refreshed (`Ctrl + Shift + R`), sitting on **Tab 1 (`Executive Portfolio & Data Audit`)**.
3. Keep `Zoom / Teams` mic checks tested so Mphathisi, Siyabonga, and Vongai hand off without "can you hear me?" delays.

---

## 2. Minute-by-Minute Choreography (`11:00` Total Scripted Run)

### Part A — Slide Deck (`0:00 – 6:15`, Slides 1 to 6)

| Time | Slide | Lead Speaker | Exact Talking Anchor (Natural, Not Robotic) & Slide Transition Cue |
| :--- | :---: | :--- | :--- |
| **`0:00 – 0:30`** | **Slide 1** (Title) | **Mphathisi** | *"Good morning judges. We are Team `eyeC` from NUST Computer Science Part 2.2 — I'm Mphathisi (`Data & Architecture`), joined by Siyabonga (`ML & Calibration`) and Vongai (`Policy Gates & Cockpit`). Today we'll show why an evidence-aware, policy-gated next-best-action engine beats just building another high-AUC churn score. Vongai will start with the banking problem."* |
| **`0:30 – 1:15`** | **Slide 2** (Problem) | **Vongai** | *"Banks usually spot churn too late—after 365 days of statutory dormancy (`10,000` accounts in this file), while `7,899` active clients are quietly slipping in days `270–364`. Worse, `9,961` accounts marked `Restricted` aren't voluntary churn—they hold `78.9%` of SME loans and sit behind payment disputes or Pending KYC (`33,333` clients). Pitching a loan into a frozen account destroys trust, and branch staff can't call `12,000` people a day. Next slide, Mphathisi shows what we found in the data first."* |
| **`1:15 – 2:45`** | **Slide 3** (Data Audit) | **Mphathisi** | *"Before training any model, we audited all `1,048,575` rows in `BancABC_2026.csv` and caught five traps. First, summing balances at row level gives a fake **`$401.66B`**. Deduplicating to `98,475` accounts and `50,000` customers cuts **`13.53×` inflation** down to `$29.69B`—and we prominently caveat that `~$593.8k` average balances are synthetic stress-test scale, not real bank money. Second, we quarantined `174,763` automated `SERVICE FEE` rows so bank fees don't disguise customer silence, quarantined the `48,575×21 + 1,425×20` Excel row-cap truncation, separated file-end statuses from training features, and grouped branches by `Home_Branch_ID` to fix the `511/517` city swaps. Over to Vongai on our policy firewall."* |
| **`2:45 – 4:15`** | **Slide 4** (Solution) | **Vongai** | *"Instead of pushing offers straight from a churn score, `eyeC` runs every client through three sequential gates — **Heal, Retain, Expand**: Gate 1 (`Heal`, `37,500` clients) **hard-blocks 100% of credit offers** whenever Status is Restricted, KYC isn't Verified, or a ticket is open. Gate 2 (`Retain`, `11,793` clients) defers cross-selling on cooling Active clients and prioritizes RM check-ins by expected value. Only Gate 3 (`Expand`, `707` clients) — Active, KYC-verified, low risk — unlocks verified gaps like Foreign Currency Accounts. Now Siyabonga will walk through how we trained and validated the AI."* |
| **`4:15 – 5:45`** | **Slide 5** (AI & Validation) | **Siyabonga** | *"Using `Days_Since_Last_Transaction` on a random split produces fake `1.000` leakage. So we trained strictly at snapshot `T₁` (May 2026, `44,705` clients) to predict future 90-day customer-initiated inactivity on held-out `T₂` (Aug–Oct 2026, `42,207` clients). Our key engineered signal is **Personal Rhythm Ratio** — current silence divided by that specific client's normal gap. On held-out `T₂`, **Calibrated LightGBM hit `0.9788` ROC-AUC** vs `0.9639` for simple recency, and isotonic calibration cut **Brier error `6.97×`** (`0.3156` down to `0.0453`) with TreeSHAP explanations. Crucially, we caveat that synthetic patterns drive part of that AUC, `90d` inactivity is not confirmed departure, and Gate 3 is suitability pre-screening, not loan approval."* |
| **`5:45 – 6:15`** | **Slide 6** (Architecture) | **Mphathisi** | *"Everything runs 100% offline in three local stages: DuckDB deduplication & PII masking, our LightGBM + Policy firewall, and a local FastAPI cockpit on `localhost:8000` with zero cloud or external LLM uploads. Let's switch to the live prototype on **Slide 7**."* |

---

### Part B — Live Prototype Walkthrough (`6:15 – 11:00`, `http://localhost:8000`)

| Time | Tab & Clicks | Lead Speaker | What to Point At & Say Live |
| :--- | :--- | :--- | :--- |
| **`6:15 – 7:05`** | **Tab `1. Executive Portfolio & Data Audit`** | **Mphathisi** | 1. Point to the top amber **Governance Banner** (synthetic-scale caveat & target separation).<br>2. Point to the **3-Grain Balance Deduplication Table** (`1,048,575` rows `$401.66B` $\to$ `98,475` accounts $\to$ `50,000` customers `$29.69B`).<br>3. Scroll down to the live **Held-Out Benchmark Table** (`0.9639` Recency $\to$ `0.9701` Rhythm $\to$ `0.9719` LogReg $\to$ `0.9788` Calibrated LightGBM, `Brier 0.0453`). |
| **`7:05 – 7:55`** | **Click Tab `2. RM Capacity-Aware Watchlist (Top-K)`** | **Siyabonga** | 1. Show **Staff Capacity (Top-K)** set to `Top 50 (2 RM Shifts)`, switch it live to **`Top 25 (1 RM Shift)`** $\to$ click **Apply Queue Filter**.<br>2. Point to **Sort Priority = `Priority Score (Risk × Income Proxy)`**.<br>3. Highlight one row's **`Personal Rhythm`** and **`ML Risk vs Recency Rule`** + the red `⛔ Suppressed` vs green `✓ Eligible` badge. |
| **`7:55 – 10:05`** | **Click Tab `3. Customer 360, SHAP & Policy Gate Proof`** | **Vongai** (drives clicks) + **Siyabonga** (reads SHAP) | **1. Click `Proof 1: #573952 (Gumbo E*** — Gate 1 Credit Suppressed)`:**<br>  - **Vongai:** *"Here is a complete SME case (`$9,883/mo` income, `Bulawayo Main`, `0` loans). A naive model pitches credit. Look at the top-left: Status=`Restricted`, KYC=`Pending`, Ticket=`Payment reversal request`."*<br>  - **Siyabonga:** *"TreeSHAP on the right explains the `88.1%` score (`Transaction Amount Volatility +0.583`), while `SERVICE FEE` rows are quarantined below."*<br>  - **Vongai:** *"Our Policy Box explicitly suppresses `[SME Working Capital Facility; Visa Card; FCA]`. Now as an RM, I click **`1. Log Credit Suppression & Service Escalation`** — and you see it record in our live **Local RM Action Audit Logger**."*<br>**2. Click `Proof 2: #577454 (Vimbai S*** — 26.5× Personal Rhythm Alert)`:**<br>  - **Siyabonga:** *"Active & KYC-verified Retail client (`Bulawayo Main`, `$9,997/mo`), normally transacts every `9.2` days, now silent `245` days — **`26.54×` her personal rhythm** (`100.0%` ML risk vs `67.1%` recency rule) $\to$ **Gate 2: Retain**."*<br>**3. Click `Proof 3: #637429 (Chirume T*** — 0.56× Rhythm + FCA Expand)`:**<br>  - **Vongai:** *"Active & KYC-verified Trust client (`Mutare`, `$9,922/mo`), silent only `10` days vs `17.8` day normal rhythm (`0.56×`, `10.7%` Low Risk) with `21` FX transactions (`$249.51` est. spread) and no FCA (`holds_fca=0`). Gate turns green $\to$ eligible **Foreign Currency Account (FCA)** lead."* |
| **`10:05 – 11:00`** | **Click Tab `4. Scenario-Based Impact Simulator` $\to$ Back to Slides 9 & 10** | **Vongai** (Tab 4 + Slide 9) + **Mphathisi** (Slide 10 Close) | 1. On Tab 4: **Vongai** points to the disclaimer banner (*"`11,793` Gate 2 Retain clients, `575` Gate 3 FCA Gap clients, `37,500` Gate 1 Heal clients vs user-controlled assumptions"*), drags **Daily RM Outreach Capacity (`60 calls/day`)** and **Annual Net Revenue Margin (`$450 / yr`)** to show live scenario calculation (`2,359` retained clients, `86` new FCAs, `$1.16M` illustrative net benefit, `+645.5%` ROI).<br>2. Switch back to **Slide 9 & 10** for 30s closing: **Mphathisi** summarizes on-premise pilot next steps (`A/B` control group + real historical KYC timestamps) and opens **4 full minutes for Judge Q&A**. |

---

## 3. Emergency Backup Plan (If Screen-Share or Browser Lags)
- **Do NOT panic:** Slide 8 of [eyeC_BancABC_2026_Presentation.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Presentation.pdf) contains the complete verified metrics and outcomes for **`#573952`**, **`#577454`**, and **`#637429`**. Talk through Slide 8 calmly while refreshing `http://localhost:8000` in the background.

---

## 4. Tough Judge Q&A Cheat Sheet (Using the "15s Lane Answer + Bridge" Rule)

> **Golden Teamwork Rule:** Whoever owns the question's lane **answers first for ~15 seconds** with 1 concrete fact + 1 number. If the judge digs deeper into code/infrastructure, **bridge smoothly to Mphathisi** (*"Mphathisi can add how that check is implemented in the pipeline/server"*). Never interrupt a teammate mid-sentence!

| Likely Hard Judge Question | First Responder | 15-Second Crisp Answer + Optional Bridge |
| :--- | :--- | :--- |
| **Q1: "Your LightGBM AUC is `0.9788` and Recency is `0.9639`. Isn't `0.9788` suspiciously high or leaky?"** | **Siyabonga** | *"Fair challenge. On the full eligible cohort `T₂`, synthetic decay alone gives Simple Recency `0.9639` AUC. We prevented leakage by excluding `Status`, `KYC`, `Balance`, `Days_Since_Last`, `SERVICE FEE` rows, and raw 21-row counts (`max_bin=15`), and evaluating strictly out-of-time (`T₁` May $\to$ `T₂` Aug–Oct, `n = 42,207`). Our biggest genuine gain isn't just `+1.5%` AUC — it's cutting **Brier calibration error `6.97×`** (`0.3156` to `0.0453`) so probability-weighted priority scoring is reliable."* |
| **Q2: "Why did you block `#573952 Gumbo E***` from an SME loan if he earns `$9,883/month` and has zero loans?"** | **Vongai** | *"Because banking suitability comes before propensity. Even though Gumbo E*** earns `$9,883/mo`, his snapshot shows `Account_Status = Restricted`, `KYC_Status = Pending`, and an open `Payment reversal request` ticket. Under RBZ compliance and customer care, pitching credit before resolving KYC and the reversal dispute hurts trust and creates bad risk — so Gate 1 hard-blocks credit (`is_credit_allowed = FALSE`) until healed."* |
| **Q3: "How did you verify `$401.66B` vs `$29.69B`, and are you claiming BancABC is losing billions?"** | **Mphathisi** | *"No — we never claim synthetic balances are real bank losses. Each customer has 20–21 rows in the CSV with `account_current_balance` repeated on every transaction, inflating a naive sum `13.53×` to `$401.66B`. Deduplicating `Account_Number → Customer_ID` gives `$29.69B` (`~$593.8k` avg), which we explicitly label as synthetic dataset scale—that's why our ROI simulator uses realistic `$450/yr` per-client net margins instead."* |
| **Q4: "Is Gate 3 approving loans or predicting confirmed product take-up?"** | **Vongai** | *"Neither — Gate 3 is strictly a pre-screening **suitability and need indicator** (for example, `#637429 Chirume T***` executing `21` FX transactions without an FCA). Any loan or card recommendation still goes through a human RM review logged in our Audit Trail and BancABC's official credit underwriting."* |
| **Q5: "What happens if a new customer only has 2 or 3 transactions?"** | **Siyabonga** | *"We compute an Evidence Confidence badge on every client. Clients with sparse non-fee transaction history are flagged `Moderate / Low Evidence` so RMs don't blindly trust unstable personal-rhythm ratios — and Mphathisi can note how `verify_demo.py` validates boundary edge cases."* |
| **Q6: "Did you test where all 21-row truncation came from, and how did you stop LightGBM from memorizing it?"** | **Mphathisi** | *"Yes — `48,575 × 21 + 1,425 × 20 = 1,048,575`, the exact `2²⁰ − 1` Excel data-row limit. When unrounded ratios (`k/N`) or raw transaction counts entered the trees, LightGBM memorized the denominator. We removed raw `tx_cnt_pre`, rounded ratios (`fx_mismatch_ratio`, `debit_ratio_pre`) to `0.1`, applied `max_bin=15`, and enforced a monotonic constraint on personal rhythm."* |
| **Q7: "How is customer privacy protected if a bank deploys or demos this?"** | **Mphathisi** | *"100% local and offline: all PII (`name`, `email`, `phone`, `national_id`) is masked at ingestion in `pipeline.py`, raw files are `.gitignored`, the dashboard runs purely on `localhost:8000` via DuckDB + Parquet, and zero bank data ever touches external APIs or cloud LLMs."* |
| **Q8: "If you win and move to a real pilot at BancABC, what breaks first and what do you need from the bank?"** | **Mphathisi** *(opens)* + **Siyabonga** | *"First, we replace snapshot status fields with true historical timestamped KYC/account-status event logs so past features stay 100% pure; second, we replace the synthetic balance scale with real net-interest and fee margins; and third, we run a controlled A/B RM pilot to measure real retention uplift and re-tune calibration monthly."* |
