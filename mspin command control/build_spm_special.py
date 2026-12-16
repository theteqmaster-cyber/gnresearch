#!/usr/bin/env python3
"""
build_spm_special.py — Builds the unified SCS 2211 (Software Project Management)
MSpin exam bank: 60 Standard questions + 18 mathematically verified SPM Special Edition
questions (HIMS Software Quality Management Q1-Q6, NEDMS 100-Mark EVM Q1-Q7, and
5 EVM Forecasting Mastery Drills).

Outputs:
  - /var/www/html/mspin/data/scs2211.json
  - /home/mphatic/Desktop/gnresearch/mspin command control/SCS2211_SPM_Special_Edition_Solutions.md
"""

import importlib.util
import json
import os
from pathlib import Path


def load_standard_builder():
    spec = importlib.util.spec_from_file_location("build_scs2211", "/var/www/html/mspin/build_scs2211.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fmt_money(v: float) -> str:
    sign = "-" if v < 0 else ""
    av = abs(v)
    if abs(av - round(av)) < 1e-6:
        return f"{sign}${int(round(av)):,}"
    return f"{sign}${av:,.2f}"


def build_special_questions(start_num: int):
    qs = []

    def add(topic, edition_label, tier, marks, qtype, prompt, steps, final_answer, tip, table=None):
        idx = len(qs) + 1
        item = {
            "id": f"scs2211-sp{idx:02d}",
            "number": start_num + idx - 1,
            "edition": "special",
            "edition_label": edition_label,
            "topic": topic,
            "tier": tier,
            "marks": marks,
            "type": qtype,
            "prompt": prompt,
            "steps": [{"label": lbl, "body": body} for lbl, body in steps],
            "final_answer": final_answer,
            "tip": tip,
        }
        if table is not None:
            item["table"] = table
        qs.append(item)

    # =========================================================================
    # SECTION A: SOFTWARE QUALITY MANAGEMENT — HIMS CASE STUDY (6 CARDS)
    # =========================================================================
    hims_ctx = (
        "SCENARIO (HIMS): You are PM for a 6-month Hospital Information Management System (HIMS) "
        "automating patient registration, medical records, prescription management, billing, and "
        "appointment scheduling across three hospitals. Pre-deployment review reveals: recurring "
        "calculation/data-processing errors in prescription management; 42% unit test coverage; "
        "developers relying heavily on QA testers; integration inconsistencies between patient "
        "records and billing; and hospital administration insisting on immediate deployment.\n\n"
    )

    add(
        "★ Special: SQM (HIMS)", "SPM Special • Quality", "Moderate", 20, "Case Study",
        hims_ctx + (
            "QUESTION 1 — FUNDAMENTALS OF SOFTWARE QUALITY:\n"
            "(a) Define in the context of SPM: (i) Cost of Quality (CoQ) [2], (ii) Cost of Opportunity [2], "
            "(iii) Software Quality Assurance [2], (iv) Software Quality Control [2].\n"
            "(b) Distinguish between the four CoQ categories and give ONE HIMS example for each: "
            "(i) Prevention [2], (ii) Appraisal [2], (iii) Internal Failure [2], (iv) External Failure [2].\n"
            "(c) Explain how the CoQ model demonstrates the relationship between investment in quality "
            "activities and software failure costs. [4]"
        ),
        [
            ("Step 1 — (a) Core Quality Definitions (8 Marks)",
             "i. Cost of Quality (CoQ) [2]: Total cost incurred across the lifecycle to ensure software meets quality standards (Cost of Conformance: prevention + appraisal) PLUS all costs incurred because the software failed to meet quality requirements (Cost of Non-Conformance: internal + external failure).\n"
             "ii. Cost of Opportunity [2]: The value of the next best forgone alternative or lost business/clinical benefit when resources, time, or budget are diverted to fixing defects instead of building value-adding features (e.g., delayed telemedicine rollout or lost hospital revenue while reworking HIMS).\n"
             "iii. Software Quality Assurance (SQA) [2]: Planned, systematic, process-oriented activities applied across the SDLC to ensure development processes are capable of preventing defects before they are injected.\n"
             "iv. Software Quality Control (SQC) [2]: Operational, product-oriented verification and inspection activities (testing, code reviews, audits) used to detect and correct defects in specific software deliverables."),
            ("Step 2 — (b) Four Categories of CoQ with HIMS Examples (8 Marks)",
             "i. Prevention Costs (Conformance) [2]: Upfront investments to stop defects from occurring.\n"
             "   • HIMS Example: Training developers in clinical dosage validation rules, establishing coding standards, and setting up automated CI unit-test gates before code merges.\n"
             "ii. Appraisal Costs (Conformance) [2]: Costs of evaluating, inspecting, and testing products to verify conformance.\n"
             "   • HIMS Example: Conducting peer code reviews on the prescription module, running automated unit/integration test suites, and performing pre-release security/quality audits.\n"
             "iii. Internal Failure Costs (Non-Conformance) [2]: Costs of fixing defects detected BEFORE deployment to the three hospitals.\n"
             "   • HIMS Example: Developer rework, debugging, and regression re-testing required to fix the patient-records-to-billing integration mismatch discovered during integration testing.\n"
             "iv. External Failure Costs (Non-Conformance) [2]: Costs arising AFTER deployment when defects reach live hospital operations.\n"
             "   • HIMS Example: Emergency hotfixes across 3 hospitals, patient harm/malpractice lawsuits from wrong medication dosages, billing dispute write-offs, and loss of hospital trust."),
            ("Step 3 — (c) CoQ Model Investment vs Failure Relationship (4 Marks)",
             "• Inverse Trade-Off Curve: As investment in Cost of Conformance (Prevention + Appraisal) rises modestly early in the SDLC, Cost of Non-Conformance (Internal + External Failures) drops steeply — because defects caught in requirements/design cost 10×–100× less to fix than defects discovered in live production.\n"
             "• Optimal Quality Point: Total CoQ = (Prevention + Appraisal) + (Internal + External Failure) forms a U-shaped curve. Under-investing in quality (like HIMS's 42% unit coverage and skipped dev testing) places the project on the high-cost failure slope where rework and live clinical failures dwarf any 'saved' testing budget."),
        ],
        "Total CoQ = Cost of Conformance (Prevention + Appraisal) + Cost of Non-Conformance (Internal + External Failure). Modest upfront prevention/appraisal sharply reduces catastrophic internal/external failure costs in HIMS.",
        "Always anchor every CoQ category to a concrete HIMS artifact (prescription dosage validation, billing integration rework, clinical malpractice liability) — generic textbook examples lose application marks.",
        table={
            "headers": ["CoQ Category", "Conformance Type", "Timing", "HIMS Specific Example"],
            "rows": [
                ["Prevention", "Cost of Conformance", "Before coding / upfront", "Dosage validation standards, dev TDD training, CI test gates"],
                ["Appraisal", "Cost of Conformance", "During build / pre-release", "Code reviews, integration tests between billing & records"],
                ["Internal Failure", "Non-Conformance", "Before hospital go-live", "Rework & regression testing on broken prescription calculations"],
                ["External Failure", "Non-Conformance", "After hospital go-live", "Dosage harm lawsuits, emergency patches across 3 hospitals, billing errors"],
            ],
        },
    )

    add(
        "★ Special: SQM (HIMS)", "SPM Special • Quality", "Moderate", 12, "Case Study",
        hims_ctx + (
            "QUESTION 2 — SOFTWARE QUALITY MEASUREMENT:\n"
            "(a) Explain why software quality cannot be adequately evaluated using the number of reported defects alone. [3]\n"
            "(b) Identify and briefly explain THREE software quality metrics a PM could monitor during development "
            "to assess product and process quality. [6]\n"
            "(c) Explain how inadequate unit test coverage (42%) affects the reliability and maintainability of HIMS. [3]"
        ),
        [
            ("Step 1 — (a) Why Raw Defect Count Alone Is Insufficient (3 Marks)",
             "1. Ignores Severity & Criticality: 2 critical dosage-calculation bugs in Prescription Management are far more dangerous than 50 minor cosmetic UI typos.\n"
             "2. Ignores System Size & Testing Effort: A low reported defect count may simply reflect weak testing (like HIMS's 42% coverage), not high quality; a larger module naturally has more raw defects unless normalized per KLOC/FP.\n"
             "3. Ignores Non-Functional Quality Attributes: Defect count tells nothing about usability, response time, security, regulatory compliance, or maintainability."),
            ("Step 2 — (b) Three Development-Phase Quality Metrics (6 Marks — 2 Marks Each)",
             "1. Defect Density (Defects per KLOC or Function Point): Measures defects normalized by module size. Identifies error-prone 'hotspots' like the HIMS prescription module so refactoring and inspection focus where risk is highest.\n"
             "2. Defect Removal Efficiency — DRE = [Defects Found Pre-Release / (Pre-Release + Post-Release Defects)] × 100%: Evaluates how effective the development and testing process is at catching bugs before deployment (target ≥ 90–95% for healthcare systems).\n"
             "3. Code / Branch Coverage & Cyclomatic Complexity (or Mean Time Between Failures / Defect Leakage Rate): Unit/branch coverage measures what fraction of executable paths are verified by automated tests (currently only 42% in HIMS vs ≥ 80% target), while Cyclomatic Complexity flags overly tangled functions prone to calculation bugs."),
            ("Step 3 — (c) Impact of 42% Unit Test Coverage on Reliability & Maintainability (3 Marks)",
             "• Impact on Reliability: 58% of HIMS's codebase runs untested at the unit level, leaving hidden edge-case bugs (e.g., pediatric dosage rounding, null billing codes, leap-year scheduling) to fail unpredictably during live patient care.\n"
             "• Impact on Maintainability: Without a strong unit-test safety net, developers cannot safely refactor or patch the prescription or billing modules without introducing silent regressions elsewhere, slowing future changes and inflating maintenance cost."),
        ],
        "Defect counts ignore severity, size, and test depth; monitor Defect Density, DRE, and Code/Branch Coverage (or Cyclomatic Complexity). 42% coverage leaves 58% of paths unverified (low reliability) and causes fear of regressions during changes (poor maintainability).",
        "Explicitly connect 42% coverage to BOTH terms asked in part (c): Reliability (untested runtime paths failing in hospitals) and Maintainability (regression risk blocking safe code fixes)."
    )

    add(
        "★ Special: SQM (HIMS)", "SPM Special • Quality", "Moderate", 12, "Case Study",
        hims_ctx + (
            "QUESTION 3 — QUALITY MANAGEMENT APPROACHES:\n"
            "(a) Differentiate between Quality Assurance (QA) and Quality Control (QC), highlighting their primary objectives. [4]\n"
            "(b) Explain how the development team could incorporate QA activities throughout the SDLC rather than "
            "depending exclusively on final-stage testing. [4]\n"
            "(c) Developers argue that testing is solely the responsibility of the QA department. Assess this argument "
            "and explain the responsibilities of developers, testers, and project managers in achieving software quality. [4]"
        ),
        [
            ("Step 1 — (a) QA vs QC Differentiation (4 Marks)",
             "• Focus: QA is process-oriented (builds quality into how software is engineered); QC is product-oriented (inspects/tests finished or intermediate deliverables).\n"
             "• Primary Objective: QA's objective is defect PREVENTION (ensuring processes stop bugs from being created); QC's objective is defect DETECTION & CORRECTION (finding and removing bugs in artifacts before release).\n"
             "• Scope & Timing: QA is proactive and continuous across the entire SDLC (everyone's responsibility); QC is reactive and applied at verification checkpoints (test execution, walkthroughs, acceptance checks)."),
            ("Step 2 — (b) Embedding QA Across the Full SDLC (4 Marks)",
             "1. Requirements Phase: Conduct formal requirements reviews and clinician sign-offs with a Requirements Traceability Matrix (RTM) to prevent dosage/billing rule ambiguity.\n"
             "2. Design Phase: Perform architecture & interface contract reviews (e.g., agreeing exact data schemas between Patient Records and Billing before coding starts).\n"
             "3. Implementation Phase: Enforce coding standards, peer code reviews / pull-request approvals, static code analysis, and mandatory developer unit testing in CI pipelines.\n"
             "4. Deployment & Maintenance Phase: Automate build/release checklists, staging dry-runs, and post-incident root-cause retrospectives (CAPA)."),
            ("Step 3 — (c) Assessing the Developers' Argument & Shared Quality Roles (4 Marks)",
             "• Critical Assessment: The developers' argument is FLAWED and dangerous ('throw-it-over-the-wall' anti-pattern). Testing cannot 'test quality into' poorly engineered code — late defect discovery by QA multiplies rework cost, causes bottlenecks, and directly explains HIMS's 42% coverage and recurring calculation errors.\n"
             "• Developers' Responsibility: Write clean, standards-compliant code, author thorough unit tests (≥ 80% coverage), run local static checks, conduct peer code reviews, and fix root causes rather than quick patches.\n"
             "• Testers' / QA Specialists' Responsibility: Design independent integration, system, regression, and risk-based test suites; verify edge cases and non-functional requirements; report reproducible defects objectively.\n"
             "• Project Manager's Responsibility: Establish the Quality Management Plan, allocate realistic schedule/budget for quality activities, enforce quality gates/metrics, foster a shared quality culture, and resist premature release pressure from hospital administration."),
        ],
        "QA prevents defects via better SDLC processes; QC detects defects in deliverables. Quality is shared across Developers (unit tests, reviews, clean code), Testers (independent system/integration verification), and PM (quality gates, resources, governance).",
        "Mention the classic SPM principle: 'You cannot test quality into a product at the end — quality must be built in from Requirements onward.'"
    )

    add(
        "★ Special: SQM (HIMS)", "SPM Special • Quality", "Hard", 19, "Case Study",
        hims_ctx + (
            "QUESTION 4 — SOFTWARE TESTING AND RISK MANAGEMENT:\n"
            "(a) Differentiate between Unit, Integration, System, and Acceptance testing, giving ONE HIMS example for each. [8]\n"
            "(b) Explain Risk-Based Testing (RBT) and discuss why it is particularly useful when testing time and resources are limited. [3]\n"
            "(c) Develop a testing prioritisation approach for HIMS showing how to: (i) Identify risks [2], "
            "(ii) Assess likelihood & impact [2], (iii) Rank by severity [2], (iv) Allocate testing resources [2]."
        ),
        [
            ("Step 1 — (a) Four Levels of Testing with HIMS Examples (8 Marks — 2 Marks Each)",
             "1. Unit Testing: Verifies individual functions/methods in isolation (typically white-box by developers).\n"
             "   • HIMS Example: Testing `calculatePediatricDosage(weightKg, drugId)` with boundary weights and invalid inputs.\n"
             "2. Integration Testing: Verifies interfaces, data exchange, and interactions between combined modules.\n"
             "   • HIMS Example: Verifying that prescribing a drug and recording a lab procedure in Patient Records automatically generates the exact line items and totals in the Billing module.\n"
             "3. System Testing: Verifies the complete, integrated HIMS end-to-end against functional and non-functional requirements (performance, security, concurrent multi-hospital load).\n"
             "   • HIMS Example: Simulating concurrent registration, diagnosis, prescribing, and billing workflows across all three hospitals under peak load.\n"
             "4. Acceptance Testing (UAT): Validates that the live-ready system meets real clinical/business needs and contractual criteria with actual end users.\n"
             "   • HIMS Example: Hospital doctors, pharmacists, nurses, and billing clerks executing real-world patient admission-to-discharge scenarios to grant formal sign-off."),
            ("Step 2 — (b) Risk-Based Testing (RBT) Under Time & Resource Constraints (3 Marks)",
             "• Definition: RBT is a testing strategy that prioritizes test planning, design, and execution according to the risk exposure (Probability of Failure × Business/Safety Impact) of each software feature.\n"
             "• Why Useful Under Constraints: Exhaustive testing is impossible, especially near HIMS's fixed deadline. RBT ensures scarce testing hours and senior testers hit patient-safety and financial-critical modules (Prescription & Billing) FIRST — maximizing risk reduction per hour spent instead of wasting time on low-impact UI screens."),
            ("Step 3 — (c) Four-Step HIMS Testing Prioritisation Approach (8 Marks)",
             "i. Identify Potential Software Risks [2]: Conduct workshops with clinicians, pharmacists, billing leads, and developers; inspect defect logs, low-coverage modules (42%), and complex interfaces. Key risks: R1 Prescription dosage calculation errors; R2 Patient-Records-to-Billing sync loss; R3 Unauthorized medical record access/breach; R4 Multi-hospital registration/appointment sync conflict; R5 Cosmetic appointment calendar formatting.\n"
             "ii. Assess Likelihood & Impact [2]: Score each risk on a 1–5 scale for Probability (P: historical bug rate, complexity, low coverage) and Impact (I: patient safety harm, legal liability, financial loss, clinical downtime).\n"
             "iii. Rank by Severity (Risk Exposure = P × I) [2]:\n"
             "   • Priority 1 (Critical, Score 25): R1 Prescription dosage errors (P=5, I=5 — life-safety risk).\n"
             "   • Priority 2 (High, Score 20): R2 Records-to-Billing data inconsistency (P=5, I=4 — financial/audit impact).\n"
             "   • Priority 3 (High, Score 15): R3 Patient record privacy/access failure (P=3, I=5 — legal/ethical impact).\n"
             "   • Priority 4 (Medium, Score 9): R4 Registration/scheduling sync bugs (P=3, I=3 — operational friction).\n"
             "   • Priority 5 (Low, Score 4): R5 Minor UI/report layout issues (P=2, I=2 — cosmetic).\n"
             "iv. Allocate Testing Resources [2]: Assign ~60% of test effort & senior testers + strict entry/exit gates + automated regression suites to P1–P2 (Prescription & Billing); ~25% to P3 (Security/Records); ~15% smoke/exploratory checks to P4–P5 (Scheduling/UI). Defer P5 fixes to post-release patch if needed."),
        ],
        "Apply 4-level testing (Unit → Integration → System → Acceptance) and RBT (Risk Exposure = Likelihood × Impact), focusing ~60% of constrained test resources on Critical/High risks (Prescription calculations & Records-Billing integration).",
        "Always show a concrete numerical P × I matrix table in part (c) — examiners reward explicit risk scores and percentage resource allocations.",
        table={
            "headers": ["Risk ID & HIMS Module", "Likelihood (1-5)", "Impact (1-5)", "Score (P×I)", "Priority & Resource Share"],
            "rows": [
                ["R1: Prescription dosage calculation", "5", "5", "25", "P1 Critical (~35% effort — exhaustive + clinician sign-off)"],
                ["R2: Patient Records ↔ Billing sync", "5", "4", "20", "P2 High (~25% effort — full integration & reconciliation tests)"],
                ["R3: Medical Records security/access", "3", "5", "15", "P3 High (~20% effort — RBAC & data integrity tests)"],
                ["R4: Appointment / Registration sync", "3", "3", "9", "P4 Medium (~15% effort — core functional & load tests)"],
                ["R5: UI / Report formatting glitches", "2", "2", "4", "P5 Low (~5% effort — smoke test; defer minor fixes)"],
            ],
        },
    )

    add(
        "★ Special: SQM (HIMS)", "SPM Special • Quality", "Very Hard", 21, "Case Study",
        hims_ctx + (
            "QUESTION 5 — SOFTWARE RELEASE MANAGEMENT:\n"
            "(a) Discuss FOUR potential consequences of deploying HIMS with unresolved critical defects, covering "
            "operational, financial, legal, and reputational implications. [4]\n"
            "(b) Explain the difference between a Go/No-Go release decision and a Conditional Release. [3]\n"
            "(c) Develop FIVE measurable software quality criteria that must be satisfied before final deployment approval, "
            "justifying each criterion. [10]\n"
            "(d) Hospital administration insists on proceeding despite outstanding defects. Explain how the PM should "
            "communicate quality risks and support an evidence-based release decision. [4]"
        ),
        [
            ("Step 1 — (a) Four Consequences of Premature Deployment (4 Marks — 1 Mark Each)",
             "1. Operational: Clinical bottlenecks, emergency fallback to paper records across 3 hospitals, medication dispensing delays, and disrupted patient care.\n"
             "2. Financial: Revenue leakage from mismatched patient-billing records, duplicate/lost claims, costly 24/7 emergency hotfix overtime, and potential contract penalties.\n"
             "3. Legal / Regulatory: Medical malpractice lawsuits and regulatory sanctions/license suspension if prescription calculation defects cause patient injury or death, plus health-data compliance breaches.\n"
             "4. Reputational: Severe erosion of public patient trust in the three hospitals and permanent damage to the software vendor's credibility in healthcare IT."),
            ("Step 2 — (b) Go/No-Go Decision vs Conditional Release (3 Marks)",
             "• Go/No-Go Release Decision: A binary gate — the entire system either passes all mandatory release criteria and deploys ('Go') or fails critical criteria and deployment is halted/postponed ('No-Go').\n"
             "• Conditional Release: A controlled partial or constrained deployment permitted ONLY when zero critical/safety defects remain, while minor/medium known issues have documented workarounds, restricted scope (e.g., deploying Registration & Scheduling in 1 pilot hospital while holding Prescription Management offline), and binding remediation deadlines signed off by stakeholders."),
            ("Step 3 — (c) Five Measurable Deployment-Approval Quality Criteria (10 Marks — 2 Marks Each)",
             "1. Zero (0) Open Severity-1 (Critical) and Severity-2 (High) Defects — especially 0 calculation errors in Prescription Management and 0 data mismatches in Billing.\n"
             "   • Justification: Eliminates direct threats to patient safety and hospital financial integrity.\n"
             "2. ≥ 80% Automated Unit Test Coverage Overall (and ≥ 95% Branch Coverage on Prescription & Billing Calculation Logic).\n"
             "   • Justification: Directly closes HIMS's dangerous 42% coverage gap and builds a regression safety net.\n"
             "3. 100% Pass Rate on Patient-Records-to-Billing Integration & End-to-End Regression Test Suites (with 0 reconciliation variances across ≥ 500 simulated patient records).\n"
             "   • Justification: Proves cross-module data consistency across all three hospitals before cutover.\n"
             "4. Formal User Acceptance Testing (UAT) Sign-Off (≥ 95% UAT scenario pass rate by pharmacists, doctors, and billing officers across all 3 hospitals).\n"
             "   • Justification: Validates real clinical fitness-for-use rather than merely developer assumptions.\n"
             "5. Verified Non-Functional Readiness & Rollback Plan: Peak 3-hospital load response ≤ 2 seconds (99.9% uptime in 48-hour soak test), zero critical security vulnerabilities, and a tested rollback/backup procedure executable in ≤ 30 minutes.\n"
             "   • Justification: Guarantees operational resilience and safe recovery if live issues arise."),
            ("Step 4 — (d) Communicating Risks & Driving an Evidence-Based Decision (4 Marks)",
             "1. Present Objective Data, Not Opinions: Bring a concise executive Risk & Readiness Dashboard showing exact defect counts in Prescription Management, 42% coverage gap, billing mismatch test evidence, and quantified failure costs (CoQ comparison: short controlled delay vs external failure/lawsuit cost).\n"
             "2. Frame Risks in Hospital Language: Translate technical defects into patient-safety, legal liability, and financial billing-loss exposure that hospital administrators immediately understand.\n"
             "3. Offer Constructive Options Instead of a Flat 'No': Propose (i) a focused 2–3 week stabilization sprint to hit the 5 exit gates, OR (ii) a phased Conditional Release (launching verified Registration & Scheduling first while keeping Prescription/Billing on legacy systems until verified).\n"
             "4. Formal Governance & Accountability Trail: Document the formal recommendation (`No-Go` for Prescription/Billing) and require written executive risk-acceptance sign-off if administration overrides technical advice."),
        ],
        "Deploying broken HIMS triggers clinical disruption, billing losses, malpractice liability, and reputational ruin. Enforce 5 quantitative release gates (0 Sev-1/2 defects, ≥80%/95% coverage, 100% integration pass, UAT sign-off, load/rollback verification) and negotiate a phased/stabilized release using objective risk data.",
        "In part (c), EVERY criterion must include a concrete NUMBER (0 defects, ≥80% coverage, 100% pass rate, ≤2s latency, ≤30 min rollback) — vague statements like 'good testing' do not count as 'measurable criteria'!",
        table={
            "headers": ["#", "Measurable Release Gate", "Target Threshold", "Why Mandatory for HIMS"],
            "rows": [
                ["1", "Critical / High Open Defects", "0 Sev-1, 0 Sev-2", "Prevents lethal dosage errors & billing corruption"],
                ["2", "Automated Unit Coverage", "≥80% overall; ≥95% Rx/Billing", "Eliminates current 42% blind-spot risk"],
                ["3", "Records ↔ Billing Integration", "100% pass; 0 reconciliation diffs", "Resolves active cross-module inconsistency"],
                ["4", "Clinical UAT Sign-Off", "≥95% pass + 3-hospital sign-off", "Confirms workflow safety with real staff"],
                ["5", "Performance, Security & Rollback", "≤2s load, 0 crit vulns, ≤30m rollback", "Guarantees multi-hospital operational safety"],
            ],
        },
    )

    add(
        "★ Special: SQM (HIMS)", "SPM Special • Quality", "Moderate", 10, "Case Study",
        hims_ctx + (
            "QUESTION 6 — SOFTWARE QUALITY IMPROVEMENT:\n"
            "(a) Explain the purpose of a software quality audit and identify THREE areas to examine during a HIMS audit. [4]\n"
            "(b) Recommend THREE corrective or preventive actions (CAPA) the PM could introduce to minimise future defect recurrence. [3]\n"
            "(c) Explain the role of continuous improvement in maintaining software quality after deployment. [3]"
        ),
        [
            ("Step 1 — (a) Purpose of a Software Quality Audit & 3 HIMS Audit Areas (4 Marks)",
             "• Purpose [1]: An independent, structured evaluation of software processes, work products, and records to verify compliance with standards, uncover systemic root causes of defects, and verify whether quality controls are genuinely working.\n"
             "• Three HIMS Audit Areas [3]:\n"
             "  1. Coding & Unit-Testing Practices: Examine why unit coverage stalled at 42%, whether peer code reviews occur, and how prescription calculations are verified.\n"
             "  2. Requirements & Interface Traceability: Audit the Requirements Traceability Matrix (RTM) and API/schema specifications between Patient Records and Billing to find why integration mismatches arose.\n"
             "  3. Defect Tracking, Configuration & Release Controls: Audit defect logs, root-cause records, version control branching, and CI/CD release-gate compliance."),
            ("Step 2 — (b) Three Corrective / Preventive Actions (CAPA) (3 Marks)",
             "1. Automated CI Quality Gates (Definition of Done): Block code merges unless automated unit tests pass with ≥ 80% coverage (≥ 95% on clinical/billing logic) and static analysis shows zero critical alerts.\n"
             "2. Mandatory Peer Code Reviews & Interface Contract Testing: Require two-person review on all clinical/financial modules and automated contract tests between Patient Records and Billing.\n"
             "3. Root Cause Analysis (RCA / Ishikawa 6Ms) & Developer Quality Training: Run blameless RCA on recurring prescription defects and train developers in Test-Driven Development (TDD) and healthcare domain edge cases."),
            ("Step 3 — (c) Role of Continuous Improvement Post-Deployment (3 Marks)",
             "• Software quality degrades over time ('software entropy') as hospital policies, drug formularies, billing tariffs, and user volumes evolve across the three hospitals.\n"
             "• Continuous improvement (e.g., PDCA — Plan-Do-Check-Act / Kaizen) uses live production telemetry, incident trends, DRE tracking, and clinician feedback to fix root causes, refactor technical debt, expand regression test suites, and prevent recurring defects in every maintenance release."),
        ],
        "A quality audit independently verifies process compliance and uncovers root causes across testing, interface traceability, and release controls. Enforce CI coverage gates, peer reviews/contract tests, and RCA; sustain post-go-live quality via PDCA continuous improvement.",
        "Remember PDCA (Plan-Do-Check-Act) + CAPA (Corrective and Preventive Action) — naming both frameworks elevates an answer from average to distinction."
    )

    # =========================================================================
    # SECTION B: EARNED VALUE MANAGEMENT — NEDMS 100-MARK CASE (7 CARDS)
    # =========================================================================
    # Mathematical verification for NEDMS (Week 12)
    bac = 950_000.0
    pv = 520_000.0
    ev = 450_000.0
    ac = 570_000.0
    planned_dur = 20.0
    sv = ev - pv                     # -70,000
    cv = ev - ac                     # -120,000
    spi = ev / pv                    # 0.8653846...
    cpi = ev / ac                    # 0.78947368...
    pct_complete = (ev / bac) * 100  # 47.36842...
    pct_spent = (ac / bac) * 100     # 60.0
    eac_typ = bac / cpi              # 1,203,333.3333...
    etc_typ = eac_typ - ac           # 633,333.3333...
    vac_typ = bac - eac_typ          # -253,333.3333...
    rev_dur = planned_dur / spi      # 23.1111... weeks
    assert sv == -70_000.0 and cv == -120_000.0
    assert abs(spi - 450 / 520) < 1e-9 and abs(cpi - 450 / 570) < 1e-9
    assert abs(eac_typ - 1_203_333.3333333) < 1e-3
    assert abs(etc_typ - 633_333.3333333) < 1e-3
    assert abs(vac_typ - (-253_333.3333333)) < 1e-3
    assert abs(rev_dur - 23.1111111) < 1e-4

    nedms_table = {
        "headers": ["Week", "4", "8", "12 (Review)", "16", "20 (BAC)"],
        "rows": [["Cumulative PV ($)", "$120,000", "$280,000", "$520,000", "$760,000", "$950,000"]],
    }
    nedms_ctx = (
        "SCENARIO (NEDMS — 100 Marks): The Ministry of Public Service commissioned a National Electronic "
        "Document Management System (NEDMS) scheduled for 20 weeks with BAC = $950,000. At the end of Week 12: "
        "Actual Cost (AC) = $570,000; Earned Value (EV) = $450,000; document indexing & user authentication "
        "modules are delayed; sponsor fears budget overrun and late delivery.\n\n"
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Easy", 12, "Theory",
        nedms_ctx + (
            "QUESTION 1 — FUNDAMENTALS OF EARNED VALUE MANAGEMENT [12 MARKS]:\n"
            "(a) Define: (i) Planned Value (PV) [2], (ii) Earned Value (EV) [2], (iii) Actual Cost (AC) [2], "
            "(iv) Budget at Completion (BAC) [2].\n"
            "(b) Explain why EVM provides a more comprehensive assessment of project performance than simply "
            "comparing planned expenditure against actual expenditure. [4]"
        ),
        [
            ("Step 1 — (a) Core EVM Term Definitions (8 Marks — 2 Marks Each)",
             "i. Planned Value (PV / BCWS) [2]: The authorized, time-phased budget assigned to the scheduled work that SHOULD have been completed by a specific reporting date (at Week 12, PV = $520,000).\n"
             "ii. Earned Value (EV / BCWP) [2]: The authorized budgeted value of the work ACTUALLY completed and accepted up to the reporting date (at Week 12, EV = $450,000).\n"
             "iii. Actual Cost (AC / ACWP) [2]: The total real expenditure actually incurred and recorded in accomplishing the work performed up to the reporting date (at Week 12, AC = $570,000).\n"
             "iv. Budget at Completion (BAC) [2]: The total approved baseline budget for the entire project across all scheduled work packages (BAC = $950,000 at Week 20)."),
            ("Step 2 — (b) Why EVM Beats Simple Planned vs Actual Spend Comparison (4 Marks)",
             "• The 'Spend-Only' Blind Spot: Comparing only PV ($520k) vs AC ($570k) shows you spent $50k more than planned, but tells you NOTHING about how much working software was actually built! Spending less than planned could mean either great efficiency OR severe schedule slippage where work simply didn't happen.\n"
             "• Three-Dimensional Integration: EVM integrates SCOPE (technical work accomplished = EV), SCHEDULE (EV vs PV), and COST (EV vs AC) in one common monetary unit.\n"
             "• Reveals True Variances & Enables Forecasting: In NEDMS, simple PV vs AC looks like only a $50k overrun — EVM reveals the TRUE cost overrun is CV = EV − AC = −$120,000 AND a −$70,000 schedule slip, enabling objective EAC/ETC/duration forecasts."),
        ],
        "PV = budgeted cost of scheduled work; EV = budgeted cost of completed work; AC = actual spend; BAC = total approved budget. EVM integrates Scope + Time + Cost via EV, exposing hidden cost/schedule failures that PV-vs-AC hides.",
        "Always include the classic NEDMS contrast: PV vs AC looks like -$50k, whereas true CV = EV - AC = -$120k because $70k of planned work wasn't even finished!",
        table=nedms_table,
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Moderate", 20, "Calculation",
        nedms_ctx + (
            "QUESTION 2 — EARNED VALUE CALCULATIONS [20 MARKS]:\n"
            "At the end of Week 12, determine/calculate:\n"
            "(a) Planned Value (PV) [2]\n"
            "(b) Schedule Variance (SV) [3]\n"
            "(c) Cost Variance (CV) [3]\n"
            "(d) Schedule Performance Index (SPI) [3]\n"
            "(e) Cost Performance Index (CPI) [3]\n"
            "(f) Percentage of total project work completed [2]\n"
            "(g) Overall schedule & budget status with numerical evidence [4]"
        ),
        [
            ("Step 1 — (a) Planned Value (PV) & Given Baseline Data [2]",
             "From the cumulative PV baseline table at Week 12:\n"
             "• PV = $520,000\n"
             "• EV = $450,000 | AC = $570,000 | BAC = $950,000"),
            ("Step 2 — (b) & (c) Schedule Variance (SV) and Cost Variance (CV) [6]",
             "• (b) SV = EV − PV = $450,000 − $520,000 = −$70,000\n"
             "• (c) CV = EV − AC = $450,000 − $570,000 = −$120,000"),
            ("Step 3 — (d) & (e) Performance Indices SPI and CPI [6]",
             f"• (d) SPI = EV / PV = $450,000 / $520,000 = 45/52 ≈ {spi:.4f} (or {spi:.2f})\n"
             f"• (e) CPI = EV / AC = $450,000 / $570,000 = 15/19 ≈ {cpi:.4f} (or {cpi:.2f})"),
            ("Step 4 — (f) Percentage of Total Project Work Completed [2]",
             f"• % Work Completed = (EV / BAC) × 100% = ($450,000 / $950,000) × 100% = {pct_complete:.2f}%"),
            ("Step 5 — (g) Schedule & Budget Status Verdict [4]",
             f"• Schedule Status: BEHIND SCHEDULE — SV = −$70,000 (< 0) and SPI = {spi:.4f} (< 1.0), meaning the team delivered only 86.54% of the work planned by Week 12.\n"
             f"• Budget Status: OVER BUDGET — CV = −$120,000 (< 0) and CPI = {cpi:.4f} (< 1.0), meaning the project is earning only $0.79 of budgeted value for every $1.00 spent.\n"
             f"• Progress Check: Only {pct_complete:.2f}% of total scope is complete despite 60% of the budget ($570k) and 60% of the timeline (12/20 wks) already consumed."),
        ],
        f"PV = $520,000 | SV = -$70,000 | CV = -$120,000 | SPI = {spi:.4f} | CPI = {cpi:.4f} | % Complete = {pct_complete:.2f}% → Project is BOTH BEHIND SCHEDULE and OVER BUDGET.",
        "Keep full precision (4 decimal places or exact fractions 45/52 and 15/19) when carrying SPI & CPI into Question 4 forecasting to avoid rounding drift!",
        table=nedms_table,
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Moderate", 12, "Analysis",
        nedms_ctx + (
            "QUESTION 3 — INTERPRETATION OF PROJECT PERFORMANCE [12 MARKS]:\n"
            "(a) Interpret the SPI from Q2 and explain what it indicates relative to the original schedule. [3]\n"
            "(b) Explain the significance of a negative Cost Variance (CV = -$120,000) in SPM. [3]\n"
            "(c) The sponsor argues that since $570,000 of $950,000 has been spent, the project must be ~60% complete. "
            "Evaluate this argument using EVM principles. [3]\n"
            "(d) Explain why a project can be simultaneously behind schedule and over budget, using NEDMS. [3]"
        ),
        [
            ("Step 1 — (a) Interpreting SPI = 0.8654 [3]",
             "• SPI = 0.8654 (< 1.0) indicates the project is progressing at only 86.54% of its planned schedule rate — losing roughly 13.46% of planned schedule productivity each week.\n"
             "• Relative to the baseline, $70,000 worth of scheduled deliverables (including document indexing and authentication tasks) remain unfinished at Week 12, putting the 20-week deadline at serious risk."),
            ("Step 2 — (b) Significance of Negative CV (-$120,000) [3]",
             "• A negative CV means Actual Cost ($570,000) exceeds Earned Value ($450,000) by $120,000 — the project is spending more per unit of completed software than budgeted.\n"
             "• In SPM, cost overruns rarely self-correct ('sunk cost' cannot be recovered easily); without intervention, the deficit compounds through the remaining 52.63% of scope and threatens project cancellation or scope cuts."),
            ("Step 3 — (c) Evaluating the Sponsor's '60% Complete' Argument [3]",
             f"• Verdict: INCORRECT — the sponsor confuses Budget Consumed (AC / BAC = $570,000 / $950,000 = {pct_spent:.1f}%) with Physical Work Accomplished (EV / BAC = $450,000 / $950,000 = {pct_complete:.2f}%).\n"
             "• EVM Principle: Spending money does NOT equal producing working software. Because CPI = 0.7895 (< 1), $120,000 of the $570,000 spend reflects cost inefficiency/rework rather than completed baseline deliverables — the project is actually 12.63 percentage points less complete than the sponsor believes."),
            ("Step 4 — (d) Why a Project Can Be Both Behind Schedule AND Over Budget [3]",
             "• Schedule slip and cost overrun frequently share the same root causes and reinforce each other.\n"
             "• In NEDMS: Technical difficulties or unclear requirements in document indexing and user authentication cause rework, debugging delays, and developer overtime/extra contractor hours — burning budget faster (raising AC → CV < 0) while failing to pass milestone sign-offs on time (stalling EV below PV → SV < 0)."),
        ],
        "SPI = 0.8654 means 86.54% schedule efficiency; CV = -$120k signals severe cost burn. The sponsor is wrong: 60% budget spent ≠ 60% complete (true completion = EV/BAC = 47.37%). Rework in indexing/auth drives BOTH high AC and stalled EV.",
        "Part (c) is a classic NUST EVM trap question — explicitly contrast AC/BAC (60% spent) against EV/BAC (47.37% actually earned) for instant full marks."
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Hard", 18, "Calculation",
        nedms_ctx + (
            "QUESTION 4 — PROJECT PERFORMANCE FORECASTING [18 MARKS]:\n"
            "Assume current cost and schedule performance continue for the remainder of implementation:\n"
            "(a) Calculate Estimate at Completion (EAC) under continuing cost performance. [4]\n"
            "(b) Determine Estimate to Complete (ETC) based on your EAC. [3]\n"
            "(c) Calculate Variance at Completion (VAC). [3]\n"
            "(d) Determine revised expected project duration using current SPI. [4]\n"
            "(e) Advise the sponsor whether the original budget ($950,000) and completion date (20 weeks) are likely to be achieved. [4]"
        ),
        [
            ("Step 1 — (a) Estimate at Completion (EAC — Typical Performance) [4]",
             "Formula: EAC = BAC / CPI  (using exact CPI = 450,000 / 570,000 = 15/19 ≈ 0.789474)\n"
             f"• EAC = $950,000 / (450,000 / 570,000) = $950,000 × (570 / 450) = {fmt_money(eac_typ)}\n"
             "  (Note: Using rounded CPI = 0.79 gives $950,000 / 0.79 = $1,202,531.65 — state exact fraction first and show rounded note for maximum clarity.)"),
            ("Step 2 — (b) Estimate to Complete (ETC) [3]",
             "Formula: ETC = EAC − AC\n"
             f"• ETC = {fmt_money(eac_typ)} − $570,000 = {fmt_money(etc_typ)}\n"
             "  (Additional funding still needed from Week 12 to finish remaining work.)"),
            ("Step 3 — (c) Variance at Completion (VAC) [3]",
             "Formula: VAC = BAC − EAC\n"
             f"• VAC = $950,000 − {fmt_money(eac_typ)} = {fmt_money(vac_typ)}\n"
             "  (Negative VAC forecasts a $253,333.33 final budget overrun.)"),
            ("Step 4 — (d) Revised Expected Project Duration [4]",
             "Formula: Revised Duration = Planned Duration / SPI  (using exact SPI = 450,000 / 520,000 = 45/52 ≈ 0.865385)\n"
             f"• Revised Duration = 20 / (45 / 52) = 1,040 / 45 = {rev_dur:.2f} weeks (≈ 23.1 weeks — ~3.1 weeks late).\n"
             "  (Note: Using rounded SPI = 0.87 gives 20 / 0.87 = 22.99 ≈ 23.0 weeks.)"),
            ("Step 5 — (e) Executive Advice to the Project Sponsor [4]",
             f"• Verdict: NEITHER the original $950,000 budget NOR the 20-week deadline will be achieved on the current trajectory.\n"
             f"• Evidence: Projected final cost is {fmt_money(eac_typ)} (overrun of $253,333.33, +26.7% over BAC), requiring {fmt_money(etc_typ)} more when only $380,000 of BAC remains unspent (TCPI = (BAC−EV)/(BAC−AC) = 500k/380k = 1.32 — requiring an unrealistic 32% efficiency jump from 0.79!). Projected finish is Week {rev_dur:.1f} (+3.1 weeks late).\n"
             "• Recommendation: Immediately convene a steering review to approve corrective recovery actions, scope prioritization (MVP release), or formal baseline/budget revision."),
        ],
        f"EAC = {fmt_money(eac_typ)} | ETC = {fmt_money(etc_typ)} | VAC = {fmt_money(vac_typ)} | Revised Duration = {rev_dur:.2f} weeks (~3.1 wks late). Neither the $950k budget nor 20-week deadline is achievable without major intervention.",
        "Bonus insight: mentioning TCPI = (BAC-EV)/(BAC-AC) = 500,000/380,000 = 1.32 proves mathematically why recovering the original budget from CPI = 0.79 is nearly impossible without scope/process changes!"
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Hard", 14, "Case Study",
        nedms_ctx + (
            "QUESTION 5 — MANAGEMENT DECISIONS AND CORRECTIVE ACTIONS [14 MARKS]:\n"
            "(a) Identify FOUR possible reasons why document indexing and user authentication modules are delayed. [4]\n"
            "(b) Recommend FOUR corrective actions to improve BOTH cost and schedule performance. [8]\n"
            "(c) Explain why simply increasing the number of developers assigned to delayed modules may not improve performance. [2]"
        ),
        [
            ("Step 1 — (a) Four Possible Reasons for Indexing & Authentication Delays (4 Marks)",
             "1. Underestimated Technical Complexity: Full-text OCR/metadata indexing across diverse government document formats and secure RBAC/SSO/MFA authentication are far harder than initial estimates assumed.\n"
             "2. Unclear or Changing Government Requirements (Scope Creep): Shifting ministry security compliance rules, audit-logging policies, or legacy department directory integrations causing rework.\n"
             "3. Skill Gaps or Key-Person Bottlenecks: Insufficient specialist experience in search engines (e.g., Elasticsearch/Lucene) or security protocols (OAuth2/SAML/cryptography).\n"
             "4. Unresolved Dependencies or Poor Testing/Rework: Late API contracts, slow ministry approvals/test data access, or defects cycling back repeatedly between dev and test."),
            ("Step 2 — (b) Four Corrective Actions Addressing Cost & Schedule (8 Marks — 2 Marks Each)",
             "1. Fast-Tracking & Critical-Path Re-sequencing (Schedule + Cost-Neutral): Overlap independent workstreams (e.g., build UI and reporting against mocked auth/indexing APIs) so non-blocked modules proceed in parallel without extra labor spend.\n"
             "2. Reuse Proven Off-the-Shelf / Open-Source Components (Cost + Schedule): Adopt vetted libraries/engines (e.g., Keycloak/OIDC for authentication, OpenSearch/Apache Tika for indexing) instead of custom-coding complex security and parsing from scratch — slashing both hours and bug rework.\n"
             "3. Controlled Scope Prioritization / Phased Release — MoSCoW (Cost + Schedule): Lock non-essential features (e.g., advanced analytics or secondary department connectors) into Phase 2 via formal Change Control so Phase 1 delivers core government document capture, auth, and indexing within revised budget/time.\n"
             "4. Targeted Specialist Support, Tighter Cost Controls & Weekly EVM Tracking (Cost + Schedule): Replace unproductive overtime with targeted senior architecture mentoring on the two bottleneck modules, eliminate rework via peer reviews/CI tests, and audit burn rate weekly against CPI/SPI recovery targets."),
            ("Step 3 — (c) Why Adding More Developers Can Backfire — Brooks's Law (2 Marks)",
             "• Brooks's Law ('Adding manpower to a late software project makes it later'): New developers require ramp-up and mentoring time from existing senior engineers, temporarily REDUCING net output.\n"
             "• Communication Overhead Explosion: Communication channels grow quadratically as n(n − 1) / 2, while tightly coupled tasks like authentication and indexing cannot be infinitely partitioned — driving AC up even faster (worsening CPI) without shortening the critical path."),
        ],
        "Delays stem from technical complexity, changing compliance requirements, skill gaps, and rework. Fix via fast-tracking, reusing proven auth/indexing engines, MoSCoW scope phasing, and tighter RCA/cost controls — avoiding Brooks's Law blindly.",
        "Always name Brooks's Law and cite n(n-1)/2 communication overhead in part (c) — it is Mr. Bhuru's favorite SPM law!"
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Moderate", 12, "Theory",
        nedms_ctx + (
            "QUESTION 6 — EVM PERFORMANCE INDICATORS AND DECISION-MAKING [12 MARKS]:\n"
            "You must present a performance report to the project steering committee:\n"
            "(a) Explain the difference between Schedule Variance (SV) and Schedule Performance Index (SPI). [4]\n"
            "(b) Explain the difference between Cost Variance (CV) and Cost Performance Index (CPI). [4]\n"
            "(c) Identify TWO advantages of using graphical representations of EVM indicators when communicating "
            "with senior management. [4]"
        ),
        [
            ("Step 1 — (a) Schedule Variance (SV) vs Schedule Performance Index (SPI) (4 Marks)",
             "• Formula & Unit: SV = EV − PV is an ABSOLUTE monetary difference (in dollars, e.g., −$70,000); SPI = EV / PV is a RELATIVE, dimensionless efficiency ratio (e.g., 0.8654).\n"
             "• Decision Usefulness: SV tells the committee the dollar magnitude of work behind/ahead of baseline, whereas SPI enables cross-project comparison regardless of budget size and directly forecasts revised duration (Planned Duration / SPI).\n"
             "• Thresholds: On-schedule benchmark is SV = $0 vs SPI = 1.0."),
            ("Step 2 — (b) Cost Variance (CV) vs Cost Performance Index (CPI) (4 Marks)",
             "• Formula & Unit: CV = EV − AC is an ABSOLUTE dollar overrun/underrun (e.g., −$120,000); CPI = EV / AC is a RELATIVE cost-efficiency ratio (e.g., 0.7895 = $0.79 earned per $1 spent).\n"
             "• Decision Usefulness: CV shows how much cash has been lost to inefficiency so far, whereas CPI scales across projects of different sizes and feeds directly into final cost forecasting (EAC = BAC / CPI).\n"
             "• Thresholds: On-budget benchmark is CV = $0 vs CPI = 1.0."),
            ("Step 3 — (c) Two Advantages of Graphical EVM Representations for Senior Management (4 Marks)",
             "1. Instant Trend & Divergence Visibility (S-Curves): Plotting cumulative PV, EV, and AC curves over time lets executives immediately spot widening cost/schedule gaps and deterioration trends in seconds — far faster than scanning dense spreadsheet tables.\n"
             "2. Faster Executive Alignment & Forecasting Clarity: Visual projections (dotted EAC/revised-completion trajectories and CPI/SPI bullseye/traffic-light charts) make the consequences of inaction unmistakable, accelerating steering-committee decisions on budget, scope, or schedule recovery."),
        ],
        "SV & CV are absolute dollar differences (EV−PV, EV−AC); SPI & CPI are relative dimensionless efficiency ratios (EV/PV, EV/AC) used for benchmarking and forecasting. Graphical S-curves give instant trend visibility and faster executive decision-making.",
        "Always contrast Absolute ($ magnitude) vs Relative (ratio / cross-project comparability + forecasting power) for full 4/4 on parts (a) and (b)."
    )

    add(
        "★ Special: EVM (NEDMS)", "SPM Special • EVM", "Moderate", 12, "Theory",
        nedms_ctx + (
            "QUESTION 7 — PROJECT CONTROL AND PERFORMANCE MANAGEMENT [12 MARKS]:\n"
            "(a) Explain the purpose of establishing a Performance Measurement Baseline (PMB) before commencing development. [3]\n"
            "(b) Discuss THREE limitations of using EVM in software development projects. [6]\n"
            "(c) Explain why the PM should regularly monitor and update EVM indicators instead of waiting until project end. [3]"
        ),
        [
            ("Step 1 — (a) Purpose of the Performance Measurement Baseline (PMB) (3 Marks)",
             "• A PMB is the approved, time-phased integration of Scope, Schedule, and Cost (the cumulative PV curve against which execution is judged).\n"
             "• Purpose: Provides an objective reference yardstick to compute SV, CV, SPI, and CPI; prevents silent scope creep (changes require formal Change Control); and enables transparent accountability to the sponsor."),
            ("Step 2 — (b) Three Limitations of EVM in Software Development (6 Marks — 2 Marks Each)",
             "1. Ignores Software Quality & Technical Debt: EVM counts completed work packages as 'earned' (EV) even if the code is buggy, poorly tested, or unmaintainable — masking hidden rework costs until late testing.\n"
             "2. Difficulty Measuring Partial Progress ('90% Done Syndrome'): Because software is intangible, estimating % complete on half-coded modules (like indexing or auth) is subjective and easily inflated.\n"
             "3. Weak Fit for Highly Volatile / Agile Projects & Critical-Path Blindness: Frequent requirement changes force constant baseline re-planning, and aggregate SV/SPI does not distinguish whether a delay sits on the Critical Path or on a non-critical task with float."),
            ("Step 3 — (c) Why Regular EVM Monitoring Beats End-of-Project Review (3 Marks)",
             "• Early Warning While Leverage Is High: Periodic monitoring (weekly/bi-weekly) catches CPI/SPI slippage early (e.g., at Week 4–8 when variance is small and fixable), whereas waiting until Week 20 produces a post-mortem when the entire $950k budget is already spent.\n"
             "• Enables Proactive Course Correction & Accurate Forecasting: Tracking trends across reporting periods verifies whether corrective actions actually bend CPI/SPI back toward 1.0 and keeps the sponsor informed with no late surprises."),
        ],
        "The PMB sets the approved Scope-Schedule-Cost yardstick. Software EVM limitations include quality blindness, intangible partial-progress estimation, and Agile/critical-path limits. Regular monitoring enables early corrective action before funds are exhausted.",
        "Mention 'Quality Blindness' and '90% Done Syndrome' in part (b) — they connect EVM directly to the HIMS Quality case!"
    )

    # =========================================================================
    # SECTION C: EVM FORECASTING MASTERY DRILLS (5 CARDS)
    # =========================================================================
    # Drill 1: Week 10 3-way EAC
    d1_bac, d1_ev, d1_ac, d1_pv = 800_000.0, 320_000.0, 400_000.0, 380_000.0
    d1_cpi = d1_ev / d1_ac                        # 0.80
    d1_spi = d1_ev / d1_pv                        # 0.842105...
    d1_eac_atyp = d1_ac + (d1_bac - d1_ev)        # 880,000
    d1_eac_typ = d1_bac / d1_cpi                  # 1,000,000
    d1_eac_comb = d1_ac + (d1_bac - d1_ev) / (d1_cpi * d1_spi)  # 1,112,500
    d1_etc_typ = d1_eac_typ - d1_ac               # 600,000
    d1_vac_typ = d1_bac - d1_eac_typ              # -200,000
    assert abs(d1_cpi - 0.8) < 1e-9
    assert abs(d1_eac_atyp - 880_000.0) < 1e-6
    assert abs(d1_eac_typ - 1_000_000.0) < 1e-6
    assert abs(d1_eac_comb - 1_112_500.0) < 1e-6
    assert abs(d1_etc_typ - 600_000.0) < 1e-6
    assert abs(d1_vac_typ - (-200_000.0)) < 1e-6

    add(
        "★ Special: EVM Forecasting", "SPM Special • Forecasting", "Hard", 20, "Calculation",
        "At the end of Week 10, a software development project reports:\n"
        "• BAC = $800,000 | EV = $320,000 | AC = $400,000 | PV = $380,000\n\n"
        "(a) Calculate CPI and SPI. [4]\n"
        "(b) Calculate EAC under three assumptions: (i) remaining work at original planned cost rate (atypical) [3], "
        "(ii) current cost performance continues (typical CPI) [3], (iii) both cost and schedule performance influence remaining cost [3].\n"
        "(c) Calculate ETC using the typical CPI EAC. [2]\n"
        "(d) Calculate VAC under the same assumption. [2]\n"
        "(e) Explain why the three EAC forecasting approaches produce different estimates. [3]",
        [
            ("Step 1 — (a) CPI and SPI [4]",
             f"• CPI = EV / AC = $320,000 / $400,000 = {d1_cpi:.2f}\n"
             f"• SPI = EV / PV = $320,000 / $380,000 = 16/19 ≈ {d1_spi:.4f} (or 0.84)"),
            ("Step 2 — (b) Three EAC Formulas Computed [9]",
             f"Remaining budgeted work = BAC − EV = $800,000 − $320,000 = $480,000.\n"
             f"• (i) Atypical (Original Planned Rate): EAC = AC + (BAC − EV) = $400,000 + $480,000 = {fmt_money(d1_eac_atyp)}\n"
             f"• (ii) Typical (CPI Continues): EAC = BAC / CPI = $800,000 / 0.80 = {fmt_money(d1_eac_typ)}\n"
             f"• (iii) Combined Cost & Schedule (CPI × SPI): CPI × SPI = 0.80 × (16/19) = 64/95 ≈ 0.673684.\n"
             f"  EAC = AC + (BAC − EV) / (CPI × SPI) = $400,000 + $480,000 / (64/95) = $400,000 + $712,500 = {fmt_money(d1_eac_comb)}\n"
             "  (Note: Using rounded SPI = 0.84 gives CPI × SPI = 0.672 → $400,000 + $714,285.71 = $1,114,285.71.)"),
            ("Step 3 — (c) & (d) ETC and VAC (Typical CPI Assumption) [4]",
             f"• (c) ETC = EAC − AC = $1,000,000 − $400,000 = {fmt_money(d1_etc_typ)}\n"
             f"• (d) VAC = BAC − EAC = $800,000 − $1,000,000 = {fmt_money(d1_vac_typ)} (projected $200,000 overrun)"),
            ("Step 4 — (e) Why the Three Approaches Differ [3]",
             "• Each formula models a different assumption about the FUTURE efficiency of the $480,000 remaining work:\n"
             "  1. Atypical ($880k — most optimistic): assumes the $80k past overrun was a one-off event and future work runs at CPI = 1.0.\n"
             "  2. Typical ($1,000k — baseline trend): assumes systemic cost inefficiency (CPI = 0.80) persists across all remaining work.\n"
             "  3. Combined CPI × SPI ($1,112.5k — most conservative): assumes BOTH cost inefficiency (0.80) AND schedule-recovery costs/overtime from SPI = 0.8421 further inflate remaining cost."),
        ],
        f"CPI = 0.80, SPI = 0.8421 | EAC: (i) $880,000 (Atypical), (ii) $1,000,000 (Typical), (iii) $1,112,500 (CPI×SPI) | Typical ETC = $600,000 | VAC = -$200,000.",
        "Notice the exact fraction trick: 0.80 × (16/19) = 64/95, and $480,000 × 95 / 64 = $712,500 exact! Always check exact fractions before rounding.",
        table={
            "headers": ["Forecasting Assumption", "Formula", "Projected EAC", "Projected Overrun"],
            "rows": [
                ["(i) Atypical (Planned Rate)", "AC + (BAC − EV)", "$880,000", "$80,000"],
                ["(ii) Typical (CPI Continues)", "BAC / CPI", "$1,000,000", "$200,000"],
                ["(iii) Combined (CPI × SPI)", "AC + (BAC − EV)/(CPI × SPI)", "$1,112,500", "$312,500"],
            ],
        },
    )

    add(
        "★ Special: EVM Forecasting", "SPM Special • Forecasting", "Moderate", 12, "Theory",
        "A software project experienced unexpected early expenditure replacing faulty development hardware and "
        "recruiting additional developers. The PM believes these problems are isolated and will not affect "
        "remaining development activities.\n\n"
        "(a) Explain the difference between Typical and Atypical cost performance in EVM forecasting. [4]\n"
        "(b) Under what circumstances should a PM use a Typical performance assumption? [2]\n"
        "(c) Under what circumstances is an Atypical performance assumption more appropriate? [2]\n"
        "(d) Explain why selecting an inappropriate forecasting assumption leads to poor PM decisions. [4]",
        [
            ("Step 1 — (a) Typical vs Atypical Cost Performance (4 Marks)",
             "• Typical Cost Performance: Assumes variances experienced to date are SYSTEMIC and will continue at the same CPI rate for all remaining work → uses EAC = BAC / CPI (or AC + (BAC − EV) / CPI).\n"
             "• Atypical Cost Performance: Assumes variances experienced to date were ISOLATED / ONE-OFF anomalies that will NOT recur, so remaining work will execute at the originally planned rate (CPI = 1.0) → uses EAC = AC + (BAC − EV)."),
            ("Step 2 — (b) When to Use Typical Performance [2]",
             "Use Typical when variances reflect ongoing, structural issues — e.g., chronic under-estimation, lower-than-planned team velocity, rising developer salaries/cloud tariffs, or persistent technical debt/rework across modules."),
            ("Step 3 — (c) When to Use Atypical Performance [2]",
             "Use Atypical when variances came from a verified, resolved one-time shock — e.g., replacing faulty hardware, a one-off recruitment/onboarding fee, or a single third-party license purchase — with strong evidence that remaining baseline estimates remain valid."),
            ("Step 4 — (d) Consequences of Choosing the Wrong Assumption (4 Marks)",
             "1. Using Atypical When Variance Is Actually Systemic (Over-Optimism): Severely understates EAC, leaving the project out of cash mid-stream, delaying vital scope/budget interventions, and destroying sponsor trust.\n"
             "2. Using Typical When Variance Was Truly One-Off (Over-Pessimism): Inflates EAC artificially, which can trigger unnecessary panic — cancelling a healthy project, slashing valuable features, or locking up excess contingency funds needed by other projects."),
        ],
        "Typical assumes past CPI persists (systemic issues → BAC/CPI); Atypical assumes past overrun was one-off (resolved shock → AC + BAC - EV). Choosing wrongly causes either surprise mid-project cash exhaustion (under-forecasting) or unnecessary scope cuts/cancellation (over-forecasting).",
        "Always explain BOTH failure directions in part (d): too optimistic (Atypical used mistakenly) AND too pessimistic (Typical used mistakenly)."
    )

    # Drill 3: Bottom-Up Estimating
    d3_bac, d3_ac, d3_ev = 1_000_000.0, 450_000.0, 400_000.0
    d3_acts = [
        ("User authentication", 90_000),
        ("Database integration", 110_000),
        ("Reporting module", 85_000),
        ("Security testing", 75_000),
        ("System deployment", 60_000),
    ]
    d3_etc = sum(c for _, c in d3_acts)   # 420,000
    d3_eac = d3_ac + d3_etc                # 870,000
    d3_vac = d3_bac - d3_eac               # +130,000
    assert d3_etc == 420_000 and d3_eac == 870_000 and d3_vac == 130_000

    add(
        "★ Special: EVM Forecasting", "SPM Special • Forecasting", "Moderate", 12, "Calculation",
        "A software project has BAC = $1,000,000, AC = $450,000, and EV = $400,000. Following a detailed review, "
        "the PM asks the technical team to estimate every remaining development activity individually (see table).\n\n"
        "(a) Explain the concept of Bottom-Up Estimating in EVM forecasting. [3]\n"
        "(b) Calculate the Estimate to Complete (ETC) from the team's individual activity estimates. [3]\n"
        "(c) Determine the revised Estimate at Completion (EAC). [2]\n"
        "(d) Calculate the Variance at Completion (VAC). [2]\n"
        "(e) Explain TWO advantages of Bottom-Up Forecasting over relying exclusively on historical indices (CPI). [2]",
        [
            ("Step 1 — (a) Concept of Bottom-Up Estimating in EVM [3]",
             "• Bottom-Up Estimating (re-estimating ETC from scratch) abandons formulaic projections based on past CPI and instead estimates the cost of each remaining work package/activity at the lowest WBS level using current technical knowledge, then rolls (sums) them up into a new ETC, giving EAC = AC + Bottom-Up ETC.\n"
             "• It is the most accurate forecasting method when original baseline assumptions are outdated or scope/architecture has changed significantly."),
            ("Step 2 — (b) Bottom-Up ETC Calculation [3]",
             "Sum all five remaining activity estimates:\n"
             "• ETC = $90,000 + $110,000 + $85,000 + $75,000 + $60,000 = $420,000"),
            ("Step 3 — (c) & (d) Revised EAC and VAC [4]",
             f"• (c) EAC = AC + Bottom-Up ETC = $450,000 + $420,000 = {fmt_money(d3_eac)}\n"
             f"• (d) VAC = BAC − EAC = $1,000,000 − $870,000 = +{fmt_money(d3_vac)} (favorable — projected $130,000 UNDER budget!)"),
            ("Step 4 — (e) Two Advantages Over Historical Indices Alone [2]",
             "1. Reflects Real Current Technical Reality & Scope Changes: Captures updated complexity, architecture discoveries, reused libraries, or newly introduced requirements that historical CPI cannot foresee.\n"
             "2. Greater Granularity & Team Buy-In: Because the technical team estimates each remaining module directly, the forecast exposes exact activity-level cost drivers and builds stronger accountability to hit the revised target."),
        ],
        "Bottom-Up ETC = $420,000 | Revised EAC = $870,000 | VAC = +$130,000 (projected $130,000 UNDER budget despite earlier CPI = 0.89!).",
        "Notice the sign of VAC here: +$130,000 is POSITIVE (favorable / under budget)! Don't reflexively assume every EVM problem ends in an overrun — always compute BAC - EAC carefully.",
        table={
            "headers": ["Remaining Activity", "Estimated Cost ($)"],
            "rows": [[name, f"${cost:,}"] for name, cost in d3_acts] + [["TOTAL Bottom-Up ETC", "$420,000"]],
        },
    )

    # Drill 4: Three-Method Comparison
    d4_bac, d4_ev, d4_ac, d4_cpi, d4_bu_etc = 600_000.0, 240_000.0, 300_000.0, 0.80, 390_000.0
    assert abs(d4_ev / d4_ac - d4_cpi) < 1e-9
    d4_eac_atyp = d4_ac + (d4_bac - d4_ev)   # 660,000
    d4_eac_typ = d4_bac / d4_cpi             # 750,000
    d4_eac_bu = d4_ac + d4_bu_etc            # 690,000
    assert d4_eac_atyp == 660_000 and d4_eac_typ == 750_000 and d4_eac_bu == 690_000

    add(
        "★ Special: EVM Forecasting", "SPM Special • Forecasting", "Easy", 10, "Calculation",
        "A project reports: BAC = $600,000 | EV = $240,000 | AC = $300,000 | CPI = 0.80.\n"
        "The PM compares three EAC forecasting methods:\n\n"
        "(a) Calculate EAC assuming future work completes at the original budgeted rate. [2]\n"
        "(b) Calculate EAC assuming current cost performance (CPI = 0.80) continues. [2]\n"
        "(c) A fresh Bottom-Up assessment estimates remaining work at $390,000. Calculate revised EAC. [2]\n"
        "(d) Compare the three EAC results and identify which produces the highest projected final cost. [2]\n"
        "(e) Explain why the PM must consider project circumstances before selecting an EAC technique. [2]",
        [
            ("Step 1 — (a), (b), (c) Computing All Three EAC Forecasts [6]",
             f"• (a) Atypical (Planned Rate): EAC = AC + (BAC − EV) = $300,000 + ($600,000 − $240,000) = $300,000 + $360,000 = {fmt_money(d4_eac_atyp)}\n"
             f"• (b) Typical (CPI Continues): EAC = BAC / CPI = $600,000 / 0.80 = {fmt_money(d4_eac_typ)}\n"
             f"• (c) Bottom-Up Re-estimate: EAC = AC + New ETC = $300,000 + $390,000 = {fmt_money(d4_eac_bu)}"),
            ("Step 2 — (d) Comparison & Highest Projected Cost [2]",
             "• Ranking (Lowest → Highest): Atypical ($660,000) < Bottom-Up ($690,000) < Typical CPI ($750,000).\n"
             "• Highest Projected Final Cost: The Typical CPI method ($750,000, forecasting a $150,000 overrun vs BAC) produces the highest estimate because it projects the full 20% inefficiency (CPI = 0.80) onto all $360,000 of remaining work."),
            ("Step 3 — (e) Why Project Circumstances Dictate Technique Choice [2]",
             "• The $90,000 spread between $660k and $750k changes funding and scope decisions dramatically. The PM must diagnose WHY CPI dropped to 0.80 (one-off shock → Atypical; systemic productivity issue → Typical; changed architecture/requirements → Bottom-Up) rather than blindly picking a formula."),
        ],
        "Atypical EAC = $660,000 | Bottom-Up EAC = $690,000 | Typical CPI EAC = $750,000 (HIGHEST). Always match the formula to the verified root cause of variance.",
        "Quick sanity check: when CPI < 1.0, Typical (BAC/CPI) is ALWAYS higher than Atypical (AC + BAC - EV) because dividing remaining work by CPI < 1 inflates ETC."
    )

    # Drill 5: Government Licensing Platform
    d5_bac, d5_pv, d5_ev, d5_ac = 1_500_000.0, 900_000.0, 750_000.0, 1_000_000.0
    d5_cpi = d5_ev / d5_ac                         # 0.75
    d5_spi = d5_ev / d5_pv                         # 0.8333...
    d5_cv = d5_ev - d5_ac                          # -250,000
    d5_sv = d5_ev - d5_pv                          # -150,000
    d5_eac_typ = d5_bac / d5_cpi                   # 2,000,000
    d5_eac_atyp = d5_ac + (d5_bac - d5_ev)         # 1,750,000
    assert d5_cpi == 0.75 and abs(d5_spi - 5 / 6) < 1e-9
    assert d5_cv == -250_000 and d5_sv == -150_000
    assert d5_eac_typ == 2_000_000 and d5_eac_atyp == 1_750_000

    add(
        "★ Special: EVM Forecasting", "SPM Special • Forecasting", "Hard", 14, "Calculation",
        "A software company is building an online government licensing platform (BAC = $1,500,000). At Week 14:\n"
        "• PV = $900,000 | EV = $750,000 | AC = $1,000,000\n"
        "Internal review confirms the initial cost overrun came from a once-off database migration problem, and "
        "remaining work is expected to follow the original cost baseline despite schedule delays.\n\n"
        "(a) Calculate CPI, SPI, CV, and SV. [6]\n"
        "(b) Calculate EAC assuming current cost performance continues (Typical). [2]\n"
        "(c) Calculate EAC assuming the initial overrun was atypical and future work follows original baseline rate. [2]\n"
        "(d) Explain which forecasting method is more appropriate given the circumstances. [2]\n"
        "(e) Recommend TWO actions the PM should take to improve the accuracy of future EVM forecasts. [2]",
        [
            ("Step 1 — (a) CPI, SPI, CV, and SV [6]",
             f"• CPI = EV / AC = $750,000 / $1,000,000 = {d5_cpi:.2f}\n"
             f"• SPI = EV / PV = $750,000 / $900,000 = 5/6 ≈ {d5_spi:.4f} (or 0.83)\n"
             f"• CV = EV − AC = $750,000 − $1,000,000 = {fmt_money(d5_cv)} (over budget)\n"
             f"• SV = EV − PV = $750,000 − $900,000 = {fmt_money(d5_sv)} (behind schedule)"),
            ("Step 2 — (b) & (c) Typical vs Atypical EAC [4]",
             f"• (b) Typical EAC = BAC / CPI = $1,500,000 / 0.75 = {fmt_money(d5_eac_typ)}\n"
             f"• (c) Atypical EAC = AC + (BAC − EV) = $1,000,000 + ($1,500,000 − $750,000) = {fmt_money(d5_eac_atyp)}"),
            ("Step 3 — (d) Most Appropriate Method [2]",
             "• Choose the ATYPICAL forecast ($1,750,000): Internal review verified that the $250,000 overrun stemmed from an isolated, resolved once-off database migration issue and remaining tasks will track original cost rates. Using Typical ($2,000,000) would unfairly project a one-time migration shock onto the remaining $750,000 of normal development.\n"
             "  (Caveat to note: Because SPI = 0.8333 shows ongoing schedule delay, the PM must monitor whether schedule-recovery pressure later reintroduces cost overrun!)"),
            ("Step 4 — (e) Two Actions to Improve Future EVM Forecast Accuracy [2]",
             "1. Track Incremental Period-by-Period CPI (Post-Week 14) & Re-Verify Baseline Assumptions: Measure weekly/sprint CPI on new post-migration work packages to confirm efficiency truly returns to ~1.0 (switching back to Typical or Bottom-Up immediately if it doesn't).\n"
             "2. Enforce Objective Earned-Value Completion Rules & Granular WBS Decomposition: Break remaining modules into small work packages with binary/milestone verification criteria (e.g., 0/100 or tested-deliverable gates) and timely AC accounting to eliminate optimistic progress bias."),
        ],
        "CPI = 0.75, SPI = 0.8333, CV = -$250,000, SV = -$150,000 | Typical EAC = $2,000,000 | Atypical EAC = $1,750,000 (MORE APPROPRIATE due to verified once-off DB migration issue).",
        "Mentioning the caveat that SPI = 0.8333 still needs monitoring — even while selecting Atypical $1,750,000 — shows mature project-control thinking!"
    )

    return qs


def export_markdown_companion(special_qs, out_md: Path):
    lines = [
        "# SCS 2211 — Software Project Management (SPM Special Edition Worked Solutions)",
        "",
        "> **Course:** `SCS 2211 — Software Project Management` • **Source:** MSpin Command Control Special Edition (HIMS Software Quality Management Q1–Q6 + NEDMS 100-Mark EVM Case Q1–Q7 + 5 EVM Forecasting Drills). All calculations mathematically verified.",
        "",
        "---",
        "",
    ]
    for q in special_qs:
        lines.append(f"## Q{q['number']} — {q['topic']} ({q['marks']} Marks | {q['tier']})")
        lines.append("")
        lines.append(f"**Prompt:**\n\n{q['prompt']}")
        lines.append("")
        if "table" in q:
            hdr = q["table"]["headers"]
            lines.append("| " + " | ".join(hdr) + " |")
            lines.append("| " + " | ".join(["---"] * len(hdr)) + " |")
            for r in q["table"]["rows"]:
                lines.append("| " + " | ".join(r) + " |")
            lines.append("")
        for s in q["steps"]:
            lines.append(f"### {s['label']}")
            lines.append(s["body"])
            lines.append("")
        lines.append(f"**Final Answer:** {q['final_answer']}")
        lines.append("")
        lines.append(f"> **Exam Tip:** {q['tip']}")
        lines.append("")
        lines.append("---")
        lines.append("")
    out_md.write_text("\n".join(lines), encoding="utf-8")


def main():
    std_mod = load_standard_builder()
    std_qs = std_mod.build_questions()
    assert len(std_qs) == 60, f"Expected 60 standard questions, got {len(std_qs)}"
    for q in std_qs:
        q["edition"] = "standard"

    sp_qs = build_special_questions(start_num=len(std_qs) + 1)
    assert len(sp_qs) == 18, f"Expected 18 special questions, got {len(sp_qs)}"

    questions = std_qs + sp_qs
    ids = set()
    tier_counts = {}
    topic_counts = {}
    edition_counts = {}
    ordered_topics = []
    for idx, q in enumerate(questions, 1):
        assert q["number"] == idx
        assert q["id"] not in ids
        ids.add(q["id"])
        assert q["prompt"].strip() and len(q["steps"]) >= 2 and q["final_answer"].strip() and q["tip"].strip()
        tier_counts[q["tier"]] = tier_counts.get(q["tier"], 0) + 1
        topic_counts[q["topic"]] = topic_counts.get(q["topic"], 0) + 1
        ed = q.get("edition", "standard")
        edition_counts[ed] = edition_counts.get(ed, 0) + 1
        if q["topic"] not in ordered_topics:
            ordered_topics.append(q["topic"])

    payload = {
        "course_code": "SCS 2211",
        "course_slug": "scs2211",
        "course_name": "Software Project Management",
        "subtitle": "NUST Part 2.2 • 60 Standard + 18 ★ SPM Special Edition (Quality & EVM)",
        "special_edition_title": "SPM Special Edition",
        "version": 2,
        "total_questions": len(questions),
        "edition_counts": edition_counts,
        "topics": ordered_topics,
        "tier_counts": tier_counts,
        "topic_counts": topic_counts,
        "formulas": std_mod.build_formulas(),
        "questions": questions,
    }

    out_json = Path("/var/www/html/mspin/data/scs2211.json")
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    os.chmod(out_json, 0o666)

    out_md = Path("/home/mphatic/Desktop/gnresearch/mspin command control/SCS2211_SPM_Special_Edition_Solutions.md")
    export_markdown_companion(sp_qs, out_md)

    print("GENERATED:", out_json, "| TOTAL:", len(questions), "| EDITIONS:", edition_counts)
    print("EXPORTED MD:", out_md)


if __name__ == "__main__":
    main()

