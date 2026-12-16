# Team `eyeC` — Master Progress & Audit Log (BancABC 2026 Universities Hackathon)

- **Team:** Team #7 `eyeC` — Mphathisi Ndlovu (`N02529052A`), Siyabonga P. Khumalo, Vongai Mukwakwami (NUST Computer Science Part 2.2)
- **Current Milestone:** NUST Final Top 10 Selected $\to$ **Stage 1 Concept Proposal Submitted; Stage 2 Virtual Demo Deck (`10` slides), Choreography Playbook & Offline Prototype Verified**
- **Last Verified Run:** `2026-11-16 01:28 CAT` (`ALL 9 END-TO-END VERIFICATION CHECKS PASSED WITH ZERO FAILURES`)

---

## 1. Completed Milestones & Status Summary

| Phase | Deliverable / Engineering Scope | Status | Verification & Output Files |
| :--- | :--- | :---: | :--- |
| **Phase 0: Reviewer Audit** | Extracted & audited `NUST_BancABC_17_Teams_Individual_Improvement_Notes.xlsx` (Row 12: Team #7 `eyeC`) from Zwanane Ulwazi Local Library (`BANKABC HACKATHON`). | ✅ **DONE** | [NUST_BancABC_17_Teams_Individual_Improvement_Notes.xlsx](file:///home/mphatic/Desktop/gnresearch/eyeC/NUST_BancABC_17_Teams_Individual_Improvement_Notes.xlsx) |
| **Phase 1: Data & ML Upgrade** | Upgraded `src/pipeline.py`, `src/policy_engine.py`, and `src/models.py` for 3-grain deduplication, `SERVICE FEE` separation, chronological out-of-time evaluation (`T₁ → T₂`), 4-model benchmarking, and 3 Judge Proof cases. | ✅ **DONE** | [pipeline.py](file:///home/mphatic/Desktop/gnresearch/eyeC/src/pipeline.py), [models.py](file:///home/mphatic/Desktop/gnresearch/eyeC/src/models.py), [policy_engine.py](file:///home/mphatic/Desktop/gnresearch/eyeC/src/policy_engine.py), [dataset_audit.json](file:///home/mphatic/Desktop/gnresearch/eyeC/data/dataset_audit.json), [model_metrics.json](file:///home/mphatic/Desktop/gnresearch/eyeC/data/model_metrics.json), [judge_proof_cases.json](file:///home/mphatic/Desktop/gnresearch/eyeC/data/judge_proof_cases.json) |
| **Phase 2: Refined Proposal** | Built the refined 4-page Stage 1 Concept Proposal (`.docx`, `.pdf`, `.md`) addressing every NUST reviewer item (chronological split, 4-model benchmark, 3-grain deduplication proof, synthetic-scale caveat, concrete customer proofs). | ✅ **DONE** | [eyeC_BancABC_2026_Concept_Proposal.docx](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Concept_Proposal.docx), [eyeC_BancABC_2026_Concept_Proposal_Redesigned.docx](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Concept_Proposal_Redesigned.docx), [eyeC_BancABC_2026_Concept_Proposal.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Concept_Proposal.pdf), [DELIVERABLE_1_CONCEPT_PROPOSAL.md](file:///home/mphatic/Desktop/gnresearch/eyeC/DELIVERABLE_1_CONCEPT_PROPOSAL.md) |
| **Phase 3: Prototype Upgrade** | Upgraded `src/server.py`, `web/index.html`, and `web/js/app.js` with 3-Grain Deduplication table, 4-Model Benchmark, Staff Capacity `Top-K` selector (`K = 25, 50, 100, 250`), 1-Click Judge Proof bar (`#573952`, `#577454`, `#637429`), Suppressed Offers box, Local RM Action Audit Logger (`/api/action-log`), and Scenario ROI Simulator (`/api/simulate-roi`). | ✅ **DONE** | [server.py](file:///home/mphatic/Desktop/gnresearch/eyeC/src/server.py), [index.html](file:///home/mphatic/Desktop/gnresearch/eyeC/web/index.html), [app.js](file:///home/mphatic/Desktop/gnresearch/eyeC/web/js/app.js), [verify_demo.py](file:///home/mphatic/Desktop/gnresearch/eyeC/src/verify_demo.py) |
| **Phase 4: Tutorial Decks** | Generated 4 human-friendly, step-by-step Tutorial PowerPoint decks (`.pptx`, 6 slides each) in `eyeC/toutorial/` and mirrored to `toutorial/`. | ✅ **DONE** | [01_Data_Audit_and_Deduplication_Explained.pptx](file:///home/mphatic/Desktop/gnresearch/eyeC/toutorial/01_Data_Audit_and_Deduplication_Explained.pptx), [02_Chronological_AI_vs_Recency_Rule_Explained.pptx](file:///home/mphatic/Desktop/gnresearch/eyeC/toutorial/02_Chronological_AI_vs_Recency_Rule_Explained.pptx), [03_Heal_Retain_Expand_Policy_Gates_Explained.pptx](file:///home/mphatic/Desktop/gnresearch/eyeC/toutorial/03_Heal_Retain_Expand_Policy_Gates_Explained.pptx), [04_Live_Prototype_Demo_Playbook.pptx](file:///home/mphatic/Desktop/gnresearch/eyeC/toutorial/04_Live_Prototype_Demo_Playbook.pptx) |
| **Phase 5: Stage 2 Deck & Demo Playbook** | Built the 10-slide official Stage 2 Virtual Demo deck (`.pptx` & `.pdf`) compliant with Section 5 T&Cs (`<= 15 min`), created the `11:00` 3-person choreography & 8-Q&A playbook, synced View 4 static HTML copy (`11,793` / `575` / `37,500`), and visually audited all 10 rendered slide PNGs. | ✅ **DONE** | [eyeC_BancABC_2026_Presentation.pptx](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Presentation.pptx), [eyeC_BancABC_2026_Presentation.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Presentation.pdf), [DELIVERABLE_2_STAGE2_DEMO_PLAYBOOK.md](file:///home/mphatic/Desktop/gnresearch/eyeC/DELIVERABLE_2_STAGE2_DEMO_PLAYBOOK.md) |

---

## 2. Key Verified Numbers (Single Source of Truth)

### A. 3-Grain Deduplication & Forensic Dataset Audit (`data/dataset_audit.json`)
- **Level 1 (Raw Ledger Rows):** `1,048,575` rows (`873,812` customer-initiated + `174,763` automated `SERVICE FEE` rows). Naive balance sum = **`$401.66B`**.
- **Level 2 (Unique Accounts):** `98,475` unique accounts (`1.97` accounts per customer).
- **Level 3 (Unique Customers):** `50,000` unique customers. Deduplicated balance sum = **`$29.69B`** (**`13.53×` inflation removed**). Mean balance `~$593.8k` is explicitly caveated as synthetic scaling.
- **Quarantined Synthetic Artefacts:**
  1. **Excel Row-Cap Truncation (`2²⁰ − 1`):** `48,575` customers have `21` rows and `1,425` have `20` rows (`48,575 × 21 + 1,425 × 20 = 1,048,575`). Raw transaction counts and unrounded `k/N` denominators are excluded from ML features.
  2. **Automated `SERVICE FEE` Noise:** `174,763` rows (`16.67%`) excluded from customer-initiated recency and inter-transaction rhythm gaps.
  3. **Status Separation:** `30,039` Active (`0–364d`), `10,000` Dormant (`365–1460d`), `9,961` Restricted (`0–364d` operational/KYC friction routed to Gate 1, never used as a historical churn label).
  4. **Branch-City Mismatches:** Branch `511 Borrowdale` (`Mutare` in `49.9%` of rows) and Branch `517 Bulawayo Main` (`Gweru` in `49.5%` of rows) grouped strictly by canonical `Home_Branch_ID`.

### B. Out-of-Time Chronological Benchmark (`T₁ = 2026-05-03 → 2026-08-01` Train, `T₂ = 2026-08-02 → 2026-10-31` Held-Out Test, `n = 42,207`)
- **1. Simple Recency Rule (Baseline):** `ROC-AUC = 0.9639 [0.9625, 0.9651]`, `PR-AUC = 0.9904`, `P@50 = 1.000`, `P@100 = 1.000`, `Lift@100 = 1.29×`, `Brier = 0.3156`
- **2. Personal Rhythm Ratio (`Silence / Gap`):** `ROC-AUC = 0.9701 [0.9687, 0.9711]`, `PR-AUC = 0.9925`, `P@50 = 1.000`, `P@100 = 1.000`, `Lift@100 = 1.29×`, `Brier = 0.1298`
- **3. Regularized Logistic Regression:** `ROC-AUC = 0.9719 [0.9706, 0.9729]`, `PR-AUC = 0.9928`, `P@50 = 1.000`, `P@100 = 1.000`, `Lift@100 = 1.29×`, `Brier = 0.0619`
- **4. Calibrated LightGBM (Proposed `eyeC`):** **`ROC-AUC = 0.9788 [0.9778, 0.9799]`**, **`PR-AUC = 0.9939`**, **`P@50 = 1.000`**, **`P@100 = 1.000`**, **`Lift@100 = 1.29×`**, **`Brier = 0.0453`** (**`6.97×` lower calibration error** than Simple Recency).

### C. Policy-Gated Portfolio Split & Concrete Judge Proofs (`data/judge_proof_cases.json`)
- **Gate 1 — Heal (`37,500` clients):** `100%` credit cross-sell blocked (`is_credit_allowed = False`).
  - **Proof 1 (`#573952 Gumbo E***`):** SME, Bulawayo Main, `Restricted`, `KYC = Pending`, Ticket = `Payment reversal request`, `$9,883/mo` income, `0` loans $\to$ Suppresses *SME Working Capital Facility, Visa Credit Card, FCA*; routes to KYC & dispute remediation.
- **Gate 2 — Retain (`11,793` clients):** Commercial cross-sell deferred (`Commercial Cross-Sell Deferred Until Re-Engaged`).
  - **Proof 2 (`#577454 Vimbai S***`):** Retail, Bulawayo Main, `Active`, `KYC = Verified`, `$9,997/mo`, `245d` silent vs `9.2d` personal gap (**`26.54×` personal rhythm**), Calibrated ML Risk = `100.0%` vs Recency Rule = `67.1%` $\to$ Routes to RM Priority Retention Call.
- **Gate 3 — Expand (`707` clients):** Active, KYC-Verified, zero friction, low inactivity risk (`<35%`).
  - **Proof 3 (`#637429 Chirume T***`):** Trust, Mutare, `Active`, `KYC = Verified`, `$9,922/mo`, `10d` silent vs `17.8d` personal gap (**`0.56×` personal rhythm**, `10.7%` Low Risk), `21` foreign-currency transactions without an FCA (`$249.51` estimated FX spread) $\to$ Recommends *Cross-Sell Dedicated Foreign Currency Account (FCA)*.

---

## 3. Quick Commands for Demo Day

```bash
# 1. Run all 9 automated verification checks
/home/mphatic/Desktop/gnresearch/eyeC/.venv/bin/python /home/mphatic/Desktop/gnresearch/eyeC/src/verify_demo.py

# 2. Start the 100% offline FastAPI & Customer 360 Cockpit on port 8000
cd /home/mphatic/Desktop/gnresearch/eyeC
./.venv/bin/uvicorn src.server:app --host 0.0.0.0 --port 8000
```
