# SCS 2214 — Group Project Master Exam Bank (Group 6 • Arduino Autonomous Delivery Robot / Egrocca)

> **Course:** `SCS 2214 — Group Project` • **Grounded Strictly In:** All 5 unique Group 6 updated past-exam model-answer scripts (Phase 1 Main, 2023 Special, 2024 Main, July 2024 Special, March 2025 Main) • **Student Role:** Mphathisi Ndlovu (Programmer 2).

---

## Q01 — [2025 Main • Q1] Core Concepts & IP (20 Marks)

**Prompt:**

Explain the following four core ICT project concepts and show concretely how EACH applies to Group 6's Arduino-Based Autonomous Delivery Robot (Egrocca):
(a) Project Proposal [5]   (b) Prototype [5]   (c) Trademark [5]   (d) Stakeholder [5]

### Step 1 — (a) Proposal [5]
• Concept: Formal document presenting a project idea to request approval, resources, or funding — detailing problem, aim, objectives, justification, scope/deliverables, methodology, cost, schedule, and risks.
• Group 6 Application: Identified rural small-item delivery difficulty and cargo theft risk; set aim + 6 objectives; justified affordable robotics & learning; fixed scope and exclusions in the Project Charter (Appendix E) with WBS (WP1–WP10) and 5-week schedule.

### Step 2 — (b) Prototype [5]
• Concept: An early working or partly working model built to test concepts, demonstrate behaviour, gather feedback, and catch defects early (low/high fidelity; throw-away or evolutionary).
• Group 6 Application: Physical Arduino Uno rover (L298N, DC motors, HC-SR04, keypad) proving controlled movement & 25 cm obstacle avoidance; HTML/CSS/JS Egrocca dashboard prototype (sample data); plus ROS 2, Gazebo, Node-RED, and XOD exploration prototypes.

### Step 3 — (c) Trademark [5]
• Concept: A distinctive word, name, logo, symbol, or slogan identifying one business's goods/services from competitors; registration (under Zimbabwe's Trade Marks Act) grants exclusive brand rights and legal protection against confusingly similar marks.
• Group 6 Application: Our operator dashboard carries the brand name 'Egrocca' (report also cites 'ShopDroid'). Before commercial launch, we would run a clearance search against existing marks and register the name and logo as a trademark.

### Step 4 — (d) Stakeholder [5]
• Concept: Any person, group, or organisation with an interest in, affected by, or able to influence a project (internal: team/sponsor; external: users/regulators/community). Identifying them early anchors system requirements.
• Group 6 Application: Delivery Operator, Recipient (basic-phone rural user), 10-member Group 6 Team, Module Lecturer/Examiner, Technical Helper (robotics student), Hardware Kit Supplier, and future Service Administrator & Mobile Network/USSD Gateway Provider.

**Final Answer:** Proposal = scoped plan & charter; Prototype = early risk-reducing model (rover + Egrocca UI + sims); Trademark = registered brand identity ('Egrocca'); Stakeholder = anyone impacted/influencing requirements.

> **Exam Tip:** Every SCS 2214 concept question carries half its marks for theory and HALF for concrete Group 6 grounding — never stop at textbook definitions!

---

## Q02 — [2025 Main • Q2a] Core Concepts & IP (10 Marks)

**Prompt:**

Contrast the following pairs using clear criteria AND give concrete examples from Group 6's autonomous delivery robot project:
(a) Patent vs Copyright [5]
(b) Mobile App vs Web App [5]

| Criterion | Patent / Mobile App | Copyright / Web App | Group 6 Grounding |
| --- | --- | --- | --- |
| IP Protection | Patent: novel technical device/process (20 yrs, paid) | Copyright: fixed code/docs (automatic, free) | Patent: OTP lock method | Copyright: C++/Python/Report |
| App Architecture | Mobile: installed per OS, needs smartphone | Web: browser URL, 1 codebase, instant update | No recipient mobile app (basic phones!) | Egrocca = Web App |

### Step 1 — (a) Patent vs Copyright [5]
• What it protects: Patent protects a novel, inventive, industrially applicable technical invention (device/process); Copyright protects the original fixed expression of an idea (code, text, diagrams) — NOT the idea itself.
• Acquisition & Cost: Patent requires formal examination, fees, and time (~20-year term); Copyright arises automatically and free upon creation (author's life + statutory years).
• Group 6 Examples: Patent → a novel OTP-triggered robotic cargo-unlocking mechanism (if inventive); Copyright → our Arduino C++ firmware, Python OTP reference code, Egrocca dashboard files, UML diagrams, and final report.

### Step 2 — (b) Mobile App vs Web App [5]
• Deployment & Platform: Mobile apps are installed from an app store per OS (Android/iOS) with direct hardware/offline access; Web apps run via URL in any browser with instant server-side updates and one codebase.
• Group 6 Justification: We intentionally did NOT require a recipient Mobile App because target rural recipients may only own basic feature phones without smartphones or mobile data (so recipients receive a text-message/USSD OTP + use the physical keypad). Meanwhile, the Operator Dashboard IS a browser-based Web App (HTML/CSS/JS) for easy cross-device access.

**Final Answer:** Patent = examined technical invention (20 yrs, paid); Copyright = automatic code/report expression. Web App = browser operator dashboard (Egrocca); Mobile App avoided for recipients so basic-phone users stay included via USSD/SMS.

> **Exam Tip:** Always present contrasts in a crisp comparison table on the exam paper — it lets examiners award every single criterion mark in seconds!

---

## Q03 — [2025 Q6 + 2024 Q1] Core Concepts & IP (20 Marks)

**Prompt:**

Discuss (a) why a Computer Science group project must follow structured SDLC stages with documentation at every stage, AND (b) how Group 6 handled Research Method (DSR), Iterative/Incremental SDLC, and CASE tools. [20]

| SDLC Stage | Standard Documentation | Group 6 Concrete Artefact |
| --- | --- | --- |
| Planning / Proposal | Proposal, Charter, Feasibility, WBS, Gantt | Project Charter (App. E), Feasibility (§4.7), WP1–WP10, 5-wk Gantt |
| Requirements | SRS, Stakeholder Analysis, Use Cases | Tables 4.1–4.5 (Functional/Non-Functional & Use Cases) |
| Design | Context, Architecture, UML, ER, Wiring, Wireframes | Figs 4.1–4.8, 7-Entity ER, Pinout Table, Egrocca Wireframes |
| Implementation | Commented code, build/pin records | Arduino C++ (App. L), Python OTP ref, HTML/CSS/JS dashboard |
| Testing | Test plan, test cases, issue log | 41 tests (UT, OA, WEB, IT, OTP) + Challenge/Action log (Tbl 5.13) |
| Handover & Eval | User/safety guides, evaluation, future work | Appendix B guides, Honest Implemented vs Proposed evaluation |

### Step 1 — Why Structured Stages Matter (With Group 6 Examples)
1. Manage Complexity: Split into 15 workflow steps & 10 work packages (WP1–WP10).
2. Reduce Risk & Cost Early: Prototyping in ROS 2/Gazebo/Node-RED/XOD caught design flaws before wiring hardware.
3. Build the Right System & Control Schedule: Stakeholder requirements drove the 5-week Gantt chart.
4. Enable Parallel Teamwork & Staged Verification: 10 roles worked concurrently; unit tests preceded integration tests.

### Step 2 — Why Documentation Is Mandatory at Every Stage
• Shared understanding (wiring diagrams, pin tables, UML), Traceability (Requirements Traceability Matrix — Appendix G), Evidence & Accountability (test sheets, issue log, meeting minutes), Maintainability & Continuity (Appendix B operator/recipient & safety guides), and Legal/Ethical compliance (citations, privacy rules).

### Step 3 — Group 6's Research Method (DSR) & Iterative SDLC + CASE Tools
• Research Method: Design Science Research (Hevner et al., 2004) — build & rigorously evaluate a technological artefact (the rover), backed by gap analysis against Starship Technologies, Amazon Scout, and Kiwibot, plus TOTP (RFC 6238).
• SDLC Model: Iterative & Incremental — hardware + embedded C++ + UI + security were built and tested incrementally (motors → sensor → avoidance → keypad → dashboard), feeding test failures back into design (e.g., tuning 25 cm threshold, fixing reversed motor wiring).
• CASE Tools: Upper CASE = ROS 2, Gazebo, Node-RED, XOD, diagramming tools; Lower CASE = Arduino IDE, Serial Monitor (9600 baud), HTML/CSS/JS, test utilities.

**Final Answer:** Stages control complexity, risk, schedule, and verification; documentation ensures traceability, accountability, and maintenance. Group 6 combined Design Science Research (Hevner 2004) with Iterative/Incremental SDLC and Upper/Lower CASE tools.

> **Exam Tip:** This single master card answers BOTH 2025 Q6 (Stages & Docs) AND 2024 Q1(b)-(c) (Research Method & SDLC) — memorize the 7-stage table and Upper vs Lower CASE split!

---

## Q04 — [2023 Sp Q1 + 2024 Sp Q1] Team & Governance (25 Marks)

**Prompt:**

Describe how ALL FIVE core group project management processes were handled in Group 6 (SHOPPING):
(a) Team Selection [5]   (b) Responsibility Delegation [5]   (c) Contract Specification [5]
(d) Cost Estimation [5]   (e) Resource Allocation [5]

### Step 1 — (a) Team Selection [5]
• Identified required technical skill areas (coordination, software design, hardware/systems, networking, embedded/web programming, testing, database, simulation/AI, security) and matched our 10 Group 6 members to dedicated roles (Table 3.3), supplemented by external assembly help from a robotics student and lecturer guidance.

### Step 2 — (b) Responsibility Delegation [5]
• Decomposed work into 10 Work Packages (WP1 Problem/Research → WP10 Documentation, Table 3.2) and assigned clear role owners (Table 3.4) with verifiable evidence (code, wiring photos, wireframes, test sheets). Parallel modules (robot, dashboard, network) ran concurrently while all 10 members signed the group accountability declaration.

### Step 3 — (c) Contract Specification [5]
• Captured via our Project Charter (Appendix E) + Module Requirements: fixed Purpose (low-cost secure autonomous delivery rover), Scope & Deliverables (rover, 25 cm avoidance, keypad validation, OTP workflow design, dashboard prototype, simulations), Explicit Exclusions (live USSD gateway, outdoor navigation, commercial localisation), 5-Week Timeline, and Acceptance Criteria (Tables 4.2, 4.3, 3.1 + RTM Appendix G).

### Step 4 — (d) Cost Estimation [5]
• Hardware bought as one single kit for USD 70 (reported as one total figure). Software/prototyping tools (Arduino IDE, ROS 2, Gazebo, Node-RED, XOD, web stack) cost USD 0 (open-source); student labour not costed. Explicitly listed non-incurred future deployment costs (hosting, SIM/USSD charges, physical lock actuator & driver, maintenance).

### Step 5 — (e) Resource Allocation [5]
• People: 10 roles mapped to WP1–WP10 + robotics helper | Time: 5-week overlapping Gantt (Design/Sim/Hardware Wk 2–3, Firmware Wk 3–4, Integration/Testing/Report Wk 4–5) | Hardware: 1 shared $70 kit with documented pinout so any member could work | Tools: Arduino IDE, Serial Monitor, ROS 2/Gazebo/Node-RED/XOD, HTML/CSS/JS | Space & Safety: Clear level indoor test floor, charged battery, manual power-off switch (Table 5.5).

**Final Answer:** All 5 processes anchored cleanly in Group 6: 10-role skill matching; WP1–WP10 delegation + signed declaration; Project Charter contract + exclusions; USD 70 kit + $0 tools; overlapping 5-week resource allocation prioritizing local robot functions first.

> **Exam Tip:** This EXACT 25-mark 5-part question appeared in BOTH Special Exam 2023 Q1 AND Special Exam July 2024 Q1 — high repeat probability!

---

## Q05 — [Main Q1 + 2024 Q3a] Team & Governance (20 Marks)

**Prompt:**

Explain the roles and concrete deliverables of ALL TEN specialist positions in a Computer Science software project, mapping each directly to the actual Group 6 (SHOPPING) member and artefact. [20]

| Role | Group 6 Member | Key Deliverable / Evidence |
| --- | --- | --- |
| Project Manager | Reuben Mugwamba | Project Charter, WBS (WP1–10), 5-wk Gantt, meetings |
| Software Engineer | Melissa Sthandiwe Dube | Delivery workflow, requirements, dashboard design |
| Systems Engineer | Siyabonga Pride Khumalo | System architecture, wiring diagram, chassis assembly |
| Network Engineer | Daphne Ncube | USSD/SMS OTP workflow & GSM/backend spec |
| Programmer 1 | Lisa Tshenamo | Arduino C++ motors, HC-SR04 & obstacle avoidance |
| Programmer 2 | Mphathisi Ndlovu | Keypad, OTP validation, lock logic & Egrocca dashboard |
| Test Programmer | Hopewell Z Ndlovu | 41 test cases (UT/OA/WEB/IT/OTP) & issue log |
| Database Admin | Madyauta Isaac | 7-entity relational schema & ER diagram (hashed OTPs) |
| AI / ML Engineer | Vongai Mukwakwami | ROS 2/Gazebo/Node-RED/XOD sims (built rover = rule-based) |
| Chief Security Officer | Prince Mubayi | OTP expiry, lockout, HMAC-SHA256 & privacy rules |

### Step 1 — Leadership, Architecture & Networking (Roles 1–4)
1. Project Manager — Reuben Mugwamba: Plans, schedules, coordinates meetings/milestones, manages risks; delivered Project Plan, WBS (WP1–WP10), 5-week Gantt, consolidated report.
2. Software Engineer — Melissa Sthandiwe Dube: Analyses requirements, defines software architecture/workflow, ensures quality; designed delivery workflow & Egrocca operator dashboard pages.
3. Systems Engineer — Siyabonga Pride Khumalo: Integrates hardware, software, power & interfaces end-to-end; produced system architecture, wiring diagram, pin record, supervised rover assembly (IT-01).
4. Network Engineer — Daphne Ncube: Designs secure/reliable comms links; designed USSD/SMS OTP sequence, GSM/gateway interface & dashboard-to-robot link requirements.

### Step 2 — Implementation & Quality Assurance (Roles 5–7)
5. Programmer 1 (Embedded) — Lisa Tshenamo: Builds core robot control firmware; wrote Arduino C++ motor control (L298N), HC-SR04 distance sensing & 25 cm obstacle avoidance (OA-01..OA-07 passed).
6. Programmer 2 (Embedded + Front-End) — Mphathisi Ndlovu: Builds access control & user-facing UI; developed keypad scanning, 6-digit OTP validation (`verifyOtp`), lock-control logic (`LOCK_PIN=4`), and the HTML/CSS/JS Egrocca operator dashboard prototype (WEB-01, WEB-04, WEB-05).
7. Test Programmer — Hopewell Z Ndlovu: Designs/runs test cases & tracks defects; authored 41 tests (12 UT, 7 OA, 8 WEB, 8 IT, 6 OTP) and maintained the challenge/issue log.

### Step 3 — Data, Simulation/AI & Security (Roles 8–10)
8. Database Administrator — Madyauta Isaac: Designs/secures data stores; built 7-entity relational schema & ER diagram with hashed passwords and OTP digests (proposed backend).
9. AI / ML Engineer — Vongai Mukwakwami: Prepares/evaluates learning models; supported ROS 2, Gazebo, Node-RED & XOD prototyping/navigation study (honest note: built rover uses deterministic 25 cm rule logic, not a trained ML model).
10. Chief Security Officer — Prince Mubayi: Sets security/privacy policy; specified unique 6-digit OTPs, 10-min expiry, single use, attempt counter & lockout, HMAC-SHA256 digests, no OTPs in logs, HTTPS.

**Final Answer:** Memorize all 10 Group 6 members + role definitions + concrete artefacts (note: Phase 1 Main Q1 also asks Front-end vs Back-end Programmer — Egrocca HTML/CSS/JS UI vs Python HMAC-SHA256 OTP reference service!).

> **Exam Tip:** If the exam lists 'Front-end Programmer' and 'Back-end Programmer' (like Phase 1 Main Q1), map Front-end to the Egrocca browser dashboard and Back-end to the Python `secrets`/HMAC-SHA256 OTP reference service!

---

## Q06 — [2025 Q2b + 2024 Q3b] Team & Governance (15 Marks)

**Prompt:**

Identify ALL internal and external stakeholders involved in Group 6's autonomous delivery robot project, explaining each stakeholder's involvement, concrete role, and primary need/expectation. [15]

### Step 1 — Primary End-Users (Operator & Recipient)
1. Delivery Operator: Logs into the Egrocca web dashboard, creates delivery requests, picks destination, prepares/charges/loads the rover, dispatches it, monitors status, and handles faults. Need: simple workflow & clear status.
2. Recipient (Rural Basic-Phone User): Receives 6-digit OTP via SMS/USSD on a basic mobile phone, enters code on rover keypad, collects parcel. Need: secure handover without needing a smartphone or mobile data.

### Step 2 — Delivery & Academic Stakeholders
3. Group 6 Project Team (10 Members): Designs, builds, tests, and documents hardware & software. Need: working, honest, affordable prototype within 5 weeks.
4. Module Lecturer / Examiner: Sets SCS 2214 requirements, gives academic guidance, evaluates deliverables.
5. Technical Helper (Robotics Major Student): Assisted physically with electronic assembly & hardware troubleshooting.
6. Hardware Kit Supplier: Supplied the USD 70 rover kit.

### Step 3 — Deployment & Community Stakeholders (Future Scope)
7. Service Administrator / Local Delivery Organisation (Future): Manages accounts, delivery records, USSD service, and maintenance.
8. Mobile Network / USSD Gateway Provider (Future): Supplies cellular network & registered USSD/SMS gateway for live OTP delivery.
9. Rural Communities (Intended Beneficiaries): Benefit from affordable, accessible small-parcel delivery and give field-trial feedback.

**Final Answer:** 9 stakeholders spanning primary users (Operator, Basic-Phone Recipient), delivery/academic actors (Team, Lecturer, Robotics Helper, Supplier), and deployment ecosystem (Service Admin, MNO/USSD Provider, Rural Community).

> **Exam Tip:** Explicitly tag Service Admin and Mobile Network Provider as '(Future Deployment)' — examiners love honest scope boundaries!

---

## Q07 — [All 4 Exams • Q2] Personal Role & Build (25 Marks)

**Prompt:**

Outline YOUR personal contributions in Group 6's autonomous delivery robot project (Mphathisi Ndlovu — Programmer 2), explicitly covering: Tasks, Duties & Responsibilities, Tools Used, Tangible Outcomes, Communication, Accountability, Challenges Solved, and Reflection. [25]

### Step 1 — Personal Identification & Role Tasks (First-Person Script)
"I am Mphathisi Ndlovu (Programmer 2) in Group 6 (SHOPPING), which built an Arduino-Based Autonomous Delivery Robot (Egrocca) over five weeks. My assigned work packages covered access-control firmware and the operator web interface:
• Embedded Access Control (C++, Arduino IDE, Serial Monitor 9600 baud): Implemented keypad key-press scanning, 6-digit OTP collection, `verifyOtp(enteredCode, expectedCode)` validation, failed-attempt counting with keypad lockout, clear status messages ('Enter delivery code', 'Access code accepted', 'Access code rejected', 'Keypad locked'), and lock-control output (`LOCK_PIN = 4`, defaulting LOW/locked).
• Operator Dashboard Prototype (HTML, CSS, JavaScript): Built the browser-based 'Egrocca – Delivery Management' front-end featuring the dark sidebar navigation, 4 KPI status cards, recent deliveries table, 5-stage robot progress timeline, and the Create Delivery form with required-field validation."

### Step 2 — Tangible Verified Outcomes & Shared Team Contributions
• Verified Outcomes: Keypad entry and 6-digit validation passed unit/access tests (`UT-07` to `UT-09`), correctly accepting valid codes and rejecting wrong ones; the Egrocca dashboard passed `WEB-01`, `WEB-04`, and `WEB-05` (required-field validation and session delivery creation).
• Honest Scope Limits: The physical lock actuator/driver circuit is not yet connected to `LOCK_PIN = 4`, and the dashboard runs locally with demonstration data (no live backend/USSD gateway yet).
• Shared Contributions: Attended planning meetings, helped assemble/troubleshoot the USD 70 rover with the robotics helper, participated in class demos, co-authored/reviewed the report, and prepared the demo video.

### Step 3 — Communication, Accountability & Challenges Solved
• Communication: Coordinated via PM Reuben Mugwamba's meeting logs, WBS/5-week Gantt, shared wiring/pin records (`LOCK_PIN=4`, etc.), and lecturer/robotics-helper consultations.
• Accountability: Tracked through verifiable artefacts (code listings, screenshots, test sheets), signed the 10-member group integrity declaration, and strictly separated implemented hardware results from simulated/proposed features.
• Challenges Solved: Fixed missed keypad presses by verifying pin mapping and testing every single key individually; resolved motor/sensor integration faults by staging unit tests before integration.
• Reflection: Modular separation let our 10-person team build hardware, firmware, and UI in parallel within 5 weeks; next steps are wiring the physical lock driver, connecting a live backend + GSM/USSD gateway, and running outdoor trials.

**Final Answer:** First-person Programmer 2 (Mphathisi Ndlovu) defense: keypad/OTP validation & LOCK_PIN=4 C++ logic (UT-07..09) + Egrocca HTML/CSS/JS dashboard (WEB-01/04/05), backed by clear communication, signed accountability, and honest prototype boundaries.

> **Exam Tip:** This question appeared in EVERY SINGLE past exam (Phase 1 Q2b, 2023 Sp Q2, 2024 Main Q2, July 2024 Sp Q2)! Memorize your exact first-person Programmer 2 script cold!

---

## Q08 — [Main Q2a + 2024 Q6] Personal Role & Build (20 Marks)

**Prompt:**

Describe BOTH the Software Implementation AND Hardware Implementation of Group 6's autonomous delivery robot, including component assembly, exact pin connections, module status, testing, and challenges solved. [20]

| Subsystem | Exact Status in Prototype | Verification / Limit |
| --- | --- | --- |
| Arduino Motors & L298N | Implemented on physical rover | IT-01 passed (fwd 160, right 150/450ms) |
| HC-SR04 Obstacle Avoidance | Implemented on physical rover | OA-01..OA-07 passed (≤25 cm stop/scan/turn) |
| Keypad & OTP Validation | Implemented in firmware | UT-07..UT-09 passed; physical lock unconnected |
| Egrocca Web Dashboard | Front-end prototype (sample data) | WEB-01/04/05 passed; no live backend |
| Python OTP & USSD/GSM | Reference code / workflow design | OTP-01..06 pending live GSM/USSD gateway |

### Step 1 — Software Implementation (4 Parts)
1. Arduino C++ Firmware (Arduino IDE, 9600 baud Serial Monitor): State-driven loop (`MOVING`, `WAITING_FOR_RECIPIENT`, `RETURNING`) with modular functions — Motor Control (L298N `IN1–IN4`, PWM `ENA/ENB`, forward=160, right turn=150 for 450 ms), Ultrasonic Detection (10 µs pulse, 30,000 µs timeout, `duration/58`, stop ≤ 25 cm), Obstacle Avoidance (stop → scan → turn clear / stay stopped), and Keypad/Lock (`verifyOtp` 6-digit check, attempt counter, `LOCK_PIN=4`).
2. Python OTP Reference Service: Generates 6-digit OTP via `secrets`, stores only HMAC-SHA256 digest, enforces 10-minute expiry & single use.
3. Egrocca Operator Dashboard (HTML/CSS/JS): Browser front-end prototype with overview, sample robot status, delivery table, and validated Create Delivery form (session-only, no backend).
4. Prototyping Artefacts: ROS 2, Gazebo, Node-RED, and XOD (design/simulation exploration — NOT the Arduino runtime).

### Step 2 — Hardware Implementation ($70 Kit, Assembly & Pinout)
• Components ($70 single kit): Arduino Uno (controller), L298N motor driver (supplies motor current Arduino pins cannot), DC motors + chassis + wheels, HC-SR04 ultrasonic sensor (front-facing), Recipient Keypad (accessible without opening cargo), Cargo Lock Actuator (unconnected), Battery & regulator (separate motor/logic supply with common ground).
• Exact Pinout: Left Motor Ch A (`ENA=5, IN1=8, IN2=9`) | Right Motor Ch B (`ENB=6, IN3=10, IN4=11`) | HC-SR04 (`TRIG=12, ECHO=13`) | Cargo Lock (`LOCK_PIN=4`).
• Staged Assembly & Testing: Built chassis → motors → L298N → Arduino → sensor → keypad; checked polarity & loose wires; tested left motor, right motor, both motors, sensor, then combined avoidance (`OA-01..OA-07`, `IT-01..IT-03`).

### Step 3 — Implementation Challenges & Corrective Actions (Table 5.13)
• Wrong direction → checked motor wiring & tested each motor individually.
• Stopping too late → measured stopping distance & calibrated 25 cm threshold.
• Unstable ultrasonic readings → mechanically secured sensor, repeated readings, planned timeout-as-fault fix.
• Missed key presses → verified pin mapping & tested every key.
• Lock not actuating / USSD unreachable → documented need for dedicated actuator driver/supply and GSM/network gateway.

**Final Answer:** 4 software layers (Arduino C++, Python HMAC OTP ref, Egrocca HTML/CSS/JS UI, ROS 2/Gazebo/XOD sims) + $70 hardware kit (Uno, L298N, HC-SR04, keypad; exact pins 4–13). Motors, avoidance & keypad work on hardware; lock, backend & USSD remain proposed.

> **Exam Tip:** Writing out the exact pin numbers (`ENA=5, IN1=8, IN2=9, ENB=6, IN3=10, IN4=11, TRIG=12, ECHO=13, LOCK=4`) and exact test IDs (`OA-01..07`, `UT-07..09`) immediately proves genuine hands-on implementation!

---

## Q09 — [2024 Sp • Q4] Personal Role & Build (25 Marks)

**Prompt:**

(a) Use a clear flowchart to describe the most important function developed in Group 6's project (Obstacle Detection & Avoidance) and explain every decision branch. [10]
(b) Provide clean, fully commented Arduino C++ code snippets implementing the pins, ultrasonic reading, motor control, main avoidance loop, and `verifyOtp()` check (Appendix L). [15]

### Step 1 — (a) Obstacle Detection & Avoidance Flowchart [10]
Why Most Important: Enables safe autonomous navigation locally on the Arduino Uno even with zero network/dashboard connectivity.
Flowchart (Figure 4.5 — 3 Decisions):
  [Start / MOVING] → [Trigger HC-SR04 (10 µs) & Measure Distance]
       │
       ▼
  <Decision 1: Invalid / No-Echo Reading?> ──YES──▶ [Safe Stop & Retry / Fault]
       │ NO
       ▼
  <Decision 2: Distance <= 25 cm?> ──NO──▶ [Move Forward (speed 160)] ──┐
       │ YES                                                            │
       ▼                                                                │
  [Stop Motors Immediately & Scan Left/Right Clearance]                 │
       │                                                                │
       ▼                                                                │
  <Decision 3: Clear Direction Found?> ──YES──▶ [Turn Toward Clear Dir] ┘
       │ NO
       ▼
  [Remain Safely Stopped / Request Assistance]

### Step 2 — (b1) Pin Definitions & Ultrasonic Sensor Reading (C++) [7]
// L298N motor driver pins: Ch A = left, Ch B = right
const int ENA = 5, IN1 = 8, IN2 = 9;
const int ENB = 6, IN3 = 10, IN4 = 11;
const int TRIG_PIN = 12, ECHO_PIN = 13; // HC-SR04 ultrasonic sensor
const int LOCK_PIN = 4;                 // Cargo-lock driver output
const int OBSTACLE_LIMIT_CM = 25;       // Safety stop threshold

long readDistanceCm() {
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10); // 10 us pulse
  digitalWrite(TRIG_PIN, LOW);
  long duration = pulseIn(ECHO_PIN, HIGH, 30000);      // 30 ms timeout
  if (duration == 0) return 999; // Improvement: treat timeout as fault!
  return duration / 58;          // Convert echo time to cm
}

### Step 3 — (b2) Motor Control, Main Avoidance Loop & Keypad OTP Check [8]
void stopMotors() { analogWrite(ENA, 0); analogWrite(ENB, 0); }

void moveForward(int spd) {
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
  analogWrite(ENA, spd); analogWrite(ENB, spd);
}

void turnRight() {
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);  // left fwd
  digitalWrite(IN3, LOW);  digitalWrite(IN4, HIGH); // right rev
  analogWrite(ENA, 150); analogWrite(ENB, 150);
  delay(450); stopMotors();
}

void loop() {
  long d = readDistanceCm();
  if (d <= OBSTACLE_LIMIT_CM) { stopMotors(); delay(150); turnRight(); }
  else { moveForward(160); }
}

// Keypad OTP validation (only activates LOCK_PIN on exact 6-digit match)
bool verifyOtp(const String& entered, const String& expected) {
  return entered.length() == 6 && entered == expected;
}

**Final Answer:** Obstacle Avoidance runs 100% locally on Arduino Uno (HC-SR04 10 µs pulse → duration/58 → ≤25 cm stop → scan/turnRight 150/450ms → else moveForward 160), paired with `verifyOtp` for 6-digit cargo security.

> **Exam Tip:** Always point out the honest engineering improvement in your code comments: `if (duration == 0) return 999` currently treats no-echo as clear, and the report recommends treating it as a safe-stop fault!

---

## Q10 — [Phase 1 Main • Q4] Architecture & UML (20 Marks)

**Prompt:**

Sketch and fully label TWO essential Analysis & Design diagrams from Group 6's project (Context Diagram Figure 4.1 & Obstacle-Avoidance Flowchart Figure 4.5). For EACH, explain its role in development AND the specific technical decision it guided. [20]

### Step 1 — Diagram 1: Context Diagram (Figure 4.1 — 1 Process, 4 External Entities)
  [Operator] ──(Delivery Request)──▶ ┌──────────────────────────────┐ ◀──(Dispatch + OTP)── [Backend Service]
             ◀──(Delivery Status)─── │     0: AUTONOMOUS DELIVERY   │ ───(Robot Status)──▶
                                     │            SYSTEM            │
  [Recipient] ──(Keypad OTP Entry)─▶ │ (Robot, Keypad & Dashboard)  │ ───(SMS/USSD OTP)──▶ [Mobile Network /
              ◀─(Granted / Denied)── └──────────────────────────────┘                      USSD-SMS Service]
• Development Role: Fixed the system boundary and every cross-boundary data flow upfront, feeding directly into Level-0 processes (P1 Manage Delivery, P2 Operate Robot, P3 Authenticate Recipient, P4 Update Delivery) so all 10 roles worked against clean interfaces.

### Step 2 — Technical Decision Guided by Context Diagram
• Local Autonomy & Basic-Phone Accessibility: Because the Context Diagram isolated the Mobile Network, Backend, and Dashboard as EXTERNAL services that may drop out in rural areas, Group 6 kept obstacle avoidance AND OTP verification LOCAL on the Arduino (pre-provisioning the expected OTP before arrival) and sent the OTP via SMS/USSD rather than requiring a smartphone app.

### Step 3 — Diagram 2: Obstacle-Avoidance Flowchart (Figure 4.5) & Technical Decisions
• Flowchart Role: Enumerated every branch (invalid reading, clear path, obstacle with clear turn, obstacle boxed-in), directly shaping modular C++ functions and obstacle test cases OA-01 to OA-07.
• Three Technical Decisions Guided:
  1. Stop-First-Then-Scan: Always stop at ≤ 25 cm (`OBSTACLE_LIMIT_CM`) BEFORE turning to prevent collisions.
  2. Never Force a Path: Remain safely stopped (with bounded scan retries) if all directions are blocked.
  3. Treat No-Echo as Unsafe: Flagged the current 30,000 µs timeout returning `999` for upgrade to a fail-safe stop.

**Final Answer:** Context Diagram fixed system boundary & guided local Arduino autonomy + SMS/USSD basic-phone access; Obstacle Flowchart shaped firmware modularity, OA-01..07 tests, stop-before-scan at 25 cm, and safe-stop error handling.

> **Exam Tip:** Always link EACH diagram explicitly to a concrete technical decision — Phase 1 Main Q4 awards heavy marks for 'how it guided a specific technical decision'!

---

## Q11 — [2023 Sp Q3 + 2025 Q4] Architecture & UML (25 Marks)

**Prompt:**

Sketch and explain the behavioural UML models developed for Group 6's autonomous delivery robot:
(a) Use Case Diagram (4 actors, 10 use cases) [8]
(b) Sequence Diagram (end-to-end delivery & OTP) [9]
(c) Activity Diagram & Robot State Machine [8]

### Step 1 — (a) Use Case Diagram (Table 4.5) [8]
Actors: Operator, Recipient, Mobile Network / USSD Service, Autonomous Robot.
• Operator → `Create Delivery`, `Dispatch Robot`, `Monitor Delivery Status`.
• Recipient → `Obtain OTP` (supported by Mobile Network/USSD — proposed), `Unlock Cargo` (`<<include>> Validate OTP`).
• Robot → `Navigate to Destination` (`<<include>> Detect & Avoid Obstacles`), `Complete Delivery` (`<<include>> Return to Start`).

### Step 2 — (b) Sequence Diagram (5 Lifelines, 13 Messages — Figs 4.6 / §4.3.7) [9]
Lifelines: Operator → Dashboard → Backend/OTP Service → Mobile Network/Recipient → Robot.
1–3 (Front-End / Proposed Backend): Operator enters delivery → Dashboard validates fields → Backend saves Delivery & generates 6-digit OTP (10-min expiry, HMAC-SHA256 hash).
4–6 (Proposed Network): Backend sends SMS OTP via Mobile Network to Recipient's basic phone AND provisions expected OTP + dispatch command to Robot BEFORE arrival.
7–13 (Local Robot): Robot travels & avoids obstacles → arrives → Recipient enters OTP on keypad → Robot runs `verifyOtp()` locally → Valid: activates `LOCK_PIN` + 'Access code accepted' + returns to start; Invalid: 'Access code rejected' + increments fail counter → lockout.

### Step 3 — (c) Activity Flow & Robot State Diagram [8]
• Activity Flow (Fig 4.2): Create Delivery → Generate/Send OTP → Dispatch → Navigate & Check Distance (≤25 cm loop) → Arrive → Enter Keypad OTP → Decision [Valid?] → Yes: Unlock & Return | No: Deny & Lockout.
• Robot State Machine: `IDLE` —(dispatch)→ `MOVING` ⇄ (d ≤ 25 cm / clear path) `AVOIDING` —(arrived)→ `WAITING_FOR_RECIPIENT` —(valid OTP / unlock)→ `RETURNING` → `IDLE` (wrong OTP retries → `KEYPAD_LOCKED`).

**Final Answer:** Use Case (4 actors, 10 cases), Sequence (5 lifelines, solid implemented vs dashed proposed messages), Activity & State Machine (IDLE → MOVING ⇄ AVOIDING → WAITING_FOR_RECIPIENT → RETURNING).

> **Exam Tip:** In Sequence & Use Case sketches, mark network/backend links as DASHED (proposed) and local Arduino/dashboard steps as SOLID (implemented) — that distinction shines in marking!

---

## Q12 — [2023 Sp Q3 + 2025 Q4] Architecture & UML (25 Marks)

**Prompt:**

Sketch and explain the structural & interaction UML models for Group 6's delivery robot:
(a) Class Diagram (Backend Domain + Firmware Classes) [9]
(b) Collaboration / Communication Diagram (Keypad Cargo Handover) [8]
(c) Deployment Diagram (5 Physical/Logical Nodes) [8]

### Step 1 — (a) Class Diagram (10 Core Classes) [9]
• Upper Domain Layer (Proposed Backend — §4.5): `Operator` (1..*) ── creates ── `Delivery` (*..1) ── `Recipient` & `Destination`; `Delivery` (1..*) ── `OTPRecord` & `AccessEvent`; `Robot` (1..*) ── `RobotStatus`.
• Lower Embedded Layer (Implemented Firmware): `RobotController` (`OBSTACLE_LIMIT_CM=25`, `state`) ◆── composed of:
  – `MotorDriver` (`ENA=5, IN1=8, IN2=9, ENB=6, IN3=10, IN4=11`; `moveForward()`, `turnRight()`, `stopMotors()`)
  – `UltrasonicSensor` (`TRIG=12, ECHO=13`; `readDistanceCm()`)
  – `Keypad` (`readCode()`) and `CargoLock` (`LOCK_PIN=4`; `unlock()`, `lock()`).

### Step 2 — (b) Collaboration (Communication) Diagram — Cargo Unlock (5 Objects, 6 Numbered Messages) [8]
Objects: `:Recipient` — `:Keypad` — `:RobotController` — `:CargoLock` — `:Display/SerialMonitor`.
1: `enter6DigitCode()` (:Recipient → :Keypad)
2: `submitCode(code)` (:Keypad → :RobotController)
3: `verifyOtp(code, expected)` (self-call on :RobotController)
4: `[valid] activateLockPin()` (:RobotController → :CargoLock — pin defined, actuator pending)
5: `showStatus('Access code accepted' / 'rejected' / 'Keypad locked')` (:RobotController → :Display)
6: `feedbackMessage` (:Display → :Recipient).

### Step 3 — (c) Deployment Diagram (5 Nodes) [8]
1. `<<device>> Arduino Uno Rover` (Implemented): hosts `delivery_firmware.ino`, wired via GPIO/PWM to L298N+Motors, HC-SR04, Keypad, Lock Driver.
2. `<<device>> Operator PC / Browser` (Prototype): hosts Egrocca HTML/CSS/JS dashboard.
3. `<<server>> Backend & Database Server` (Proposed): hosts API, 7-table DB, Python OTP service (HTTPS).
4. `<<network>> Mobile Network / USSD-SMS Gateway` (Proposed): delivers SMS OTP.
5. `<<device>> Recipient Basic Phone` (End-User): receives SMS OTP (no internet/app needed).

**Final Answer:** Class Diagram bridges 7 backend entities + 5 firmware classes; Collaboration Diagram numbers 6 local keypad-unlock messages; Deployment Diagram maps 5 nodes proving handover works offline on Node 1.

> **Exam Tip:** Remember the key UML difference: Sequence Diagrams emphasize TIME order top-to-bottom; Collaboration Diagrams emphasize OBJECT LINKS with numbered messages (1..6)!

---

## Q13 — [2024 Sp • Q3b-c] Architecture & UML (15 Marks)

**Prompt:**

Illustrate and explain (a) the 3-Layer System Architecture and (b) ALL SEVEN relational Data Stores (entities, key fields, security controls, and ER relationships) in Group 6's documentation. [15]

| Entity (Table) | Core Fields | Purpose |
| --- | --- | --- |
| Operator | operator_id, username, password_hash, role | Authorised dashboard users |
| Recipient | recipient_id, name, phone_number | Parcel recipient & SMS target |
| Destination | destination_id, destination_name, description | Configured delivery points |
| Delivery | delivery_id, recipient_id, destination_id, item_description, status, created_at | Tracks delivery lifecycle |
| OTPRecord | otp_id, delivery_id, code_hash, expiry_time, used_at, failed_attempts | Hashed single-use OTP state |
| RobotStatus | status_id, robot_id, state, recorded_at, details | Rover telemetry & readiness |
| AccessEvent | event_id, delivery_id, event_type, event_time, result | Audit trail of unlock attempts |

### Step 1 — (a) Three-Layer High-Level System Architecture [6]
• Layer 1 — Operator Layer: Browser-based Egrocca web dashboard (HTML/CSS/JS) for delivery creation and monitoring.
• Layer 2 — Service Layer (Proposed): Backend REST API, 7-entity relational database, and Python OTP/USSD service bridged to the Mobile Network.
• Layer 3 — Physical Robot Layer (Implemented Core): Arduino Uno running local reactive control over HC-SR04 sensor, L298N + DC motors, keypad, and `LOCK_PIN=4`.
• Architectural Strength: Keeping sensing, stopping, and OTP checking in Layer 3 guarantees safety and handover even if Layer 2 connectivity drops.

### Step 2 — (b) Seven Relational Data Stores (Table 4.8 & ER Diagram) [9]
Key Relationships: `Operator` 1:N `Delivery`; `Recipient` 1:N `Delivery`; `Destination` 1:N `Delivery`; `Delivery` 1:N `OTPRecord` & `AccessEvent`; `Robot` 1:N `RobotStatus`.
Security Controls: `Operator.password_hash` and `OTPRecord.code_hash` store ONLY cryptographic hashes (HMAC-SHA256) — plaintext OTPs are NEVER persisted in DB tables, logs, or dashboards. (Prototype note: currently session-only in browser + in-memory Python reference.)

**Final Answer:** 3-layer decoupled architecture (Operator UI → Proposed Service/DB/USSD → Autonomous Arduino Rover) + 7 hashed/auditable relational tables ensuring zero plaintext credentials or OTPs.

> **Exam Tip:** Memorize the 7 entity names cleanly as two groups: Core Delivery (Operator, Recipient, Destination, Delivery) + Security/Telemetry (OTPRecord, AccessEvent, RobotStatus)!

---

## Q14 — [2024 Main Q4 + 2024 Sp Q3a] Architecture & UML (20 Marks)

**Prompt:**

Sketch and describe ALL Graphical User Interfaces and recipient interfaces developed for Group 6's project (Egrocca Operator Dashboard + Robot Keypad), explaining the UI design principles applied. [20]

### Step 1 — Screen 1: Egrocca Dashboard Overview (Implemented Prototype)
• Layout: Dark left navigation sidebar (`Overview`, `Create delivery`, `Active deliveries`, `Delivery history`, `Destinations`, `Settings`) + main workspace.
• Top KPI Row (4 Cards): Robot Status (`Ready/Available`), Active Deliveries, Pending Requests, Completed Today.
• Main Panels: `Recent Deliveries` table (ID, Recipient, Destination, Status badge + `+ New delivery` CTA) AND `Robot Monitor` panel with progress bar + 5-stage timeline (`Request accepted → Robot dispatched → Travelling → Recipient collection → Return to start`).
• Honesty Banner: Clearly displays notice that data is demonstration data (not live-connected to rover/USSD).

### Step 2 — Screen 2 & Proposed Screens: Create Delivery + Login/Details/Live/History/Settings
• Create Delivery Form (Implemented Prototype): Captures 4 required fields — `Recipient name *`, `Recipient phone number *` (SMS OTP target), `Destination *` (dropdown), `Item description *`, plus `Create delivery` submit with client-side required-field validation (`WEB-01, WEB-04, WEB-05`).
• Proposed Backend-Backed Screens: Operator Login (username/password auth), Delivery Details, Live Progress (preparing/dispatched/travelling/obstacle detected/arrived/collected/returning + last-update timestamp if offline), Delivery History (search/filter), and Settings.

### Step 3 — Recipient Physical Keypad Interface & 5 UI Design Principles
• Physical Keypad Interface: Mounted externally (reachable without opening cargo). Clear dialogue prompts: `'Enter delivery code'` → `'Access code accepted'` / `'Access code rejected. Please try again'` / `'Too many incorrect attempts. Keypad locked'` (mirrored at 9600 baud Serial Monitor during dev).
• Five UI Principles Applied: (1) Clear labels & low-friction steps; (2) Consistent navigation & colour-coded status badges; (3) Required-field input validation; (4) Honest status display (never faking unconfirmed delivery stages; labelling demo data & disconnect timestamps); (5) Safety decoupling (dashboard is NOT a safety controller).

**Final Answer:** Egrocca web dashboard (Overview with 4 KPI cards + 5-stage timeline; validated Create Delivery form; 5 proposed backend pages) + external 6-digit Robot Keypad, guided by usability, validation, honesty, and safety decoupling.

> **Exam Tip:** Drawing a clean boxed ASCII/pencil wireframe of the Overview sidebar + 4 KPI cards + Create Delivery form in the exam booklet guarantees top marks on GUI questions!

---

## Q15 — [Phase 1 Q6 + 2025 Q5 + 2024 Q5] Feasibility & Business (20 Marks)

**Prompt:**

Justify WHY Group 6 conducted a feasibility study AND defend ALL FOUR feasibility results (Technical, Economic, Operational, Schedule/Resource) — including countering likely examiner criticisms honestly. [20]

| Examiner Criticism | Evidence-Based Group 6 Defence |
| --- | --- |
| Missing live USSD / backend / lock | Explicitly scoped as modular future work; core local rover proven independently |
| USD 70 budget too low for deployment | Actual kit receipt for prototype only; recurring SIM/hosting/lock costs listed |
| Simulation ≠ working hardware | Sims (ROS 2/Gazebo/XOD) reported separately; verdict relies on physical tests |
| Still requires human operators | Honest design goal: reduces manual travel effort, preserves human oversight |

### Step 1 — Why Group 6 Conducted a Feasibility Study (§4.7)
• Combining hardware, embedded C++, web UI, and cellular OTP within 5 weeks and a tight student budget carried major technical, cost, and schedule risks. The study tested realism upfront, prevented scope overreach, and guided our modular split (local rover core first; network services separate).

### Step 2 — Defending All Four Feasibility Verdicts
1. Technical (Feasible at Basic Prototype Level): Proven, well-documented kit (Arduino Uno, L298N, HC-SR04, keypad) verified by passing `OA-01..07`, `UT-07..09`, and `IT-01..03`, plus working Python HMAC-SHA256 OTP reference. Local obstacle response eliminates internet dependency.
2. Economic (Affordable Prototype): Single hardware kit cost USD 70 vs thousands for commercial robots; all dev/sim tools USD 0 (open-source). Explicitly documented excluded production costs (hosting, SIM, USSD/SMS gateway, actuator driver, rugged chassis).
3. Operational (Usable by Intended Rural Users): Operator uses simple browser dashboard; rural recipient needs only a basic phone (SMS OTP) + physical keypad — no smartphone/data required. Honestly states a human still loads/charges the rover (reduces effort, doesn't eliminate humans).
4. Schedule & Resource (Achievable in 5 Weeks): 10-role WBS (WP1–WP10) with overlapping Weeks 2–5 delivered the rover, UI prototype, report, and video on time by scoping live USSD/outdoor localisation as future work.

### Step 3 — Rebutting 4 Common Examiner Criticisms
• "No live USSD, backend, or physical lock!" → Never claimed as done; documented as modular, bounded future work that does not invalidate the core autonomous rover proof-of-concept.
• "$70 is unrealistically cheap!" → $70 is strictly the verified prototype kit cost; full deployment costs (SIM, gateway, hosting, rugged battery/lock) are explicitly itemized for quoting.
• "Narrow ultrasonic sensor & indoor tests only!" → Acknowledged honestly in limitations; invalid echoes mapped to safe stop, and multi-sensor/outdoor field trials recommended next.
• "Simulation doesn't prove hardware works!" → ROS 2/Gazebo/Node-RED/XOD results are kept strictly separate; our feasibility verdict rests on physical hardware tests.

**Final Answer:** Feasible as a controlled prototype across Technical (OA-01..07 passed), Economic ($70 kit), Operational (basic-phone SMS + keypad), and Schedule (5 weeks). Credibility comes from honest boundaries on lock, USSD, backend, and indoor scope.

> **Exam Tip:** This single master card covers THREE separate past papers (Phase 1 Q6, 2024 Q5, and 2025 Q5)! Always include a 'Criticism → Defence' counter-argument table!

---

## Q16 — [2024 Sp • Q6] Feasibility & Business (25 Marks)

**Prompt:**

Show that coordination of Group 6's team was grounded in a formal Business Case consisting of:
(a) The Problem and Opportunity addressed (and how they drove team coordination) [10]
(b) All 5 Alternative Options rejected, the Recommended Option (Option 6), and Expected Business Benefits [15]

### Step 1 — (a) Problem, Opportunity & Link to Team Coordination [10]
• Problem: Rural small-item delivery suffers from long distances, poor roads, limited transport, and high manual effort. Commercial robots (Starship, Amazon Scout — ended field tests 2022, Kiwibot) are too costly and infrastructure-heavy for rural Zimbabwe, while unattended parcels face theft without cargo security.
• Opportunity: Affordable components (Arduino Uno, HC-SR04, L298N — USD 70) + SMS OTP on basic phones unlock low-cost autonomous delivery without smartphones/data.
• Link to Coordination: Every one of the 10 work packages and 10 roles existed directly to solve a slice of this problem (motors/avoidance, keypad/OTP security, operator UI, DB, testing, PM), coordinated against one charter and 5-week plan.

### Step 2 — (b1) Five Options Rejected & Recommended Option 6 [8]
• Option 1 (Do nothing / manual delivery): Slow, costly, labour-heavy, no secure unattended handover.
• Option 2 (Buy commercial robot — Starship/Scout): Prohibitive cost, urban infrastructure dependency, zero learning value.
• Option 3 (Camera/LiDAR/GPS/SLAM platform): Over-budget and over-complex for 5 weeks.
• Option 4 (Smartphone-app recipient access): Excludes rural users lacking smartphones/mobile data.
• Option 5 (Aerial / drone platform): Higher cost, safety/regulatory risk, harder indoor testing.
• RECOMMENDED (Option 6): Low-cost Arduino ground rover ($70) + reactive local obstacle avoidance + SMS/keypad OTP security + Egrocca web dashboard (modular, offline-safe, buildable in 5 weeks).

### Step 3 — (b2) Expected Business Benefits & Honest Limits [7]
1. Lower delivery cost & manual effort | 2. Rural accessibility (basic phones, no data) | 3. Cargo security (single-use OTP + lockout) | 4. Offline safety & reliability | 5. Modular scalability (add lock/GSM/encoders next) | 6. Practical robotics/engineering skills | 7. Commercial pilot potential for shops/clinics.
• Honest Limit: Real-world benefit realisation requires completing the physical lock, live USSD/backend link, rugged navigation, and outdoor trials.

**Final Answer:** Problem (rural delivery gap + cargo security + costly commercial bots) → 5 rejected options → Option 6 ($70 Arduino rover + SMS/keypad OTP + web UI) drove all 10 roles, WP1–10, and 7 business benefits.

> **Exam Tip:** Mentioning that Amazon ended live field testing of Amazon Scout in 2022 is an exact gem straight from your Group 6 script — examiners notice specific literature details!

---

## Q17 — [2025 Main • Q3 + Phase 1 Q3] Feasibility & Business (20 Marks)

**Prompt:**

Design a complete Business Model Canvas for Group 6's proposed service ('Egrocca') — justifying Target Customer Segments, Value Proposition, Key Resources, Key Activities, Revenue Streams, Cost Structure, 3-Phase Roll-Out, and Risks/Mitigation. [20]

| BMC Block | Egrocca Proposed Content |
| --- | --- |
| Value Proposition | Low-cost, OTP-secured small deliveries; basic-phone SMS; offline obstacle safety |
| Customer Segments | Local shops/clinics/campuses (buyers), rural basic-phone recipients, schools |
| Channels / Relations | Web dashboard + USSD/SMS + demos | Onboarding, WhatsApp/phone support, SLAs |
| Revenue Streams | Per-delivery fee, monthly subscription, robot leasing, maintenance, NGO sponsorship |
| Resources / Activities | Rovers, C++/Web/OTP code, IP, technicians | Assembly, avoidance, OTP ops, support |
| Partners / Costs | MNO/USSD, suppliers, clinics, councils | $70 proto kit + hosting/SIM/spares/staff |

### Step 1 — Customer Segments, Value Proposition, Channels & Relationships
• Value Proposition: Affordable small-item delivery; OTP-secured cargo handover; basic-phone access (no smartphone/data); internet-independent local obstacle avoidance.
• Target Segments (Justified): (1) Primary Customers — local shops, community clinics/pharmacies, rural cooperatives, campuses (bear delivery cost; $70 prototype scale); (2) End-Users — rural/low-connectivity recipients using basic phones; (3) Secondary — schools/universities for low-cost robotics education.
• Channels: Egrocca web dashboard (businesses), USSD/SMS (recipients), community demos, partner outlets.
• Relationships: Personal operator onboarding/training, phone/WhatsApp helpdesk, SLAs, pilot feedback.

### Step 2 — Resources, Activities, Partners, Revenue & Cost Structure
• Key Resources: Physical ($70 rover kit → rugged fleet), Software (C++, Python OTP, Egrocca UI), Human (10-skill team/technicians), Intellectual (design, code, brand IP), Network (MNO/USSD gateway, hosting — future).
• Key Activities: Assembly/maintenance, autonomous obstacle avoidance & calibration, OTP handover, dashboard delivery ops, operator loading/fault support, testing.
• Key Partners: MNO/USSD providers, hardware suppliers, local shops/clinics, universities, local authorities/donors.
• Revenue Streams: Per-delivery fee, monthly business dashboard subscription, robot lease/rental, maintenance contracts, NGO/municipal sponsored clinic deliveries.
• Cost Structure: One-time hardware ($70 prototype; rugged chassis/battery/lock for production) + Recurring (hosting, SIM/USSD fees, spares, technicians, insurance/licences).

### Step 3 — 3-Phase Roll-Out & Risk Mitigation
• Phase 1 (Pilot): Supervised indoor/campus trials (current prototype) → Phase 2 (Hardening): Connect physical lock, GSM/backend, wheel encoders/extra sensors, outdoor trials → Phase 3 (Commercial Pilot): Select shops/clinics with fees & support.
• Risks & Mitigations: Terrain/weather (rugged enclosure), Theft/vandalism (OTP lockout + tracking), Network outages (local Arduino OTP check & avoidance), Regulation (engage local authorities).

**Final Answer:** Full 9-block Egrocca Business Model Canvas anchored in basic-phone inclusion, offline local safety, low-cost hardware, dual-sided customer value (operators + rural recipients), and realistic 3-phase rollout.

> **Exam Tip:** This single card satisfies BOTH 2025 Q3 (Business Model Canvas) AND Phase 1 Q3 (Target Segments, Key Resources & Key Activities) — memorize all 9 BMC blocks!

---

## Q18 — [2024 Sp • Q3d-e] Feasibility & Business (15 Marks)

**Prompt:**

Illustrate Group 6's (a) 10-Work-Package Project Plan & 5-Week Gantt Schedule AND (b) Project Budget (distinguishing actual prototype spend, $0 open-source tools, and unquoted deployment costs). [15]

| Budget Line Item | Amount (USD) | Status |
| --- | --- | --- |
| Single Hardware Kit (Uno, L298N, Motors, HC-SR04, Keypad) | $70 | Actual (bought as 1 kit) |
| Dev & Sim Tools (Arduino IDE, ROS 2, Gazebo, Node-RED, XOD) | $0 | Free / Open-source |
| Dashboard Hosting & SIM/USSD Gateway | $0 | Not incurred (local prototype) |
| Cargo-Lock Actuator/Driver & Student Labour | — | Pending / Not costed |
| TOTAL PROTOTYPE BUDGET | $70 | Deployment extras to be quoted |

### Step 1 — (a) Ten Work Packages (WP1–WP10) & 5-Week Overlapping Schedule [8]
• Week 1: WP1 Problem Identification & Literature Review (Steps 1–2) + start WP2 Requirements.
• Week 2: WP2 Requirements & WP3 System Concept (Steps 3–4) + WP4 ROS 2/Gazebo & Node-RED/XOD Prototyping (Step 5).
• Week 3: WP5 Component Selection & Hardware Assembly (Steps 6–7) overlapping with start of WP6 Firmware.
• Week 4: WP6 Motor/Obstacle/Keypad Firmware (Steps 8–11) + WP7 Egrocca Web Dashboard + WP8 USSD/OTP Design (Steps 12–13).
• Week 5: WP9 Unit, Obstacle & Integration Testing (Step 14) + WP10 Evaluation, Report & Demo Video (Step 15).

### Step 2 — (b) Prototype Budget Breakdown & Deployment Exclusion Honesty [7]
• Actual Spend: Hardware Kit (Arduino Uno, L298N, DC motors, HC-SR04, chassis, keypad, parts) = USD 70 (single kit invoice).
• Free / Open-Source ($0): Arduino IDE, ROS 2, Gazebo, Node-RED, XOD, HTML/CSS/JS, Python.
• Not Incurred ($0): Dashboard hosting (ran locally), SIM/network/USSD charges (no live gateway).
• Uncosted / To Be Quoted for Real Deployment: Physical cargo-lock actuator & driver circuit, student labour, server hosting, SIM/USSD tariffs, rugged chassis/batteries, spares, maintenance.

**Final Answer:** 10 Work Packages (WP1–WP10) across 5 overlapping weeks + transparent USD 70 actual prototype budget ($0 OSS tools; deployment costs itemized honestly without fabricated quotes).

> **Exam Tip:** Never invent fake dollar figures for SIM/hosting/lock in the exam — Group 6's model answer explicitly scores points for showing them as 'Not incurred / To be quoted'!

---

## Q19 — [Phase 1 Main • Q5] Ethics, Security & QA (20 Marks)

**Prompt:**

Discuss ALL EIGHT key ethical challenges introduced when integrating an Artificial Intelligence (AI) or Machine Learning (ML) component (e.g., camera obstacle recognition, route planning, anomaly detection) into Group 6's delivery robot — stating a concrete mitigation for each. [20]

### Step 1 — Honest Scope Preamble + Challenges 1–4 (Safety, Accountability, Privacy, Bias)
Scope Note: Group 6's built prototype uses deterministic rule-based logic (stop at 25 cm), NOT a trained ML model; this evaluates integrating AI/ML (e.g., vision-based obstacle recognition or fraud alerting).
1. Safety & Physical Harm: Learned models have probabilistic blind spots (missing a child, animal, or small obstacle) on narrow sensing. Mitigation: Keep rule-based 25 cm ultrasonic stop + hardware emergency power-off as an independent safety floor beneath any ML layer.
2. Accountability & Responsibility: Unclear liability when ML errs (devs vs operator vs organisation). Mitigation: Define accountability upfront, log every decision/event, and preserve operator override/cancel control.
3. Privacy & Data Protection: Cameras/location capture unconsented bystanders alongside recipient phone numbers (Table 4.8). Mitigation: Data minimisation, hashed credentials/OTPs, no OTPs in logs/UI, consent & anonymisation before training.
4. Bias & Unrepresentative Data: Urban/indoor training data fails on dusty rural roads, rain, and livestock, harming the very rural users we serve. Mitigation: Gather representative local rural data, test per condition, disclose limits openly.

### Step 2 — Challenges 5–8 (Fairness, Transparency, Security Manipulation, Honest Reporting)
5. Fairness & Inclusion: ML delivery prioritisation or fraud-flagging could penalise basic-phone or irregular-address rural users. Mitigation: Audit across user groups; apply identical deterministic OTP rules to everyone — never let ML block a valid OTP.
6. Transparency & Explainability: Unlike readable rules ('Obstacle detected at 25 cm'), deep models act as black boxes. Mitigation: Log model outputs, confidence scores, and explicit capability limits.
7. Security & Adversarial Manipulation: Placed/adversarial objects or spoofed inputs could trick vision ML — catastrophic if ML controlled cargo unlock. Mitigation: Keep cargo unlock strictly deterministic (valid, unexpired, single-use OTP + lockout); ML may only raise alerts.
8. Honest Reporting, Over-Reliance & Social Impact: Lab/simulation accuracy must never be marketed as field accuracy; automation may affect local couriers or breed operator complacency. Mitigation: Separate sim vs field metrics honestly and keep humans in the loop.

**Final Answer:** 8 AI/ML ethical pillars — Safety (keep 25 cm rule floor), Accountability, Privacy, Rural Data Bias, Fairness, Explainability, Adversarial Security (deterministic OTP unlock), and Honest Reporting — AI supports, never replaces safety/security rules.

> **Exam Tip:** Lead with the 1-sentence Scope Note ('built prototype is rule-based 25 cm; evaluating AI/ML addition') — then deliver all 8 numbered challenges with a 'Risk → Mitigation' pair each!

---

## Q20 — [All Exams • Security] Ethics, Security & QA (15 Marks)

**Prompt:**

Explain Group 6's end-to-end OTP Cargo Access & Data Privacy Security Architecture (Chief Security Officer & Programmer 2 design), covering OTP generation, cryptographic storage, offline verification, lockout, and privacy. [15]

### Step 1 — Cryptographic OTP Lifecycle (Python Reference + RFC 6238 Concepts)
• Generation: Uses Python's cryptographically secure `secrets` module (not predictable `random`) to generate a unique 6-digit OTP per delivery.
• Storage: Stores ONLY an `HMAC-SHA256` digest in `OTPRecord.code_hash` — plaintext codes are never saved in databases, dashboards, or log files.
• Validity Controls: Strict 10-minute expiry window (`expiry_time`) + single-use enforcement (`used_at` marked immediately upon collection).

### Step 2 — Offline Rover Verification & Brute-Force Lockout
• Pre-Provisioning for Rural Offline Use: Expected OTP is delivered to the recipient via SMS/USSD AND provisioned securely to the rover before arrival — enabling `verifyOtp()` locally on the Arduino without needing cellular signal at the drop-off point.
• Lockout & Audit: Failed keypad entries increment `failed_attempts` and log an `AccessEvent`; repeated wrong codes trigger `'Too many incorrect attempts. Keypad locked'` to block brute-force guessing.
• Current Status: `verifyOtp()` and wrong-code rejection passed `UT-07..UT-09`; physical lock actuator/driver on `LOCK_PIN=4` and live HTTPS/GSM transport remain future deployment tasks.

### Step 3 — Data Privacy & Operator Access Rules
• Authorised operator login with hashed passwords (`Operator.password_hash`), restricted access to recipient phone numbers, HTTPS required for live deployment, and fail-closed safety (if network fails, never emit false unlock confirmation; cargo stays locked).

**Final Answer:** 6-digit `secrets` OTP + HMAC-SHA256 digest storage + 10-min expiry + single use + attempt lockout + local pre-provisioned rover verification + hashed operator auth & no plaintext OTPs in logs.

> **Exam Tip:** This bridges CSO (Prince Mubayi), DBA (Madyauta Isaac), and YOUR Programmer 2 code (`verifyOtp` + `LOCK_PIN=4`) — awesome for both Security and Personal Contribution follow-ups!

---

## Q21 — [All Exams • Testing] Ethics, Security & QA (15 Marks)

**Prompt:**

Summarise Group 6's complete 41-case Testing Strategy (Unit, Obstacle Avoidance, Web, Integration, and OTP), explaining how staged verification reduced hardware debugging risk and how honest test reporting was enforced. [15]

### Step 1 — Complete 41-Case Test Registry (Hopewell Z Ndlovu — Test Programmer)
• Unit Tests (`UT-01` to `UT-12` — 12 cases): Startup, left motor alone, right motor alone, both motors, ultrasonic reading, invalid echo, keypad keys, valid 6-digit OTP (`UT-07`), invalid OTP rejection (`UT-08..09`), lockout, web form checks.
• Obstacle-Avoidance Tests (`OA-01` to `OA-07` — 7 cases): Clear path, obstacle outside 25 cm, obstacle ≤ 25 cm, one clear alternative turn, all directions blocked, invalid reading, repeated obstacles — ALL 7 demonstrated/passed in class!
• Web Dashboard Tests (`WEB-01` to `WEB-08` — 8 cases): Overview render, sample status, Create Delivery required-field validation & session insert (`WEB-01, WEB-04, WEB-05` passed; backend-dependent cases pending).
• Integration Tests (`IT-01` to `IT-08` — 8 cases): Arduino→L298N→Motors (`IT-01`), HC-SR04→Avoidance→Motors (`IT-02`), Keypad→Validation (`IT-03`) demonstrated; lock/backend/USSD integration recorded as pending.
• End-to-End OTP Tests (`OTP-01` to `OTP-06` — 6 cases): Defined against USSD/SMS gateway — explicitly recorded as outstanding (no live gateway deployed).

### Step 2 — Why Staged Testing & Honesty Mattered
• Fault Isolation: Testing each motor, sensor, and keypad key individually BEFORE integration made it easy to tell whether a bug was wiring polarity, power drop, sensor noise, or C++ logic.
• Safe Test Protocol (Table 5.5): Clear level indoor floor, verified battery charge, pre-power wiring inspection, manual power-off kill switch.
• Honest Reporting: Simulation (ROS 2/Gazebo/Node-RED/XOD), hardware passes, and unbuilt integrations were strictly separated — preventing inflated claims.

**Final Answer:** 41 defined test cases (12 UT, 7 OA, 8 WEB, 8 IT, 6 OTP): hardware movement, avoidance (OA-01..07), keypad validation (UT-07..09), and UI validation (WEB-01/04/05) passed; lock/backend/USSD tests honestly logged as pending.

> **Exam Tip:** Memorizing the exact 5 test prefixes (`UT`, `OA`, `WEB`, `IT`, `OTP`) and counts (`12 + 7 + 8 + 8 + 6 = 41`) makes any Testing or Implementation answer look ultra-authoritative!

---

## Q22 — [Synthesis • Limitations] Ethics, Security & QA (15 Marks)

**Prompt:**

Critically evaluate the limitations of Group 6's current prototype and propose a prioritised Engineering Roadmap (Future Work) to evolve Egrocca from a classroom prototype into a field-ready rural delivery system. [15]

### Step 1 — Honest Evaluation of Prototype Limitations
1. Hardware Actuation Gap: `LOCK_PIN=4` logic works, but physical cargo-lock actuator, driver transistor/relay, and dedicated power rail are unconnected.
2. Sensing & Navigation Limits: Single forward HC-SR04 has a narrow field of view (misses low/side/angled obstacles), currently returns `999` on echo timeout instead of fault-stopping, and lacks wheel encoders/GPS for accurate route localisation.
3. Network & Persistence Gap: No live GSM module or USSD gateway; Egrocca dashboard stores sample records only in browser session without the 7-table backend DB.
4. Environmental & User-Trial Gap: Tested only on smooth, level indoor floors without dust/moisture sealing, outdoor rough terrain, or real rural user trials.

### Step 2 — Prioritised 6-Step Engineering Roadmap (Future Work)
1. Fix Fail-Safe Sensor Handling: Upgrade `duration == 0` timeout to trigger safe stop + retry instead of `999`, and add side/multi-angle sensors.
2. Connect Physical Cargo Lock: Wire solenoid/servo lock with dedicated driver circuit and power isolation.
3. Deploy Backend & 7-Entity Database: Implement API + hashed DB + live Python OTP service over HTTPS.
4. Integrate Live GSM / USSD-SMS Gateway: Enable end-to-end `OTP-01..06` tests and remote status telemetry.
5. Upgrade Navigation & Chassis Ruggedness: Add wheel encoders/odometry (or GPS/waypoint tracking), stronger chassis/battery, and dust/moisture ingress protection.
6. Conduct Supervised Outdoor & Rural Community Trials: Measure field reliability, battery range, and real operator/recipient usability.

**Final Answer:** 4 key prototype gaps (unconnected lock, narrow single ultrasonic/no localisation, no live GSM/backend, indoor-only testing) mapped to a logical 6-step upgrade roadmap from fail-safe sensing to rural field trials.

> **Exam Tip:** Closing ANY 20- or 25-mark essay with a crisp 3-line Limitations + Next Steps roadmap consistently pushes scores into the Distinction band!

---

## Q23 — [Cross-Paper Synthesis] Ceremonial Hall Drills (20 Marks)

**Prompt:**

[RAPID SYNTHESIS — Literature & Gap Analysis]
Compare Group 6's Egrocca autonomous delivery robot against THREE existing commercial systems studied in your literature review (Starship Technologies, Amazon Scout, and Kiwibot) and explain the exact research gap your project targeted. [20]

### Step 1 — Benchmarking Commercial Systems
• Starship Technologies: Sidewalk autonomous delivery rover with cameras, radar, GPS, cellular cloud fleet management — high capital cost, relies on paved urban sidewalks and constant connectivity.
• Amazon Scout: Six-wheeled urban sidewalk robot with high-end sensor suite — expensive, infrastructure-dependent, and Amazon ended live field testing in 2022.
• Kiwibot: Campus/urban food-delivery rover relying on smartphone apps, cloud teleoperation, and urban connectivity.

### Step 2 — The Rural Zimbabwe Research Gap
• Cost Barrier: Commercial rovers cost thousands of dollars and cannot be reproduced easily in resource-constrained universities or rural communities.
• Connectivity & Smartphone Exclusion: Requiring smartphone apps and continuous mobile data locks out rural basic-phone users.
• Security Need: Low-cost student rovers typically stop at basic obstacle avoidance without protecting unattended cargo.

### Step 3 — Group 6's Targeted Contribution
• Combines a USD 70 educational Arduino rover with local internet-independent obstacle avoidance (HC-SR04 ≤ 25 cm) AND basic-phone SMS/keypad OTP cargo access — bridging affordable robotics education with rural-accessible last-mile delivery design.

**Final Answer:** Starship, Amazon Scout (ended 2022), and Kiwibot require high cost, paved urban infrastructure, and smartphone apps; Group 6 targets the low-cost ($70), offline-capable, basic-phone OTP rural gap.

> **Exam Tip:** Citing Hevner et al. (2004) for DSR + RFC 6238 for TOTP + Starship/Scout/Kiwibot for gap analysis gives your exam script genuine academic weight!

---

## Q24 — [Cross-Paper Synthesis] Ceremonial Hall Drills (20 Marks)

**Prompt:**

[RAPID SYNTHESIS — End-to-End Delivery Walkthrough]
Trace ONE complete parcel delivery in Egrocca from the moment an operator opens the browser to the moment the rover returns to base — explicitly naming the stakeholder, UI/hardware component, database table, serial message, and what happens if mobile coverage fails mid-trip. [20]

### Step 1 — Creation, OTP Generation & Dispatch
1. Operator logs into Egrocca Web Dashboard (`Operator` table) and submits Create Delivery (`Recipient`, `Destination`, `Delivery` tables — validated by `WEB-04/05`).
2. Backend Python OTP service generates a 6-digit code via `secrets`, stores `HMAC-SHA256` hash + 10-min expiry in `OTPRecord`, sends `'Your delivery code is XXXXXX. It is valid for 10 minutes'` via USSD/SMS to Recipient's basic phone, and provisions expected code + dispatch to Rover.

### Step 2 — Autonomous Navigation & Offline Resilience
3. Rover enters `MOVING` (`Serial: 'Path clear: moving forward'`, L298N speed 160). HC-SR04 checks forward distance continuously.
4. If distance ≤ 25 cm: stops (`'Obstacle detected'`, `'Robot stopped'`), scans (`'Scanning for clear path'`), turns (`'Turning towards clear direction'`, speed 150 / 450 ms) — working 100% locally even if cellular coverage drops completely mid-trip!

### Step 3 — Secure Handover & Return
5. On arrival (`WAITING_FOR_RECIPIENT`, `'Enter delivery code'`), Recipient enters the 6-digit SMS code on the external keypad.
6. Arduino checks `verifyOtp()` locally (no network needed at destination!): Valid → `'Access code accepted'`, activates `LOCK_PIN=4`, logs `AccessEvent`, marks OTP used, enters `RETURNING` → `IDLE`. Invalid → `'Access code rejected'`, increments fail counter → `'Too many incorrect attempts. Keypad locked'` (fail-closed if network/OTP fails).

**Final Answer:** Creation (Dashboard → Delivery/OTPRecord) → SMS + pre-provisioned OTP → Local Arduino MOVING/AVOIDING (≤25 cm) → Offline keypad `verifyOtp()` → Unlock/Lockout (`AccessEvent`) → Return to start.

> **Exam Tip:** This end-to-end trace lets you answer ANY workflow, sequence, activity, or operational-resilience question fluently without hesitating!

---

## Q25 — [Cross-Paper Synthesis] Ceremonial Hall Drills (15 Marks)

**Prompt:**

[RAPID SYNTHESIS — Role of ROS 2, Gazebo, Node-RED & XOD]
Explain clearly why Group 6 used FOUR prototyping tools (ROS 2, Gazebo, Node-RED, and XOD) alongside the Arduino Uno, what each tool contributed, and why the report keeps them strictly separate from physical hardware test results. [15]

### Step 1 — Distinct Contribution of Each Prototyping Tool
• ROS 2: Explored modular robotic software architecture (nodes, topics, message-passing separation of sensing, navigation, and control).
• Gazebo: Provided a virtual 3D physics environment to test robot movement and obstacle behaviour safely without risking hardware damage.
• Node-RED: Prototyped event-driven messaging workflows (delivery creation, status events, OTP dispatch orchestration).
• XOD: Enabled visual node-based prototyping of embedded sensor-to-motor logic before writing/refining C++ firmware.

### Step 2 — Why They Are Kept Strictly Separate from Hardware Results
• Not the Runtime: The physical rover executes compiled C++ directly on the Arduino Uno (ATmega328P) — ROS 2/Gazebo/Node-RED/XOD do NOT run on the Uno.
• Scientific Honesty (DSR Evaluation): Simulation assumes ideal traction, flat floors, and noise-free sensors — it does NOT prove physical reliability. Reporting simulated, visual-prototyped, and hardware-tested results separately makes Group 6's feasibility and evaluation scientifically credible!

**Final Answer:** ROS 2 (modular structure), Gazebo (3D virtual testbed), Node-RED (event flows), XOD (visual embedded logic) were Upper CASE prototyping tools — never the Arduino Uno runtime, and kept strictly separate from physical test claims.

> **Exam Tip:** Never accidentally claim 'ROS 2 runs on the Arduino Uno' in the exam! Emphasize that ROS 2/Gazebo/Node-RED/XOD were prototyping/simulation tools while Arduino C++ is the hardware runtime.

---

## Q26 — [Cross-Paper Synthesis] Ceremonial Hall Drills (20 Marks)

**Prompt:**

[RAPID SYNTHESIS — Hardware & Integration Troubleshooting]
During hardware build and demo prep, Group 6 encountered SIX real engineering challenges (wrong motor direction, late braking, noisy ultrasonic readings, missed keypad presses, non-actuating lock, and unreachable USSD). Explain the technical cause and corrective action for EACH. [20]

### Step 1 — Locomotion & Sensing Faults (Challenges 1–3)
1. Robot Moves in Wrong Direction: Cause = reversed motor polarity or swapped `IN1–IN4` logic on L298N. Fix = inspect wiring, verify Ch A (`5,8,9`) vs Ch B (`6,10,11`), and test left and right motors individually before combined drive.
2. Robot Does Not Stop in Time: Cause = momentum at forward speed exceeded original threshold. Fix = empirically measure physical stopping distance and calibrate `OBSTACLE_LIMIT_CM = 25` cm with forward PWM `160`.
3. Unstable Ultrasonic Readings: Cause = loose sensor mounting, angled soft surfaces, or missed echo timing. Fix = mechanically secure HC-SR04 facing straight ahead, repeat/average readings, enforce 30,000 µs timeout, and schedule fault-stop handling for `duration == 0`.

### Step 2 — Access Control & Comms Faults (Challenges 4–6)
4. Keypad Misses Key Presses: Cause = incorrect row/column pin mapping or loose jumper wires. Fix = audit pin mapping and unit-test every single key individually (`UT-06`).
5. Cargo Lock Does Not Actuate: Cause = Arduino GPIO pin (`LOCK_PIN=4`) cannot supply actuator coil current directly. Fix = documented requirement for a dedicated transistor/relay driver circuit and separate power supply with common ground.
6. USSD Request Cannot Reach Robot: Cause = Arduino Uno has no onboard cellular modem and no live gateway deployed. Fix = isolated OTP verification locally on the robot and specified a compatible GSM module + registered USSD gateway for Phase 2.

**Final Answer:** Every challenge paired with exact root cause & action: isolated motor tests, 25 cm threshold calibration, secured HC-SR04 + timeout fix, key-by-key pin check, dedicated lock driver/power, and Phase-2 GSM/USSD module.

> **Exam Tip:** Notice how knowing Table 5.13 cold lets you answer Implementation (2024 Q6), Personal Contribution (Q2), Testing, AND Feasibility questions with genuine engineering credibility!

---

## Q27 — [Cross-Paper Boss] Ceremonial Hall Drills (25 Marks)

**Prompt:**

[CEREMONIAL HALL BOSS — 3-Hour SCS 2214 Exam Execution Blueprint]
How are NUST SCS 2214 Group Project exam papers structured (Main vs Special), which high-scoring traps lose students marks, and how should YOU (Mphathisi Ndlovu, Group 6 Programmer 2) structure every 20- or 25-mark answer to maximize marks? [25]

### Step 1 — Exact Paper Formats Across 2023–2025
• Main Exams (Phase 1, 2024, March 2025 — 100 Marks, 3 hrs): Section A = Q1 + Q2 COMPULSORY (2 × 20 = 40 marks — usually Roles/Concepts/Proposal-DSR-SDLC + Personal Contribution); Section B = Choose ANY 3 of Q3–Q6 (3 × 20 = 60 marks — Business Model, UML/GUI Diagrams, Feasibility Defense, Ethics/AI, Implementation, Stages & Docs).
• Special Exams (2023, July 2024 — 100 Marks, 3 hrs): Answer ANY 4 of 5 questions (4 × 25 = 100 marks — 5 Team Processes, Personal Contributions with Communication/Accountability, 5 UML Diagrams or 5 Doc Artefacts, Unique Function Flowchart + Commented Code, Business Case Options).

### Step 2 — Five Fatal Exam Traps to Avoid
1. Pure Textbook Answers with Zero Group 6 Grounding → ALWAYS anchor every point in Egrocca / Group 6 tables, pins, test IDs, or member roles!
2. Dishonest Over-Claiming → NEVER claim the physical lock, live USSD, backend DB, or ML model are live in hardware; explicitly label Implemented vs Prototyped vs Proposed.
3. Unlabelled Diagrams → Every box, arrow, actor, decision branch (`Yes`/`No`), lifeline, and numbered message MUST be clearly labelled + followed by a brief explanation.
4. Generic 'We did everything together' in Q2 → Always speak in FIRST PERSON as **Mphathisi Ndlovu — Programmer 2** (keypad/OTP validation + `LOCK_PIN=4` + Egrocca HTML/CSS/JS dashboard).
5. Skipping Criticisms/Limitations → Always add a brief 'Limitations / Counter-Arguments & Next Steps' paragraph at the end of Feasibility, Business Model, and Implementation essays.

### Step 3 — Winning Answer Formula (Every 20/25-Mark Question)
1. 2-Line Grounded Intro (Project: Group 6 Arduino Autonomous Delivery Robot — Egrocca, $70 kit, 10 members, 5 weeks).
2. Structured Tables or Labelled Diagrams wherever comparing roles, options, tests, BMC blocks, or UML.
3. Concrete Evidence Anchors (pins 4–13, 25 cm threshold, 10 µs / 30,000 µs, 41 tests `UT/OA/WEB/IT/OTP`, 7 DB entities, HMAC-SHA256, Hevner DSR 2004, RFC 6238).
4. Honest Scope Boundary + 2-Line Conclusion.

**Final Answer:** Master the 2 exam formats (Section A 2×20 + Section B 3×20 OR Special 4×25), anchor EVERY point in Group 6's real artefacts, speak first-person as Programmer 2, label every diagram, and ALWAYS separate Implemented vs Prototyped vs Proposed!

> **Exam Tip:** Walk into the ceremonial hall knowing you have 100% coverage of all 5 past papers (2023–2025) distilled into these 24 cards — zero filler, maximum mark density!

---
