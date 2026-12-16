import pandas as pd

df = pd.read_parquet("/home/mphatic/Desktop/gnresearch/eyeC/data/scored_customers.parquet")

print("--- TOP GATE 1: HEAL (FRICTION) ---")
g1 = df[df["active_gate"].str.contains("Gate 1")].sort_values("total_balance_usd", ascending=False).head(3)
for _, r in g1.iterrows():
    print(f"ID: {r.customer_id} | Name: {r.masked_name} | Bal: USD {r.total_balance_usd:,.2f} | Reason: {r.service_reasons}")

print("\n--- TOP GATE 2: RETAIN (PRE-CLIFF ACTIVE) ---")
g2 = df[(df["active_gate"].str.contains("Gate 2")) & (df["customer_status"] == "Active")].sort_values("total_balance_usd", ascending=False).head(3)
for _, r in g2.iterrows():
    print(f"ID: {r.customer_id} | Name: {r.masked_name} | Bal: USD {r.total_balance_usd:,.2f} | Inactive: {r.days_since_last_tx} days")

print("\n--- TOP GATE 3: EXPAND (ACTIVE WHITESPACE) ---")
g3 = df[(df["active_gate"].str.contains("Gate 3")) & (df["customer_status"] == "Active")].sort_values("total_balance_usd", ascending=False).head(3)
for _, r in g3.iterrows():
    print(f"ID: {r.customer_id} | Name: {r.masked_name} | Bal: USD {r.total_balance_usd:,.2f} | Product: {r.recommended_product}")

