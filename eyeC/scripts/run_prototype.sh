#!/usr/bin/env bash
# ==============================================================================
# eyeC Prototype Startup Script
# BancABC Universities Hackathon 2026 - Stage 2 Working Prototype
# Team eyeC (NUST Bulawayo)
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="$(dirname "$SCRIPT_DIR")"
VENV_PYTHON="$BASE_DIR/.venv/bin/python"
VENV_UVICORN="$BASE_DIR/.venv/bin/uvicorn"
DATA_DIR="$BASE_DIR/data"

echo "================================================================="
echo "   eyeC: BancABC Executive Customer Intelligence Platform"
echo "   NUST Bulawayo Team: Mphathisi Ndlovu, Siyabonga Khumalo, Vongai Mukwakwami"
echo "================================================================="

if [ ! -f "$VENV_PYTHON" ]; then
    echo "[!] Virtual environment not found at $VENV_PYTHON"
    echo "    Please create it using: python3 -m venv .venv && pip install -r requirements.txt"
    exit 1
fi

# Step 1: Check Customer 360 Feature Store
if [ ! -f "$DATA_DIR/customer_360.parquet" ]; then
    echo "[*] Step 1: Compiling Customer-360 Feature Store from BancABC_2026.csv..."
    "$VENV_PYTHON" "$BASE_DIR/src/pipeline.py"
else
    echo "[OK] Step 1: Customer-360 Feature Store exists ($DATA_DIR/customer_360.parquet)"
fi

# Step 2: Check ML Scoring & SHAP Explanations
if [ ! -f "$DATA_DIR/scored_customers.parquet" ]; then
    echo "[*] Step 2: Training LightGBM Model, computing SHAP & Policy Gates..."
    "$VENV_PYTHON" "$BASE_DIR/src/models.py"
else
    echo "[OK] Step 2: Scored Customer Database exists ($DATA_DIR/scored_customers.parquet)"
fi

echo ""
echo "================================================================="
echo "   Starting eyeC Executive Command Center on http://127.0.0.1:8000"
echo "================================================================="
echo "   - Executive Overview       : http://127.0.0.1:8000/#overview"
echo "   - Churn Radar & Watchlist  : http://127.0.0.1:8000/#radar"
echo "   - Customer 360 & TreeSHAP  : http://127.0.0.1:8000/#customer360"
echo "   - Strategic ROI Simulator  : http://127.0.0.1:8000/#roi"
echo "   - REST API Documentation   : http://127.0.0.1:8000/docs"
echo "================================================================="
echo "Press Ctrl+C to terminate the local server."
echo ""

cd "$BASE_DIR/src"
exec "$VENV_UVICORN" server:app --host 0.0.0.0 --port 8000 --log-level info

