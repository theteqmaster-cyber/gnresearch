"""
eyeC Banking Decision & Policy Engine
Implements the "Heal -> Retain -> Expand" decision policy firewall.
Separates today's operational/compliance policy gating from historical inactivity modeling:
  - Gate 1 (Heal): Suppresses loan/credit/card cross-sells when account_status='Restricted',
    kyc_status!='Verified', or an unresolved high-friction ticket exists.
  - Gate 2 (Retain): Routes active/cooling clients with elevated forward 90-day inactivity
    risk or late-cycle silence (270-364d) to targeted retention/digital onboarding.
  - Gate 3 (Expand): Matches healthy, KYC-verified active clients to suitable product gaps
    (FCA, Visa Credit Card, SME Working Capital, Fixed Deposit) using latest holdings snapshot.
"""


def compute_would_be_cross_sells(row):
    """
    Identifies which commercial/credit products a client's income, balance, and FX behavior
    would otherwise trigger if Policy Gate 1 did not suppress cross-selling.
    """
    income = float(row.get("estimated_monthly_income_usd", 0) or 0)
    balance = float(row.get("total_balance_usd", 0) or 0)
    holds_fca = int(row.get("holds_fca", 0))
    holds_card = int(row.get("holds_credit_card", 0))
    holds_loan = int(row.get("holds_loan", 0))
    cross_currency_txs = int(row.get("cross_currency_tx_count", 0) or 0)
    segment = str(row.get("customer_segment", "Retail")).strip()

    offers = []
    if holds_loan == 0 and segment in ["SME", "Corporate"] and balance >= 150000:
        offers.append("SME Working Capital Facility (Credit Line)")
    elif holds_loan == 0 and income >= 1200:
        offers.append("BancABC Personal Asset Loan")
    if holds_card == 0 and income >= 1800:
        offers.append("BancABC Visa International Credit Card")
    if holds_fca == 0 and cross_currency_txs >= 6:
        offers.append("Foreign Currency Account (FCA)")
    if not offers:
        offers.append("Pre-Approved Overdraft / Credit Card Facility")
    return offers


def evaluate_customer_policy(row):
    """
    Evaluates policy gates at decision time (today's snapshot) and prescribes the
    auditable next-best-action, explicit suppressed offers, and evidence confidence.
    """
    status = str(row.get("customer_status", "Active")).strip()
    acct_status = str(row.get("account_status", status)).strip()
    kyc = str(row.get("kyc_status", "Verified")).strip()
    service_reason = str(row.get("service_reasons", "")).strip()
    is_friction = int(row.get("is_friction_risk", 0))
    is_late_cycle = int(row.get("is_late_cycle_watchlist", 0))
    digital_enabled = str(row.get("digital_enabled_flag", "Y")).strip()
    days_inactive = int(row.get("days_since_last_tx", 0) or 0)
    non_fee_tx = int(row.get("non_fee_tx_count", row.get("tx_count", 15)) or 15)
    rhythm_ratio = float(row.get("silence_to_rhythm_ratio", 1.0) or 1.0)
    churn_prob = float(row.get("churn_probability", 0.0) or 0.0)
    income = float(row.get("estimated_monthly_income_usd", 0) or 0)
    balance = float(row.get("total_balance_usd", 0) or 0)
    holds_fca = int(row.get("holds_fca", 0))
    holds_card = int(row.get("holds_credit_card", 0))
    holds_loan = int(row.get("holds_loan", 0))
    cross_currency_txs = int(row.get("cross_currency_tx_count", 0) or 0)
    fee_ratio = float(row.get("fee_to_income_ratio", 0) or 0)
    name = row.get("masked_name", "Valued Client")
    segment = row.get("customer_segment", "Retail")
    branch = row.get("branch_name", "BancABC Main")

    if non_fee_tx >= 15:
        evidence_confidence = f"High ({non_fee_tx} customer-initiated tx)"
    elif non_fee_tx >= 6:
        evidence_confidence = f"Moderate ({non_fee_tx} customer-initiated tx)"
    else:
        evidence_confidence = f"Low / Abstain ({non_fee_tx} customer-initiated tx)"

    potential_offers = compute_would_be_cross_sells(row)

    # =========================================================================
    # GATE 1: HEAL (Operational Restriction, Pending KYC & Service Friction)
    # Note: 'Restricted' is an operational/compliance state, NOT churn.
    # Credit/Loan/Card cross-selling is strictly SUPPRESSED until resolved.
    # =========================================================================
    if status == "Restricted" or acct_status == "Restricted" or is_friction == 1 or kyc != "Verified":
        block_reasons = []
        if status == "Restricted" or acct_status == "Restricted":
            block_reasons.append(f"Account Status = Restricted")
        if kyc != "Verified":
            block_reasons.append(f"KYC Status = {kyc}")
        if service_reason in [
            "Account closure request",
            "Fee complaint",
            "Payment reversal request",
            "Card transaction dispute",
            "Card activation assistance",
            "Loan application enquiry"
        ]:
            block_reasons.append(f"Open Friction Ticket = {service_reason}")

        suppression_reason = " | ".join(block_reasons) if block_reasons else "Service/Compliance Friction Gate"
        suppressed_offers_str = "; ".join(potential_offers)

        if "Fee complaint" in service_reason or fee_ratio >= 3.0:
            action = "Fee Structure Review & Targeted Fee Tier Adjustment"
            rationale = (
                f"Operational Friction (Not Historical Churn): {suppression_reason}. "
                f"Cumulative service fees = {fee_ratio:.1f}x monthly income. "
                f"Suppressed offers: [{suppressed_offers_str}]."
            )
            channel = "Relationship Manager Phone Call"
            priority = "Critical"
            script = (
                f"Dear {name}, your BancABC relationship team at {branch} has initiated a priority "
                f"review of your account fee tier and open ticket ({service_reason}). All commercial "
                f"sales prompts are paused while we resolve your service request."
            )
        elif "Account closure" in service_reason:
            action = "Urgent Retention Escalation & Service Recovery"
            rationale = (
                f"Operational Friction: Client logged an Account Closure Request ({suppression_reason}). "
                f"Suppressed offers: [{suppressed_offers_str}]."
            )
            channel = "Senior Branch Manager Call"
            priority = "Critical"
            script = (
                f"Good day {name}, our Senior Branch Manager at {branch} has reviewed your recent "
                f"account inquiry and would like to resolve your concern directly before any account closure."
            )
        elif kyc != "Verified":
            action = f"KYC Compliance Remediation ({kyc}) & Account Unblock"
            rationale = (
                f"Compliance Gate Triggered ({suppression_reason}). Lending and credit cross-sell offers "
                f"[{suppressed_offers_str}] are strictly blocked until KYC verification is completed."
            )
            channel = "Branch Compliance Desk & Secure App Upload"
            priority = "High"
            script = (
                f"Dear {name}, to restore full banking functionality and resolve your {service_reason or 'account'} "
                f"status at {branch}, please complete your KYC document verification via the BancABC App or branch desk."
            )
        else:
            action = f"Fast-Track Service Resolution: {service_reason}"
            rationale = (
                f"Service Friction Gate Triggered ({suppression_reason}). "
                f"Commercial credit offers [{suppressed_offers_str}] suppressed until ticket resolution."
            )
            channel = "Priority Operations & RM Queue"
            priority = "High"
            script = (
                f"Dear {name}, our operations team at {branch} has prioritized your ticket ({service_reason}) "
                f"for immediate resolution today."
            )

        return {
            "active_gate": "Gate 1: Heal (Friction Quarantine)",
            "gate_badge": "Gate 1: Heal",
            "gate_status_color": "danger",
            "is_credit_allowed": False,
            "suppressed_offers": suppressed_offers_str,
            "policy_block_reason": suppression_reason,
            "evidence_confidence": evidence_confidence,
            "recommended_product": "OFFER SUPPRESSED — Resolve Service/KYC First",
            "primary_action": action,
            "action_priority": priority,
            "action_channel": channel,
            "rationale": rationale,
            "outreach_script": script
        }

    # =========================================================================
    # GATE 2: RETAIN (Forward 90d Inactivity Risk & Personal Rhythm Silence)
    # Client is KYC-verified and unrestricted, but exhibits anomalous silence
    # relative to their personal transaction rhythm or approaches 365d dormancy.
    # =========================================================================
    if status == "Dormant" or is_late_cycle == 1 or days_inactive >= 270 or churn_prob >= 0.75:
        if digital_enabled == "N":
            action = "Digital Channel Onboarding (USSD *242# & Mobile App)"
            rationale = (
                f"Forward Inactivity Risk = {churn_prob*100:.1f}% ({days_inactive}d silent; {rhythm_ratio:.1f}x normal gap). "
                f"Client lacks digital channels; USSD/App activation reduces branch drop-off."
            )
            channel = "USSD Push & RM Follow-up Call"
            priority = "High"
            script = (
                f"BancABC Notice for {name}: Access your account anytime via *242# or the BancABC Mobile App "
                f"with zero monthly digital maintenance charges for 60 days."
            )
        else:
            action = "Proactive Rhythm-Triggered Relationship Check-in"
            rationale = (
                f"Anomalous Inactivity Gap: {days_inactive} days since last customer-initiated transaction "
                f"({rhythm_ratio:.1f}x personal rhythm; 90d inactivity probability = {churn_prob*100:.1f}%)."
            )
            channel = "Relationship Manager Check-in"
            priority = "High"
            script = (
                f"Dear {name}, we noticed lower recent activity on your BancABC {branch} account. "
                f"Your Relationship Manager is available to review your transaction package and currency needs."
            )

        return {
            "active_gate": "Gate 2: Retain (Inactivity Defense)",
            "gate_badge": "Gate 2: Retain",
            "gate_status_color": "warning",
            "is_credit_allowed": True,
            "suppressed_offers": "Commercial Cross-Sell Deferred Until Re-Engaged",
            "policy_block_reason": "Clear (KYC Verified & Unrestricted — Retention Priority)",
            "evidence_confidence": evidence_confidence,
            "recommended_product": "Digital Activation / Retention Package",
            "primary_action": action,
            "action_priority": priority,
            "action_channel": channel,
            "rationale": rationale,
            "outreach_script": script
        }

    # =========================================================================
    # GATE 3: EXPAND (Eligible Product-Gap Recommendation Using Latest Holdings)
    # Client is active, unrestricted, and KYC-verified.
    # =========================================================================
    if holds_fca == 0 and cross_currency_txs >= 8:
        product = "Foreign Currency Account (FCA)"
        action = "Cross-Sell Dedicated Foreign Currency Account (FCA)"
        rationale = (
            f"Eligible Product Gap: Client executed {cross_currency_txs} cross-currency transactions "
            f"without holding an FCA. KYC = {kyc}, Status = {status}."
        )
        channel = "Mobile App In-App Offer & RM Call"
        priority = "Medium"
        script = (
            f"Good news {name}: Open a BancABC Foreign Currency Account (FCA) in USD/ZAR/EUR "
            f"to reduce cross-currency conversion friction on your frequent multi-currency payments."
        )
    elif holds_card == 0 and income >= 2500:
        product = "BancABC Visa Credit Card"
        action = "Suitable Product Review: Visa International Credit Card"
        rationale = (
            f"Eligible Product Gap: Verified monthly income USD {income:,.0f} with zero Credit Card held "
            f"and healthy active cadence ({days_inactive}d recency)."
        )
        channel = "Relationship Manager & Internet Banking"
        priority = "Medium"
        script = (
            f"Dear {name}, based on your active relationship at {branch}, you are eligible for a "
            f"staff-reviewed BancABC Visa Credit Card consultation."
        )
    elif holds_loan == 0 and segment in ["SME", "Corporate"] and balance >= 200000:
        product = "SME Working Capital Facility"
        action = "Commercial Working Capital Review (RM Approval Required)"
        rationale = (
            f"Eligible Product Gap: Active {segment} client with zero loan facility held and "
            f"verified KYC status."
        )
        channel = "Corporate Relationship Executive Meeting"
        priority = "Medium"
        script = (
            f"Dear {name}, our {branch} commercial team would like to discuss tailored BancABC "
            f"SME Working Capital and trade finance options for your business."
        )
    else:
        product = "Fixed / Term Deposit Placement"
        action = "Term Deposit Yield & Portfolio Review"
        rationale = (
            f"Healthy active client ({days_inactive}d recency, KYC = {kyc}) eligible for "
            f"Fixed Deposit yield optimization."
        )
        channel = "Internet Banking & RM Portfolio Review"
        priority = "Routine"
        script = (
            f"Dear {name}, explore BancABC Fixed Deposit options to earn preferential term rates "
            f"on your core balances."
        )

    return {
        "active_gate": "Gate 3: Expand (Eligible Product Gap)",
        "gate_badge": "Gate 3: Expand",
        "gate_status_color": "success",
        "is_credit_allowed": True,
        "suppressed_offers": "None (All Policy Gates Passed)",
        "policy_block_reason": "Clear (Account Active, KYC Verified, Zero Friction Tickets)",
        "evidence_confidence": evidence_confidence,
        "recommended_product": product,
        "primary_action": action,
        "action_priority": priority,
        "action_channel": channel,
        "rationale": rationale,
        "outreach_script": script
    }
