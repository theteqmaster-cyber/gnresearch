# Deliverable 1 — Ready-to-Paste Submission Kit (NUST Stage 1)

Use this checklist and exact copy-paste blocks to submit cleanly today (**12 Nov 2026**).

---

## Step 1: NUST WhatsApp Group Post *(Strictly Team Details Only)*

Dr Ndlovu explicitly instructed: *"post ONLY the following information... There is no need to post your project proposal in this WhatsApp group."*

```text
Team Name: eyeC
Team Members:
1. Mphathisi Ndlovu — Computer Science 2.2
2. Siyabonga P. Khumalo — Computer Science 2.2
3. Vongai Mukwakwami — Computer Science 2.2
```

---

## Step 2: NUST Google Form — Project Idea Copy *(Point 5A)*

### Proposed Project Title
`eyeC: Customer Retention, Value Intelligence & Policy-Gated Cross-Sell Engine for BancABC`

### Short Project Idea Summary *(What we intend to build + Banking Problem + AI & Analytics + Innovation)*

> **What we intend to build & the banking problem:**  
> We are building **eyeC**, a focused 4-component banking customer-intelligence system (**Executive Portfolio Dashboard**, **Churn & Watchlist Radar**, **Customer 360° + SHAP Inspector**, and **Policy-Gated Next-Best-Action & ROI View**) built on BancABC's `1,048,575`-row transaction dataset (`50,000` unique customers across `98,475` accounts). Our dataset audit identified two distinct attrition mechanisms affecting nearly `40%` of accounts: **(1) Silent Attrition** (`10,000` `Dormant` accounts past a strict `365`-day inactivity threshold with `5.2x` slower cadence, plus `~7,510` currently `Active` clients at `273–364` days recency forming a Late-Cycle Watchlist) and **(2) Acute Friction Freezes** (`9,961` `Restricted/Frozen` clients locked strictly inside `6` high-friction service ticket types, holding `78.9%` of all `SME Working Capital` loans). Meanwhile, `80%` lack a `Foreign Currency Account` despite averaging `16.78/21` cross-currency transactions, `75%` lack cards or loans, `33.3%` lack digital banking, and `10.3%` incur cumulative service fees `>= 3x` monthly income.
>
> **How we intend to use AI & Data Analytics:**  
> Following `CRISP-DM`, we normalize transactions cleanly to an accurate `50,000`-customer grain (`Customer 360`)—preventing `~21x` balance overcounting, quarantining `1:1` target leaks (`account_status`, `kyc_status`), and flagging branch master-data anomalies. We benchmark calibrated **Logistic Regression** and **XGBoost / LightGBM** models using leakage-free Customer-Grouped CV (`ROC-AUC`, `PR-AUC`, `Precision@Top-K`), paired with **`TreeSHAP` reason codes** so branch officers understand exactly why each client is flagged.
>
> **What makes our solution innovative:**  
> Instead of outputting black-box scores or pitching credit cards to unhappy frozen accounts, **eyeC** enforces a strict **Heal → Retain → Expand Policy Gate**, ranks daily **Top-K** Relationship Manager queues by Risk × Value, cleanly separates observed dataset figures from scenario ROI assumptions, protects PII (`Section 11`), and scopes long-term continuous outcome calibration for BancABC's ownership (`Section 10`).

---

## Step 3: Concept Proposal Upload Checklist *(Point 5B & Point 6)*

* [x] Exported final 3-page PDF ready to upload: **[eyeC_BancABC_2026_Concept_Proposal.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Concept_Proposal.pdf)** (source: [eyeC_BancABC_2026_Concept_Proposal.docx](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Concept_Proposal.docx))
* [ ] Verify the uploaded PDF matches the exact Team Name (`eyeC`) and Project Title entered in the Google Form.
* [ ] Confirm **ALL 3 team members** (`Mphathisi Ndlovu`, `Siyabonga P. Khumalo`, `Vongai Mukwakwami`) submit the NUST Google Form **individually**, each attaching the exact same PDF today (**12 Nov**).
* [ ] Keep repos **private**, `.gitignore` [BancABC_2026.csv](file:///home/mphatic/Desktop/gnresearch/eyeC/BancABC_2026/BancABC_2026.csv), and never share raw dataset rows externally (`Section 11`).
