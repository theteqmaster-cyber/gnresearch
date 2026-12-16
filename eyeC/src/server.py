"""
eyeC FastAPI Backend Server
Serves real-time Portfolio KPIs, 3-Grain Deduplication & Dataset Audit Proofs,
4-Model Chronological Benchmark Metrics, Top-K Capacity Watchlist Filtering,
Masked Customer 360 Drilldowns, TreeSHAP Vectors, Policy Gate Offer-Suppression
Cards, Local Non-Production RM Action Logging, and Scenario ROI Simulation.
"""

import os
import json
import time
import duckdb
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
WEB_DIR = os.path.join(BASE_DIR, "web")
SCORED_PARQUET = os.path.join(DATA_DIR, "scored_customers.parquet")
CUSTOMER_360_PARQUET = os.path.join(DATA_DIR, "customer_360.parquet")
METRICS_JSON = os.path.join(DATA_DIR, "model_metrics.json")
AUDIT_JSON = os.path.join(DATA_DIR, "dataset_audit.json")
JUDGE_PROOFS_JSON = os.path.join(DATA_DIR, "judge_proof_cases.json")
ACTION_LOG_JSON = os.path.join(DATA_DIR, "rm_action_log.json")

app = FastAPI(
    title="eyeC Executive Intelligence API",
    description="Evidence-Aware Customer Inactivity Early-Warning & Policy-Gated Cross-Sell Engine for BancABC",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = duckdb.connect(database=":memory:")
db.execute("PRAGMA threads=4;")


def get_active_table():
    if os.path.exists(SCORED_PARQUET):
        return SCORED_PARQUET
    elif os.path.exists(CUSTOMER_360_PARQUET):
        return CUSTOMER_360_PARQUET
    return None


def init_db_views():
    tbl = get_active_table()
    if tbl:
        db.execute(f"CREATE OR REPLACE VIEW v_customers AS SELECT * FROM read_parquet('{tbl}')")


def ensure_default_action_log():
    if not os.path.exists(ACTION_LOG_JSON):
        seed_entries = [
            {
                "timestamp": "2026-11-14 21:30:12",
                "customer_id": "573952",
                "masked_name": "Gumbo E***",
                "segment": "SME",
                "active_gate": "Gate 1: Heal (Friction Quarantine)",
                "decision_type": "Suppress Credit & Escalate KYC/Dispute",
                "suppressed_offers": "SME Working Capital Facility (Credit Line); BancABC Visa International Credit Card; Foreign Currency Account (FCA)",
                "staff_note": "Verified Status=Restricted, KYC=Pending, Ticket=Payment reversal request. Blocked all loan/card prompts; routed to Branch Compliance."
            },
            {
                "timestamp": "2026-11-14 21:31:05",
                "customer_id": "577454",
                "masked_name": "Vimbai S***",
                "segment": "Retail",
                "active_gate": "Gate 2: Retain (Inactivity Defense)",
                "decision_type": "Assign RM Retention Call",
                "suppressed_offers": "Commercial Cross-Sell Deferred Until Re-Engaged",
                "staff_note": "245d silent vs 9.2d personal rhythm (26.5x gap ratio). Assigned priority retention check-in."
            }
        ]
        with open(ACTION_LOG_JSON, "w") as f:
            json.dump(seed_entries, f, indent=2)


@app.on_event("startup")
def startup_event():
    init_db_views()
    ensure_default_action_log()


@app.get("/api/health")
def health_check():
    tbl = get_active_table()
    return {
        "status": "online",
        "data_loaded": tbl is not None,
        "table_path": tbl
    }


@app.get("/api/portfolio-summary")
def get_portfolio_summary():
    tbl = get_active_table()
    if not tbl:
        raise HTTPException(status_code=503, detail="Customer dataset not yet compiled. Run pipeline.py.")

    init_db_views()

    summary_row = db.execute("""
        SELECT
            COUNT(*) AS total_customers,
            ROUND(SUM(total_balance_usd), 2) AS total_deposit_pool_usd,
            ROUND(AVG(total_balance_usd), 2) AS avg_balance_usd,
            COUNT(CASE WHEN customer_status = 'Active' THEN 1 END) AS active_count,
            COUNT(CASE WHEN customer_status = 'Dormant' THEN 1 END) AS dormant_count,
            COUNT(CASE WHEN customer_status = 'Restricted' THEN 1 END) AS restricted_count,
            COUNT(CASE WHEN active_gate LIKE 'Gate 1%' THEN 1 END) AS gate_1_heal_count,
            COUNT(CASE WHEN active_gate LIKE 'Gate 2%' THEN 1 END) AS gate_2_retain_count,
            COUNT(CASE WHEN active_gate LIKE 'Gate 3%' THEN 1 END) AS gate_3_expand_count,
            COUNT(CASE WHEN active_gate LIKE 'Gate 3%' AND holds_fca = 0 THEN 1 END) AS fca_gap_leads,
            ROUND(SUM(CASE WHEN customer_status = 'Active' THEN total_balance_usd ELSE 0 END), 2) AS active_balance_usd,
            ROUND(SUM(CASE WHEN customer_status = 'Dormant' THEN total_balance_usd ELSE 0 END), 2) AS dormant_balance_usd,
            ROUND(SUM(CASE WHEN customer_status = 'Restricted' THEN total_balance_usd ELSE 0 END), 2) AS restricted_balance_usd,
            COUNT(CASE WHEN is_late_cycle_watchlist = 1 THEN 1 END) AS late_cycle_watchlist_count,
            ROUND(SUM(CASE WHEN is_late_cycle_watchlist = 1 THEN total_balance_usd ELSE 0 END), 2) AS late_cycle_balance_usd,
            COUNT(CASE WHEN is_friction_risk = 1 THEN 1 END) AS friction_risk_count,
            COUNT(CASE WHEN is_fee_shocked = 1 THEN 1 END) AS fee_shocked_count,
            COUNT(CASE WHEN holds_fca = 0 THEN 1 END) AS fca_whitespace_count,
            COUNT(CASE WHEN holds_credit_card = 0 THEN 1 END) AS card_whitespace_count,
            COUNT(CASE WHEN holds_loan = 0 THEN 1 END) AS loan_whitespace_count,
            ROUND(SUM(est_fx_spread_paid_usd), 2) AS est_annual_fx_spread_pool_usd
        FROM v_customers
    """).df().to_dict(orient="records")[0]

    gate_stats = db.execute("""
        SELECT
            active_gate,
            COUNT(*) AS count,
            ROUND(SUM(total_balance_usd), 2) AS balance_usd
        FROM v_customers
        GROUP BY active_gate
    """).df().to_dict(orient="records")

    risk_stats = db.execute("""
        SELECT
            risk_tier,
            COUNT(*) AS count,
            ROUND(SUM(total_balance_usd), 2) AS balance_usd
        FROM v_customers
        GROUP BY risk_tier
    """).df().to_dict(orient="records")

    currency_stats = db.execute("""
        SELECT
            primary_account_currency AS currency,
            COUNT(*) AS count,
            ROUND(SUM(total_balance_usd), 2) AS balance_usd
        FROM v_customers
        GROUP BY primary_account_currency
        ORDER BY count DESC
    """).df().to_dict(orient="records")

    segment_stats = db.execute("""
        SELECT
            customer_segment AS segment,
            COUNT(*) AS count,
            COUNT(CASE WHEN churn_probability >= 0.65 THEN 1 END) AS high_risk_count,
            ROUND(SUM(total_balance_usd), 2) AS balance_usd
        FROM v_customers
        GROUP BY customer_segment
        ORDER BY count DESC
    """).df().to_dict(orient="records")

    branch_stats = db.execute("""
        SELECT
            home_branch_id,
            branch_name,
            COUNT(*) AS customers,
            COUNT(CASE WHEN churn_probability >= 0.65 THEN 1 END) AS high_risk_count,
            COUNT(CASE WHEN active_gate LIKE 'Gate 1%' THEN 1 END) AS heal_count
        FROM v_customers
        GROUP BY home_branch_id, branch_name
        ORDER BY high_risk_count DESC
    """).df().to_dict(orient="records")

    shap_global = db.execute("""
        SELECT
            shap_driver_1 AS label,
            ROUND(AVG(ABS(shap_val_1)), 4) AS mean_abs_shap
        FROM v_customers
        GROUP BY shap_driver_1
        ORDER BY mean_abs_shap DESC
        LIMIT 6
    """).df().to_dict(orient="records")

    model_metrics = None
    if os.path.exists(METRICS_JSON):
        with open(METRICS_JSON, "r") as f:
            model_metrics = json.load(f)
        model_metrics["global_shap_importance"] = shap_global

    dataset_audit = None
    if os.path.exists(AUDIT_JSON):
        with open(AUDIT_JSON, "r") as f:
            dataset_audit = json.load(f)

    judge_proofs = []
    if os.path.exists(JUDGE_PROOFS_JSON):
        with open(JUDGE_PROOFS_JSON, "r") as f:
            judge_proofs = json.load(f)

    return {
        "kpis": summary_row,
        "gates": gate_stats,
        "risk_tiers": risk_stats,
        "currencies": currency_stats,
        "segments": segment_stats,
        "branches": branch_stats,
        "model_metrics": model_metrics,
        "dataset_audit": dataset_audit,
        "judge_proofs": judge_proofs
    }


@app.get("/api/watchlist")
def get_watchlist(
    gate: Optional[str] = Query("all", description="all, heal, retain, expand, or Gate 1/2/3"),
    risk_tier: Optional[str] = Query("all", description="all, High Risk, Medium Risk, Low Risk"),
    segment: Optional[str] = Query("all", description="all, Retail, SME, Corporate, Trust, NGO/NPO"),
    branch: Optional[str] = Query("all", description="all or Branch Name"),
    search: Optional[str] = Query(None, description="Search Customer ID, Branch or Name"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    sort_by: str = Query("priority_score", description="priority_score, churn_probability, silence_to_rhythm_ratio, days_since_last_tx, total_balance_usd, estimated_monthly_income_usd"),
    sort_dir: str = Query("desc", description="asc or desc")
):
    init_db_views()

    valid_sorts = {
        "priority_score": "priority_score",
        "risk": "churn_probability",
        "churn_probability": "churn_probability",
        "rhythm": "silence_to_rhythm_ratio",
        "silence_to_rhythm_ratio": "silence_to_rhythm_ratio",
        "silence": "days_since_last_tx",
        "days_since_last_tx": "days_since_last_tx",
        "income": "estimated_monthly_income_usd",
        "estimated_monthly_income_usd": "estimated_monthly_income_usd",
        "total_balance_usd": "total_balance_usd",
    }
    sort_col = valid_sorts.get(sort_by, "priority_score")
    sort_order = "ASC" if sort_dir.lower() == "asc" else "DESC"

    filters = []
    if gate and gate.lower() != "all":
        gl = gate.lower()
        if "heal" in gl or "gate 1" in gl:
            filters.append("active_gate LIKE 'Gate 1%'")
        elif "retain" in gl or "gate 2" in gl:
            filters.append("active_gate LIKE 'Gate 2%'")
        elif "expand" in gl or "gate 3" in gl:
            filters.append("active_gate LIKE 'Gate 3%'")

    if risk_tier and risk_tier.lower() != "all":
        filters.append(f"risk_tier = '{risk_tier}'")

    if segment and segment.lower() != "all":
        s_seg = segment.replace("'", "''")
        filters.append(f"customer_segment = '{s_seg}'")

    if branch and branch.lower() != "all":
        s_br = branch.replace("'", "''")
        filters.append(f"branch_name = '{s_br}'")

    if search and search.strip():
        s = search.strip().replace("'", "''")
        filters.append(f"(customer_id LIKE '%{s}%' OR branch_name ILIKE '%{s}%' OR masked_name ILIKE '%{s}%')")

    where_clause = " WHERE " + " AND ".join(filters) if filters else ""

    count_sql = f"SELECT COUNT(*) FROM v_customers {where_clause}"
    try:
        total_count = int(db.execute(count_sql).fetchone()[0])
    except Exception:
        total_count = 0

    query_sql = f"""
        SELECT
            customer_id,
            masked_name,
            customer_segment,
            customer_status,
            kyc_status,
            branch_name,
            primary_account_currency,
            total_balance_usd,
            estimated_monthly_income_usd,
            days_since_last_tx,
            COALESCE(mean_inter_tx_gap_days, 10.0) AS mean_inter_tx_gap_days,
            COALESCE(silence_to_rhythm_ratio, 1.0) AS silence_to_rhythm_ratio,
            COALESCE(churn_probability, 0.0) AS churn_probability,
            COALESCE(recency_rule_score, 0.0) AS recency_rule_score,
            COALESCE(priority_score, 0.0) AS priority_score,
            COALESCE(risk_tier, 'Low Risk') AS risk_tier,
            COALESCE(active_gate, 'Gate 3: Expand') AS active_gate,
            COALESCE(gate_badge, 'Gate 3: Expand') AS gate_badge,
            COALESCE(gate_status_color, 'success') AS gate_status_color,
            COALESCE(is_credit_allowed, true) AS is_credit_allowed,
            COALESCE(suppressed_offers, 'None') AS suppressed_offers,
            COALESCE(evidence_confidence, 'High') AS evidence_confidence,
            COALESCE(recommended_product, 'Core Checking') AS recommended_product,
            COALESCE(primary_action, 'Routine Engagement') AS primary_action,
            COALESCE(action_priority, 'Routine') AS action_priority,
            COALESCE(action_channel, 'Mobile App') AS action_channel,
            COALESCE(shap_driver_1, 'Standard Behavior') AS shap_driver_1,
            COALESCE(shap_val_1, 0.0) AS shap_val_1
        FROM v_customers
        {where_clause}
        ORDER BY {sort_col} {sort_order}
        LIMIT {limit} OFFSET {offset}
    """

    rows = db.execute(query_sql).df().to_dict(orient="records")
    return {
        "total_count": total_count,
        "returned_count": len(rows),
        "limit": limit,
        "offset": offset,
        "items": rows
    }


@app.get("/api/customer/{customer_id}")
def get_customer_detail(customer_id: str):
    init_db_views()
    clean_id = str(customer_id).strip().replace("'", "''")
    res = db.execute(f"SELECT * FROM v_customers WHERE customer_id = '{clean_id}'").df()
    if res.empty:
        raise HTTPException(status_code=404, detail=f"Customer ID {customer_id} not found in database.")
    profile = res.to_dict(orient="records")[0]
    profile["shap_waterfall"] = [
        {"label": profile.get("shap_driver_1", "Driver 1"), "shap_impact": float(profile.get("shap_val_1", 0.0))},
        {"label": profile.get("shap_driver_2", "Driver 2"), "shap_impact": float(profile.get("shap_val_2", 0.0))},
        {"label": profile.get("shap_driver_3", "Driver 3"), "shap_impact": float(profile.get("shap_val_3", 0.0))},
    ]
    return profile


class ActionLogRequest(BaseModel):
    customer_id: str
    masked_name: str
    segment: str = "SME"
    active_gate: str
    decision_type: str
    suppressed_offers: str = "None"
    staff_note: str = ""


@app.get("/api/action-log")
def get_action_log():
    ensure_default_action_log()
    with open(ACTION_LOG_JSON, "r") as f:
        entries = json.load(f)
    return {"count": len(entries), "entries": entries}


@app.post("/api/action-log")
@app.post("/api/log-action")
def post_action_log(req: ActionLogRequest):
    ensure_default_action_log()
    with open(ACTION_LOG_JSON, "r") as f:
        entries = json.load(f)
    new_entry = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "customer_id": req.customer_id,
        "masked_name": req.masked_name,
        "segment": req.segment,
        "active_gate": req.active_gate,
        "decision_type": req.decision_type,
        "suppressed_offers": req.suppressed_offers,
        "staff_note": req.staff_note or f"RM logged '{req.decision_type}' under {req.active_gate}."
    }
    entries.insert(0, new_entry)
    with open(ACTION_LOG_JSON, "w") as f:
        json.dump(entries[:50], f, indent=2)
    return {"status": "recorded", "entry": new_entry, "entries": entries[:20]}


@app.get("/api/audit-proofs")
def get_audit_proofs():
    dataset_audit = json.load(open(AUDIT_JSON)) if os.path.exists(AUDIT_JSON) else {}
    judge_proofs = json.load(open(JUDGE_PROOFS_JSON)) if os.path.exists(JUDGE_PROOFS_JSON) else []
    model_metrics = json.load(open(METRICS_JSON)) if os.path.exists(METRICS_JSON) else {}
    return {
        "dataset_audit": dataset_audit,
        "judge_proofs": judge_proofs,
        "model_metrics": model_metrics
    }


class RoiSimulationRequest(BaseModel):
    rm_daily_calls: int = 60
    retention_success_pct: float = 20.0
    fca_conversion_pct: float = 15.0
    annual_margin_per_retained_client_usd: float = 450.0
    fca_annual_fee_usd: float = 120.0
    program_cost_usd: float = 180000.0


@app.post("/api/simulate-roi")
def simulate_roi(req: RoiSimulationRequest):
    """
    Transparent Scenario Simulator separating dataset counts from user-controlled
    banking assumptions (never claiming synthetic ~$593.8k balances as real bank losses).
    """
    init_db_views()
    stats = db.execute("""
        SELECT
            COUNT(CASE WHEN active_gate LIKE 'Gate 2%' THEN 1 END) AS gate2_retain_pool,
            COUNT(CASE WHEN active_gate LIKE 'Gate 1%' THEN 1 END) AS gate1_heal_pool,
            COUNT(CASE WHEN active_gate LIKE 'Gate 3%' AND holds_fca = 0 THEN 1 END) AS gate3_fca_candidates
        FROM v_customers
    """).df().to_dict(orient="records")[0]

    annual_contacted_clients = min(int(stats["gate2_retain_pool"]), req.rm_daily_calls * 250)
    retained_clients = round(annual_contacted_clients * (req.retention_success_pct / 100.0))
    annual_retention_value = round(retained_clients * req.annual_margin_per_retained_client_usd)

    fca_contacted = int(stats["gate3_fca_candidates"])
    converted_fca_clients = round(fca_contacted * (req.fca_conversion_pct / 100.0))
    incremental_fca_income = round(converted_fca_clients * req.fca_annual_fee_usd)

    service_resolution_benefit = round(min(int(stats["gate1_heal_pool"]), req.rm_daily_calls * 250) * 18.0)

    total_annual_benefit = annual_retention_value + incremental_fca_income + service_resolution_benefit
    net_economic_value = round(total_annual_benefit - req.program_cost_usd)
    roi_pct = round((net_economic_value / max(req.program_cost_usd, 1.0)) * 100.0, 1)
    payback_months = round((req.program_cost_usd / max(total_annual_benefit, 1.0)) * 12.0, 1)

    return {
        "inputs": req.dict(),
        "dataset_counts": stats,
        "reachable_high_risk_clients": annual_contacted_clients,
        "retained_clients": retained_clients,
        "annual_retained_margin_usd": annual_retention_value,
        "new_fca_accounts": converted_fca_clients,
        "new_fca_annual_revenue_usd": incremental_fca_income,
        "service_resolution_benefit_usd": service_resolution_benefit,
        "total_gross_benefit_usd": total_annual_benefit,
        "net_benefit_usd": net_economic_value,
        "roi_pct": roi_pct,
        "payback_months": payback_months
    }


if os.path.exists(WEB_DIR):
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


@app.get("/")
def serve_index():
    index_path = os.path.join(WEB_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "eyeC Executive Dashboard API is running. Web UI not found."}
