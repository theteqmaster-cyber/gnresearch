"""
eyeC Data Pipeline, Point-in-Time Chronological Snapshots & Dataset Audit Engine
Normalizes BancABC_2026.csv (1,048,575 rows) across 3 hierarchical grains:
  Transaction (1,048,575) -> Account (98,475) -> Customer (50,000).
Enforces PII masking, numeric/branch sanitization, SERVICE FEE activity separation,
and constructs chronological point-in-time snapshots:
  - Train Snapshot T1 = 2026-05-03 -> Forward 90d window (2026-05-04 .. 2026-08-01)
  - Test Snapshot  T2 = 2026-08-02 -> Forward 90d window (2026-08-03 .. 2026-10-31)
"""

import os
import json
import time
import duckdb

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "BancABC_2026", "BancABC_2026.csv")
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_PARQUET = os.path.join(DATA_DIR, "customer_360.parquet")
TRAIN_SNAP_PARQUET = os.path.join(DATA_DIR, "chronological_train.parquet")
TEST_SNAP_PARQUET = os.path.join(DATA_DIR, "chronological_test.parquet")
AUDIT_JSON = os.path.join(DATA_DIR, "dataset_audit.json")


def mask_name(val):
    if not val:
        return "Anonymous"
    parts = str(val).strip().split()
    if len(parts) == 1:
        return parts[0][:2] + "***"
    return f"{parts[0]} {parts[-1][0]}***"


def mask_mobile(val):
    if not val:
        return ""
    s = str(val).strip()
    return s[:5] + "****" + s[-3:] if len(s) >= 8 else s


def mask_national_id(val):
    if not val:
        return ""
    s = str(val).strip()
    return s[:3] + "****" + s[-4:] if len(s) >= 7 else s


def mask_email(val):
    if not val or "@" not in str(val):
        return ""
    user, domain = str(val).split("@", 1)
    return user[:2] + "****@" + domain


def build_point_in_time_snapshot_sql(cutoff_str: str, end_str: str) -> str:
    """
    Constructs point-in-time behavioral features strictly from customer-initiated
    transactions at or before `cutoff_str` (excluding bank-generated SERVICE FEE rows
    from activity recency), paired with the forward 90-day inactivity outcome in
    (cutoff_str, end_str].
    Strictly excludes snapshot status fields (account_status, customer_status, kyc_status,
    account_current_balance, products_held) and excludes raw tx_cnt_pre from model features
    to quarantine the synthetic 20/21-row Excel truncation artefact.
    """
    return f"""
    WITH cust_tx AS (
        SELECT *
        FROM raw_transactions
        WHERE tx_date <= DATE '{cutoff_str}' AND tx_type != 'SERVICE FEE'
    ),
    fee_tx AS (
        SELECT
            customer_id,
            AVG(amount_usd) AS avg_fee_usd_pre,
            SUM(amount_usd) AS total_fee_usd_pre,
            COUNT(*) AS fee_cnt_pre
        FROM raw_transactions
        WHERE tx_date <= DATE '{cutoff_str}' AND tx_type = 'SERVICE FEE'
        GROUP BY customer_id
    ),
    pre AS (
        SELECT
            customer_id,
            COUNT(*) AS tx_cnt_pre,
            DATEDIFF('day', MAX(tx_date), DATE '{cutoff_str}') AS recency_days,
            GREATEST(
                DATEDIFF('day', MIN(tx_date), MAX(tx_date)) * 1.0 / GREATEST(COUNT(*) - 1, 1),
                1.0
            ) AS mean_gap_days,
            COALESCE(STDDEV_SAMP(amount_usd), 0.0) AS std_amt_usd,
            AVG(amount_usd) AS avg_amt_usd,
            SUM(CASE WHEN currency != account_currency THEN 1.0 ELSE 0.0 END) / COUNT(*) AS fx_mismatch_ratio,
            SUM(CASE WHEN dr_cr = 'DR' THEN 1.0 ELSE 0.0 END) / COUNT(*) AS debit_ratio_pre,
            COUNT(DISTINCT channel) AS unique_channels_pre,
            COUNT(DISTINCT merchant_id) AS unique_merchants_pre,
            FIRST(estimated_monthly_income_usd) AS income_usd,
            FIRST(customer_segment) AS customer_segment
        FROM cust_tx
        GROUP BY customer_id
        HAVING COUNT(*) >= 3 AND DATEDIFF('day', MAX(tx_date), DATE '{cutoff_str}') <= 365
    ),
    post AS (
        SELECT
            customer_id,
            COUNT(*) AS post_tx_cnt
        FROM raw_transactions
        WHERE tx_date > DATE '{cutoff_str}'
          AND tx_date <= DATE '{end_str}'
          AND tx_type != 'SERVICE FEE'
        GROUP BY customer_id
    )
    SELECT
        pre.customer_id,
        '{cutoff_str}' AS snapshot_cutoff_date,
        '{end_str}' AS outcome_end_date,
        pre.customer_segment,
        pre.tx_cnt_pre,
        pre.recency_days,
        ROUND(pre.mean_gap_days, 3) AS mean_gap_days,
        ROUND(pre.recency_days / GREATEST(pre.mean_gap_days, 1.0), 4) AS silence_to_rhythm_ratio,
        ROUND(pre.avg_amt_usd, 2) AS avg_amt_usd,
        ROUND(pre.std_amt_usd, 2) AS std_amt_usd,
        ROUND(pre.fx_mismatch_ratio, 4) AS fx_mismatch_ratio,
        ROUND(pre.debit_ratio_pre, 4) AS debit_ratio_pre,
        ROUND(COALESCE(f.avg_fee_usd_pre, 0.0) / GREATEST(pre.income_usd, 1.0), 4) AS fee_to_income_rate_pre,
        pre.unique_channels_pre,
        pre.unique_merchants_pre,
        ROUND(pre.income_usd, 2) AS income_usd,
        COALESCE(post.post_tx_cnt, 0) AS forward_90d_tx_count,
        CASE WHEN COALESCE(post.post_tx_cnt, 0) = 0 THEN 1 ELSE 0 END AS target_inactive_90d
    FROM pre
    LEFT JOIN fee_tx f USING (customer_id)
    LEFT JOIN post USING (customer_id)
    """


def run_pipeline():
    start_time = time.time()
    os.makedirs(DATA_DIR, exist_ok=True)

    print("=" * 68)
    print("   eyeC Customer-360 ETL, Deduplication & Chronological Audit")
    print("=" * 68)
    print(f"Source CSV:     {CSV_PATH}")
    print(f"Target Parquet: {OUTPUT_PARQUET}")

    con = duckdb.connect(database=":memory:")
    con.execute("PRAGMA threads=4;")

    con.create_function("py_mask_name", mask_name, ["VARCHAR"], "VARCHAR")
    con.create_function("py_mask_mobile", mask_mobile, ["VARCHAR"], "VARCHAR")
    con.create_function("py_mask_national_id", mask_national_id, ["VARCHAR"], "VARCHAR")
    con.create_function("py_mask_email", mask_email, ["VARCHAR"], "VARCHAR")

    print("\n[1/5] Ingesting CSV and auditing raw transaction grain...")
    con.execute(f"""
        CREATE OR REPLACE VIEW raw_transactions AS
        SELECT
            "Date"::VARCHAR AS tx_date_str,
            "Date"::DATE AS tx_date,
            "Account ID"::VARCHAR AS account_id,
            "Customer ID"::VARCHAR AS customer_id,
            "Transaction ID"::VARCHAR AS transaction_id,
            "Branch ID"::VARCHAR AS branch_id,
            "Email"::VARCHAR AS email,
            "Type"::VARCHAR AS tx_type,
            "Amount (USD)"::DOUBLE AS amount_usd,
            "Status"::VARCHAR AS tx_status,
            "dr_cr_indicator"::VARCHAR AS dr_cr,
            "currency"::VARCHAR AS currency,
            "amount"::DOUBLE AS amount_orig,
            "exchange_rate_per_usd"::DOUBLE AS fx_rate,
            "channel"::VARCHAR AS channel,
            "merchant_id"::VARCHAR AS merchant_id,
            "balance_after"::DOUBLE AS balance_after,
            "legal_name"::VARCHAR AS legal_name,
            "customer_segment"::VARCHAR AS customer_segment,
            "gender"::VARCHAR AS gender,
            "city"::VARCHAR AS city,
            "province"::VARCHAR AS province,
            "mobile_number"::VARCHAR AS mobile_number,
            "national_id_or_registration"::VARCHAR AS national_id,
            "onboarding_date"::VARCHAR AS onboarding_date_str,
            "risk_rating"::VARCHAR AS risk_rating,
            "kyc_status"::VARCHAR AS kyc_status,
            "estimated_monthly_income_usd"::DOUBLE AS estimated_monthly_income_usd,
            "customer_status"::VARCHAR AS customer_status,
            "account_type"::VARCHAR AS account_type,
            "account_currency"::VARCHAR AS account_currency,
            "account_status"::VARCHAR AS account_status,
            TRY_CAST(REPLACE(REPLACE("account_current_balance", ',', ''), '"', '') AS DOUBLE) AS account_balance_clean,
            "account_interest_rate_pct"::DOUBLE AS account_interest_rate_pct,
            "account_digital_enabled_flag"::VARCHAR AS digital_enabled_flag,
            "branch_name"::VARCHAR AS branch_name,
            "branch_city"::VARCHAR AS branch_city,
            "branch_province"::VARCHAR AS branch_province,
            "merchant_name"::VARCHAR AS merchant_name,
            "merchant_category"::VARCHAR AS merchant_category,
            "service_reasons"::VARCHAR AS service_reasons,
            "last_service_interaction"::VARCHAR AS last_service_str,
            "products_held"::VARCHAR AS products_held,
            "loan_types"::VARCHAR AS loan_types,
            "card_types"::VARCHAR AS card_types,
            "last_digital_session"::VARCHAR AS last_digital_str,
            "digital_channels_used"::VARCHAR AS digital_channels_used,
            "customer_currencies"::VARCHAR AS customer_currencies,
            "customer_last_transaction"::VARCHAR AS customer_last_tx_str
        FROM read_csv_auto('{CSV_PATH}', header=True)
    """)

    raw_stats = con.execute("""
        SELECT
            COUNT(*) AS raw_tx_rows,
            COUNT(DISTINCT account_id) AS unique_accounts,
            COUNT(DISTINCT customer_id) AS unique_customers,
            ROUND(SUM(account_balance_clean), 2) AS naive_raw_row_balance_sum_usd,
            SUM(CASE WHEN tx_type = 'SERVICE FEE' THEN 1 ELSE 0 END) AS service_fee_tx_rows,
            SUM(CASE WHEN tx_type != 'SERVICE FEE' THEN 1 ELSE 0 END) AS customer_initiated_tx_rows,
            MIN(tx_date)::VARCHAR AS min_tx_date,
            MAX(tx_date)::VARCHAR AS max_tx_date
        FROM raw_transactions
    """).df().to_dict(orient="records")[0]
    print(f"    Raw transactions loaded: {raw_stats['raw_tx_rows']:,}")
    print(f"    Customer-initiated tx:   {raw_stats['customer_initiated_tx_rows']:,} | Bank SERVICE FEE tx: {raw_stats['service_fee_tx_rows']:,}")

    print("\n[2/5] Deduplicating Accounts (98,475) -> Customers (50,000)...")
    con.execute("""
        CREATE OR REPLACE VIEW deduplicated_accounts AS
        SELECT
            customer_id,
            account_id,
            FIRST(account_type) AS account_type,
            FIRST(account_currency) AS account_currency,
            FIRST(account_status) AS account_status,
            FIRST(account_balance_clean) AS account_balance,
            FIRST(account_interest_rate_pct) AS interest_rate
        FROM raw_transactions
        GROUP BY customer_id, account_id
    """)

    print("\n[3/5] Engineering Customer-360 decision profile and point-in-time rhythm features...")
    con.execute("""
        CREATE OR REPLACE TABLE customer_360 AS
        WITH cust_accts AS (
            SELECT
                customer_id,
                COUNT(account_id) AS num_accounts,
                SUM(account_balance) AS total_balance_usd,
                AVG(interest_rate) AS avg_interest_rate
            FROM deduplicated_accounts
            GROUP BY customer_id
        ),
        cust_tx_agg AS (
            SELECT
                customer_id,
                COUNT(*) AS tx_count,
                SUM(CASE WHEN tx_type != 'SERVICE FEE' THEN 1 ELSE 0 END) AS non_fee_tx_count,
                SUM(amount_usd) AS total_tx_volume_usd,
                AVG(CASE WHEN tx_type != 'SERVICE FEE' THEN amount_usd ELSE NULL END) AS avg_tx_amount_usd,
                COALESCE(STDDEV_SAMP(CASE WHEN tx_type != 'SERVICE FEE' THEN amount_usd ELSE NULL END), 0.0) AS std_tx_amount_usd,
                SUM(CASE WHEN tx_type = 'SERVICE FEE' THEN amount_usd ELSE 0 END) AS total_service_fee_usd,
                AVG(CASE WHEN tx_type = 'SERVICE FEE' THEN amount_usd ELSE NULL END) AS avg_service_fee_usd,
                SUM(CASE WHEN tx_type != 'SERVICE FEE' AND currency != account_currency THEN 1 ELSE 0 END) AS cross_currency_tx_count,
                SUM(CASE WHEN tx_type != 'SERVICE FEE' AND currency != account_currency THEN amount_usd * 0.012 ELSE 0 END) AS est_fx_spread_paid_usd,
                SUM(CASE WHEN dr_cr = 'CR' THEN amount_usd ELSE 0 END) AS total_credits_usd,
                SUM(CASE WHEN dr_cr = 'DR' THEN amount_usd ELSE 0 END) AS total_debits_usd,
                SUM(CASE WHEN tx_type != 'SERVICE FEE' AND dr_cr = 'DR' THEN 1.0 ELSE 0.0 END)
                    / GREATEST(SUM(CASE WHEN tx_type != 'SERVICE FEE' THEN 1 ELSE 0 END), 1) AS debit_ratio_pre,
                COUNT(DISTINCT CASE WHEN tx_type != 'SERVICE FEE' THEN channel ELSE NULL END) AS unique_channels_used,
                COUNT(DISTINCT CASE WHEN tx_type != 'SERVICE FEE' THEN merchant_id ELSE NULL END) AS unique_merchants_used,
                MIN(CASE WHEN tx_type != 'SERVICE FEE' THEN tx_date ELSE NULL END) AS first_non_fee_tx_date,
                MAX(CASE WHEN tx_type != 'SERVICE FEE' THEN tx_date ELSE NULL END) AS last_non_fee_tx_date,
                MIN(tx_date) AS first_tx_date,
                MAX(tx_date) AS last_tx_date
            FROM raw_transactions
            GROUP BY customer_id
        ),
        cust_profile AS (
            SELECT
                customer_id,
                FIRST(py_mask_name(legal_name)) AS masked_name,
                FIRST(py_mask_email(email)) AS masked_email,
                FIRST(py_mask_mobile(mobile_number)) AS masked_mobile,
                FIRST(py_mask_national_id(national_id)) AS masked_national_id,
                FIRST(customer_segment) AS customer_segment,
                FIRST(gender) AS gender,
                FIRST(city) AS city,
                FIRST(province) AS province,
                FIRST(branch_id) AS home_branch_id,
                FIRST(branch_name) AS branch_name,
                FIRST(branch_city) AS branch_city,
                FIRST(risk_rating) AS risk_rating,
                FIRST(kyc_status) AS kyc_status,
                FIRST(estimated_monthly_income_usd) AS estimated_monthly_income_usd,
                FIRST(customer_status) AS customer_status,
                FIRST(account_status) AS account_status,
                FIRST(account_type) AS primary_account_type,
                FIRST(account_currency) AS primary_account_currency,
                FIRST(digital_enabled_flag) AS digital_enabled_flag,
                FIRST(digital_channels_used) AS digital_channels_used,
                FIRST(service_reasons) AS service_reasons,
                FIRST(products_held) AS products_held,
                FIRST(loan_types) AS loan_types,
                FIRST(card_types) AS card_types,
                FIRST(customer_currencies) AS customer_currencies,
                FIRST(onboarding_date_str) AS onboarding_date_str,
                FIRST(customer_last_tx_str) AS customer_last_tx_str,
                FIRST(last_service_str) AS last_service_str,
                FIRST(last_digital_str) AS last_digital_str,
                TRY_STRPTIME(FIRST(customer_last_tx_str), '%-d/%-m/%Y %H:%M') AS last_tx_timestamp,
                TRY_STRPTIME(FIRST(last_service_str), '%-d/%-m/%Y %H:%M') AS last_service_timestamp,
                TRY_STRPTIME(FIRST(last_digital_str), '%-d/%-m/%Y %H:%M') AS last_digital_timestamp
            FROM raw_transactions
            GROUP BY customer_id
        )
        SELECT
            p.customer_id,
            p.masked_name,
            p.masked_email,
            p.masked_mobile,
            p.masked_national_id,
            p.customer_segment,
            p.gender,
            p.city,
            p.province,
            p.home_branch_id,
            p.branch_name,
            p.branch_city,
            p.risk_rating,
            p.kyc_status,
            p.estimated_monthly_income_usd,
            p.customer_status,
            p.account_status,
            p.primary_account_type,
            p.primary_account_currency,
            p.digital_enabled_flag,
            p.digital_channels_used,
            p.service_reasons,
            p.products_held,
            p.loan_types,
            p.card_types,
            p.customer_currencies,
            p.onboarding_date_str,
            p.customer_last_tx_str,
            p.last_service_str,
            p.last_digital_str,

            -- Account Aggregates (Deduplicated)
            a.num_accounts,
            ROUND(a.total_balance_usd, 2) AS total_balance_usd,
            ROUND(a.avg_interest_rate, 2) AS avg_interest_rate,

            -- Transaction & Non-Fee Behavioral Features
            t.tx_count,
            t.non_fee_tx_count,
            ROUND(t.total_tx_volume_usd, 2) AS total_tx_volume_usd,
            ROUND(COALESCE(t.avg_tx_amount_usd, 0.0), 2) AS avg_tx_amount_usd,
            ROUND(COALESCE(t.std_tx_amount_usd, 0.0), 2) AS std_tx_amount_usd,
            ROUND(t.total_service_fee_usd, 2) AS total_service_fee_usd,
            t.cross_currency_tx_count,
            ROUND(t.cross_currency_tx_count * 1.0 / GREATEST(t.non_fee_tx_count, 1), 4) AS fx_mismatch_ratio,
            ROUND(t.est_fx_spread_paid_usd, 2) AS est_fx_spread_paid_usd,
            ROUND(t.total_credits_usd, 2) AS total_credits_usd,
            ROUND(t.total_debits_usd, 2) AS total_debits_usd,
            ROUND(t.total_credits_usd - t.total_debits_usd, 2) AS net_cash_flow_usd,
            ROUND(t.debit_ratio_pre, 4) AS debit_ratio_pre,
            t.unique_channels_used,
            t.unique_merchants_used,

            -- Fee Burden Ratios
            ROUND(t.total_service_fee_usd / GREATEST(p.estimated_monthly_income_usd, 1.0), 4) AS fee_to_income_ratio,
            ROUND(COALESCE(t.avg_service_fee_usd, 0.0) / GREATEST(p.estimated_monthly_income_usd, 1.0), 4) AS fee_to_income_rate_pre,
            CASE WHEN (t.total_service_fee_usd / GREATEST(p.estimated_monthly_income_usd, 1.0)) >= 3.0 THEN 1 ELSE 0 END AS is_fee_shocked,

            -- Customer-Initiated Recency & Personal Rhythm Ratio (relative to 2026-10-31)
            DATEDIFF('day', COALESCE(t.last_non_fee_tx_date, t.last_tx_date), DATE '2026-10-31') AS days_since_last_tx,
            DATEDIFF('day', p.last_service_timestamp, DATE '2026-10-31') AS days_since_last_service,
            CASE
                WHEN p.last_digital_timestamp IS NOT NULL THEN DATEDIFF('day', p.last_digital_timestamp, DATE '2026-10-31')
                ELSE NULL
            END AS days_since_last_digital,
            ROUND(
                GREATEST(
                    DATEDIFF('day', t.first_non_fee_tx_date, t.last_non_fee_tx_date) * 1.0 / GREATEST(t.non_fee_tx_count - 1, 1),
                    1.0
                ),
                2
            ) AS mean_inter_tx_gap_days,
            ROUND(
                DATEDIFF('day', COALESCE(t.last_non_fee_tx_date, t.last_tx_date), DATE '2026-10-31') * 1.0
                / GREATEST(
                    DATEDIFF('day', t.first_non_fee_tx_date, t.last_non_fee_tx_date) * 1.0 / GREATEST(t.non_fee_tx_count - 1, 1),
                    1.0
                ),
                4
            ) AS silence_to_rhythm_ratio,

            -- Product Whitespace Flags (Snapshot — used ONLY for Gate 3 cross-sell eligibility, NEVER historical training)
            CASE WHEN p.products_held LIKE '%Foreign Currency Account%' THEN 1 ELSE 0 END AS holds_fca,
            CASE WHEN p.products_held LIKE '%Credit Card%' THEN 1 ELSE 0 END AS holds_credit_card,
            CASE WHEN p.products_held LIKE '%Digital Banking%' THEN 1 ELSE 0 END AS holds_digital_banking,
            CASE WHEN p.loan_types IS NOT NULL AND p.loan_types != '' THEN 1 ELSE 0 END AS holds_loan,
            CASE WHEN p.products_held LIKE '%Fixed Deposit%' THEN 1 ELSE 0 END AS holds_fixed_deposit,
            (LENGTH(p.products_held) - LENGTH(REPLACE(p.products_held, '|', '')) + 1) AS product_count,

            -- Operational Decision Flags (Used at Decision Time Policy Gate, NEVER as historical training targets)
            CASE
                WHEN p.customer_status = 'Active'
                     AND DATEDIFF('day', COALESCE(t.last_non_fee_tx_date, t.last_tx_date), DATE '2026-10-31') >= 270 THEN 1
                ELSE 0
            END AS is_late_cycle_watchlist,

            CASE
                WHEN p.customer_status = 'Restricted'
                     OR p.account_status = 'Restricted'
                     OR p.service_reasons IN (
                        'Account closure request',
                        'Fee complaint',
                        'Payment reversal request',
                        'Card transaction dispute',
                        'Card activation assistance',
                        'Loan application enquiry'
                     ) THEN 1
                ELSE 0
            END AS is_friction_risk
        FROM cust_profile p
        JOIN cust_accts a ON p.customer_id = a.customer_id
        JOIN cust_tx_agg t ON p.customer_id = t.customer_id
    """)

    con.execute(f"COPY customer_360 TO '{OUTPUT_PARQUET}' (FORMAT 'PARQUET', COMPRESSION 'ZSTD');")

    print("\n[4/5] Building Chronological Point-in-Time Train (T1=2026-05-03) & Test (T2=2026-08-02) Snapshots...")
    train_sql = build_point_in_time_snapshot_sql("2026-05-03", "2026-08-01")
    test_sql = build_point_in_time_snapshot_sql("2026-08-02", "2026-10-31")
    con.execute(f"CREATE OR REPLACE TABLE snap_train AS {train_sql}")
    con.execute(f"CREATE OR REPLACE TABLE snap_test AS {test_sql}")
    con.execute(f"COPY snap_train TO '{TRAIN_SNAP_PARQUET}' (FORMAT 'PARQUET', COMPRESSION 'ZSTD');")
    con.execute(f"COPY snap_test TO '{TEST_SNAP_PARQUET}' (FORMAT 'PARQUET', COMPRESSION 'ZSTD');")

    n_train = con.execute("SELECT COUNT(*) FROM snap_train").fetchone()[0]
    n_test = con.execute("SELECT COUNT(*) FROM snap_test").fetchone()[0]
    print(f"    Saved Train Snapshot T1 (2026-05-03 -> 2026-08-01): {n_train:,} eligible active customers")
    print(f"    Saved Test  Snapshot T2 (2026-08-02 -> 2026-10-31): {n_test:,} eligible active customers")

    print("\n[5/5] Compiling Reproducible Dataset Audit & Deduplication Report...")
    dedup_stats = con.execute("""
        SELECT
            COUNT(*) AS total_customers,
            ROUND(SUM(total_balance_usd), 2) AS dedup_customer_balance_sum_usd,
            ROUND(AVG(total_balance_usd), 2) AS avg_customer_balance_usd,
            COUNT(CASE WHEN customer_status = 'Active' THEN 1 END) AS active_customers,
            COUNT(CASE WHEN customer_status = 'Dormant' THEN 1 END) AS dormant_customers,
            COUNT(CASE WHEN customer_status = 'Restricted' THEN 1 END) AS restricted_customers,
            COUNT(CASE WHEN kyc_status != 'Verified' THEN 1 END) AS pending_or_unverified_kyc_customers,
            COUNT(CASE WHEN is_late_cycle_watchlist = 1 THEN 1 END) AS late_cycle_active_watchlist,
            COUNT(CASE WHEN is_fee_shocked = 1 THEN 1 END) AS fee_shocked_customers,
            ROUND(MAX(fee_to_income_ratio), 2) AS max_fee_to_income_ratio,
            COUNT(CASE WHEN tx_count = 21 THEN 1 END) AS customers_with_21_rows,
            COUNT(CASE WHEN tx_count = 20 THEN 1 END) AS customers_with_20_rows
        FROM customer_360
    """).df().to_dict(orient="records")[0]

    branch_anomalies = con.execute("""
        SELECT branch_id, branch_name, branch_city, branch_province, COUNT(DISTINCT customer_id) AS customers
        FROM raw_transactions
        WHERE (branch_name ILIKE '%Borrowdale%' AND branch_city != 'Harare')
           OR (branch_name ILIKE '%Harare%' AND branch_city != 'Harare')
           OR (branch_name ILIKE '%Bulawayo%' AND branch_city != 'Bulawayo')
           OR branch_id IN ('511', '517')
        GROUP BY 1, 2, 3, 4
        ORDER BY branch_id
    """).df().to_dict(orient="records")

    inflation_ratio = round(
        raw_stats["naive_raw_row_balance_sum_usd"] / dedup_stats["dedup_customer_balance_sum_usd"], 2
    )

    audit_payload = {
        "grain_hierarchy": {
            "level_1_raw_transaction_rows": int(raw_stats["raw_tx_rows"]),
            "level_2_unique_accounts": int(raw_stats["unique_accounts"]),
            "level_3_unique_customers": int(raw_stats["unique_customers"]),
            "customer_initiated_tx_rows": int(raw_stats["customer_initiated_tx_rows"]),
            "bank_service_fee_tx_rows": int(raw_stats["service_fee_tx_rows"]),
            "date_span": f"{raw_stats['min_tx_date']} to {raw_stats['max_tx_date']}"
        },
        "balance_deduplication_proof": {
            "naive_raw_row_balance_sum_usd": float(raw_stats["naive_raw_row_balance_sum_usd"]),
            "naive_raw_row_balance_sum_billions": round(float(raw_stats["naive_raw_row_balance_sum_usd"]) / 1e9, 2),
            "deduplicated_customer_balance_sum_usd": float(dedup_stats["dedup_customer_balance_sum_usd"]),
            "deduplicated_customer_balance_sum_billions": round(float(dedup_stats["dedup_customer_balance_sum_usd"]) / 1e9, 2),
            "inflation_factor_removed": f"{inflation_ratio}x",
            "avg_customer_balance_usd": float(dedup_stats["avg_customer_balance_usd"]),
            "synthetic_scale_caveat": "Average ~$593.8k customer balances (~$29.69B portfolio sum) reflect uniform synthetic dataset generation, NOT actual commercial bank capital at risk."
        },
        "synthetic_artefacts_detected": {
            "excel_row_cap_truncation": {
                "customers_with_21_tx": int(dedup_stats["customers_with_21_rows"]),
                "customers_with_20_tx": int(dedup_stats["customers_with_20_rows"]),
                "explanation": "48,575 * 21 + 1,425 * 20 = 1,048,575 rows (exact Microsoft Excel 1,048,576 row limit minus 1 header row). Raw transaction count must be excluded from historical ML features to prevent row-cap leakage."
            },
            "fee_to_income_shock": {
                "customers_gte_3x_monthly_income": int(dedup_stats["fee_shocked_customers"]),
                "max_fee_to_income_multiple": float(dedup_stats["max_fee_to_income_ratio"]),
                "explanation": "Fixed synthetic SERVICE FEE sizes decoupled from estimated_monthly_income_usd ($350-$9,999)."
            },
            "branch_city_mapping_anomalies": branch_anomalies
        },
        "cohort_summary": {
            "active_customers": int(dedup_stats["active_customers"]),
            "dormant_customers": int(dedup_stats["dormant_customers"]),
            "restricted_customers_friction_not_churn": int(dedup_stats["restricted_customers"]),
            "late_cycle_active_watchlist_270_364d": int(dedup_stats["late_cycle_active_watchlist"]),
            "pending_or_unverified_kyc_customers": int(dedup_stats["pending_or_unverified_kyc_customers"])
        }
    }

    with open(AUDIT_JSON, "w") as f:
        json.dump(audit_payload, f, indent=2)
    print(f"    Saved Dataset Audit JSON: {AUDIT_JSON}")

    elapsed = time.time() - start_time
    print(f"\n[OK] Pipeline & Point-in-Time Snapshots completed in {elapsed:.2f}s!")
    print("=" * 68)


if __name__ == "__main__":
    run_pipeline()
