# eyeC — Stage 2 Execution & Prototype Delivery Plan

> **Goal:** Build an end-to-end, demonstrable, offline-ready working prototype of **eyeC** fulfilling every commitment made in [eyeC_BancABC_2026_Concept_Proposal.pdf](file:///home/mphatic/Desktop/gnresearch/eyeC/eyeC_BancABC_2026_Concept_Proposal.pdf).

---

## 1. System Overview & Architecture

```text
  [Raw BancABC CSV (1.05M rows, 605 MB)]
                  │
                  ▼
  [Phase 1: Ingestion, Audit & Customer-360 Pipeline]
  ├── Deduplicate 98,475 accounts -> 50,000 customers
  ├── Compute Zimbabwe features (FX mismatch, fee shock, cadence)
  ├── Mask PII (National ID, Email, Mobile)
  └── Export: data/customer_360.parquet (< 10 MB, loads in < 0.2s)
                  │
                  ▼
  [Phase 2: ML Modeling, Explainability & Policy Engine]
  ├── Benchmark Logistic Regression vs. LightGBM/XGBoost (Grouped CV)
  ├── Compute calibrated churn risk & late-cycle hazard scores
  ├── Compute TreeSHAP feature attributions & Top-3 reason codes
  ├── Execute Policy Gate (Heal -> Retain -> Expand)
  └── Export: data/scored_customers.parquet
                  │
                  ▼
  [Phase 3: High-Performance FastAPI Backend]
  ├── Endpoints for portfolio KPIs, watchlist tables, single-customer 360
  ├── Real-time Scenario ROI simulation endpoint
  └── Static web server for local frontend (offline-ready)
                  │
                  ▼
  [Phase 4: BancABC Executive Command Center UI]
  ├── View 1: Executive Portfolio & Data Hygiene Dashboard
  ├── View 2: Churn Radar & Late-Cycle Inactivity Watchlist (Top-K)
  ├── View 3: Customer 360° Inspector + Local SHAP Waterfall
  └── View 4: Policy-Gated Next-Best-Action & Interactive ROI Simulator
```

---

## 2. Directory Structure

```text
eyeC/
├── BancABC_2026/
│   └── BancABC_2026.csv            # Raw dataset (kept local, .gitignored)
├── data/
│   ├── customer_360.parquet        # Deduplicated, normalized customer table
│   └── scored_customers.parquet    # Features + ML risk + SHAP + NBO recommendations
├── src/
│   ├── pipeline.py                 # Fast CSV ETL & feature engineering
│   ├── models.py                   # Model training, calibration & SHAP computation
│   ├── policy_engine.py            # Heal -> Retain -> Expand business logic
│   └── server.py                   # FastAPI application & API endpoints
├── web/
│   ├── index.html                  # Single-page executive dashboard
│   ├── css/
│   │   └── dashboard.css           # BancABC Navy/Gold styling
│   └── js/
│       └── app.js                  # Dynamic data binding & live charts
├── scripts/
│   └── run_prototype.sh            # One-click startup script
├── .gitignore                      # Prevents committing raw bank CSV / virtualenv
└── requirements.txt                # Python dependencies
```

---

## 3. The 4 Core Views & Golden Demo Script

### Demo Flow (10–12 minutes total):
1. **Introduction & Portfolio Health (2 mins):** Launch `http://localhost:8000`, show View 1 summary stats (`50,000` clients, `USD 593.8k` balance, `39.9%` disrupted), highlight the Data Hygiene Audit banner proving zero leakage and cleaned branch/numeric anomalies.
2. **Watchlist & Triage (2 mins):** Switch to View 2, show the Acute Friction queue (`9,961` accounts, `78.9%` SME loans trapped) and the Late-Cycle Active Watchlist (`~7,510` accounts near 365 days). Adjust the `Top-K` slider to 50 accounts.
3. **Deep Customer 360 & SHAP Drilldown (4 mins):** Pick a customer (e.g. `Customer 715360` or `Customer 336482`), show their profile, explain the exact Top-3 SHAP factors driving risk.
4. **Policy-Gated Action & ROI Simulation (3 mins):** Show why credit is locked if status is Restricted (`Gate 1: Heal First`), reveal the recommended action and tailored outreach script, adjust the ROI slider to demonstrate net retained dollar profit.
5. **Q&A Buffer (3 mins):** Defend methodology, leakage prevention, and model calibration.

