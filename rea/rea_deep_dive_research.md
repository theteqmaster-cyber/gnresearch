# REA (Reverse Engineer Anything) — Comprehensive Deep Dive Research & Strategic Opportunities

> **Repository:** [`morluto/rea`](https://github.com/morluto/rea) | **Current Version:** `v6.4.0`  
> **Prepared for:** Division of Research and Development — Project `gnresearch` & Ecosystem  
> **Workspace Path:** `/home/mphatic/Desktop/gnresearch/rea`  
> **Date:** October 2026

---

## 1. Executive Summary: What is REA and Why Did It Go Viral?

**REA (Reverse Engineer Anything)** is an open-source reverse-engineering framework, command-line tool, and **Model Context Protocol (MCP)** server that connects AI coding assistants and autonomous agents (such as Google Antigravity, Claude Code, Cursor, Codex, Gemini CLI, and Windsurf) directly to real-world software decompilation, runtime analysis, and binary inspection tools.

### The Problem It Solves: The "Missing Context" Barrier
Until REA, AI coding agents operated exclusively within repositories where the developer had access to the full source code. When developers encountered:
1. Closed-source desktop applications (Electron, Qt, Cocoa, native Linux binaries),
2. Undocumented third-party APIs or proprietary protocols,
3. Minified production JavaScript bundles without source maps,
4. Compiled Android APKs or native `.so` / ELF binaries,

LLMs could only **guess**, hallucinate implementations, or require developers to spend hours manually extracting strings in Ghidra or IDA Pro and copy-pasting pseudocode into chat prompts.

### The REA Paradigm: "Decompile → Understand → Recreate"
REA fundamentally transforms this dynamic. Instead of guessing, REA provides agents with **evidence-gathering tools** that run locally on the machine. The agent can take a compiled binary, an ASAR file, or an APK, trace its execution paths, extract verifiable code structures, and produce a clean-room implementation tailored to the developer's exact codebase.

```
┌─────────────────────────┐      ┌─────────────────────────┐      ┌─────────────────────────┐
│     TARGET ARTIFACT     │      │   REA ENGINE & TOOLS    │      │    AI CODING AGENT      │
│                         │      │                         │      │  (Antigravity / Atrey)  │
│ • Native ELF / Mach-O   │ ───► │ • Static JS/AST Parser  │ ───► │ • Evidence Verification │
│ • Electron ASAR / JS    │      │ • Ghidra / Hopper / IDA │      │ • Call Graph Traversal  │
│ • Android APK / Dex     │      │ • Process / CDP Probes  │      │ • Clean-Room Synthesis  │
│ • Web & HAR Captures    │      │ • Evidence Ledger       │      │ • Native Feature Build  │
└─────────────────────────┘      └─────────────────────────┘      └─────────────────────────┘
```

---

## 2. Technical Architecture & Core Foundations

REA is implemented in **TypeScript** and runs on **Node.js (>=24.x)**. Its architectural design prioritizes deterministic analysis, local execution privacy, and fail-closed safety.

### 2.1 The 4-Tier Internal Layering
REA enforces strict inward-facing separation of concerns:

1. **Transport & Interface Layer (MCP stdio & CLI):**
   - Exposes over 70+ unified operations via both terminal CLI (`rea <command>`) and the standard Model Context Protocol (`mcp`) over `stdio`.
   - Native integration with **Google Antigravity** (`/home/mphatic/.gemini/config/mcp_config.json`), Gemini CLI, Cursor, Windsurf, Devin, and Claude Code.
2. **Tool Wiring & Safety Policies:**
   - Enforces read-only contracts (`readOnlyHint`) and prevents accidental execution of untrusted targets.
   - If multiple engines are ambiguous, REA triggers fail-closed error boundaries (`capability_unavailable`) rather than guessing.
3. **Domain Semantics & Core Logic:**
   - Construct and manage the **JavaScript Application Graph**, **Android Application Graph**, and **Native Function Evidence**.
   - Tracks data-flow dependencies, symbol cross-references (xrefs), and unknown resolution states.
4. **Provider Integration Layer:**
   - **Zero-Dependency Static Parser:** Parses JavaScript, TypeScript, Webpack/Vite bundles, and Electron ASAR files without external tools.
   - **Native Engines:** Hooks into Ghidra (via headless/API bridge), Hopper Disassembler, IDA Pro, and JEB.
   - **Runtime & System Hooks:** LLDB for native debugging, Android Debug Bridge (`adb`) / `apktool` for mobile targets, Playwright / Chrome DevTools Protocol (`cdp`) for web bundles.

---

## 3. Multi-Domain Target Capabilities Breakdown

REA provides specialized inspection and recovery capabilities across five primary software domains:

### 3.1 JavaScript & Electron Applications (Zero Setup Required)
Electron and desktop web apps are ubiquitous (Slack, Discord, VS Code, Obsidian, Notion). REA can unpack and dissect them completely out of the box without Ghidra:
- **ASAR & Bundle Static Extraction:** Parses `.asar` files, webpack chunks, and minified bundles.
- **IPC Boundary Mapping:** Identifies all `contextBridge.exposeInMainWorld`, `ipcRenderer.send`, `ipcRenderer.invoke`, and `ipcMain.handle` channels.
- **Application Graph Construction:** Rebuilds entry points, preload boundaries, module dependencies, and exports.
- **Feature Tracing:** The `trace-application-feature` command takes a seed (e.g. `"sync-database"` or an IPC channel name) and extracts the entire reachable sub-graph from UI trigger to main-process execution.

### 3.2 Native Binaries (Linux ELF, macOS Mach-O, Windows PE)
For compiled C/C++, Rust, Go, or Swift binaries:
- **Disassembly & Decompilation:** Leverages Ghidra, Hopper, or IDA to generate C-like pseudocode and assembly.
- **Symbol & Memory Layout:** Parses section headers, relocations, dynamic linking tables (`.got`, `.plt`), and dylib resolution (`@rpath`, `dlopen`).
- **Control Flow & Cross-References:** Inspects call sites, callers, callees, and def-use value chains.
- **Calling Convention & Signature Recovery:** Unpacks Swift and Objective-C dispatch metadata, class vtables, and function argument registers.

### 3.3 Android APKs & Mobile Runtimes
- **APK Structure & Manifest Analysis:** Decodes Android manifests, permissions, exported activities, broadcast receivers, and intent filters using `apktool`.
- **Dex / Bytecode Inspection:** Decompiles Dalvik/ART bytecode to Java/Smali routines.
- **Live Device Probes via ADB:** Inspects running activities (`dumpsys window`), captures logcat entries, installs/uninstalls packages, and monitors process state on connected devices or emulators.

### 3.4 Web Frontends & Network Captures
- **Headless Browser Scenario Observation:** Records live runtime behavior using Playwright and CDP.
- **HAR / mitmproxy Inspection:** Analyzes network traffic captures to reconstruct undocumented REST/GraphQL endpoints, payload structures, authentication headers, and WebSocket protocols.
- **DOM Event Listener Mapping:** Traces user clicks on CSS selectors directly back to the originating JavaScript functions in source code.

### 3.5 Managed Assemblies (.NET, PE/CLI)
- Inspects PE/CLI metadata, assembly references, CIL anchors, and P/Invoke boundaries without executing target assemblies.

---

## 4. The REA Evidence & Verification System ("The Secret Sauce")

The most revolutionary feature of REA is the **Evidence Ledger**.

When developers ask standard AI models to reverse engineer a piece of code, models often fabricate methods that do not exist, misunderstand subtle concurrency primitives, or omit edge cases.

REA eliminates hallucinations using three foundational concepts:

### 1. Cryptographic Evidence Provenance
Every observation returned by REA is tagged with an **Evidence Token** containing:
- Cryptographic SHA-256 hashes of the exact target files and byte ranges.
- Precise AST node positions or disassembly memory addresses (`0x00401a20`).
- Strict attribution distinguishing between **verified facts** (what is in the binary) and **inferences** (what the agent deduces).

### 2. The Reconstruction Obligation Ledger
When tasked with recreating a feature, REA compiles an **Obligation Ledger**:
- It itemizes all API contracts, error boundaries, input validations, and side-effects recovered from the original app.
- As the AI agent writes the new clean-room implementation in our project, it must evaluate coverage against this ledger. If an error branch or state transition from the original is missing, the build is flagged as incomplete.

### 3. Fail-Closed Safety Model
- REA tools operate in **read-only mode** by default.
- Binary targets are never executed directly unless dynamic observation is explicitly enabled with bounded scenarios.
- Engine databases (e.g. Ghidra projects) are ephemeral and do not mutate original target files.

---

## 5. Strategic Opportunities for Our Ecosystem

Leveraging REA gives our team a massive unfair advantage across research, rapid product prototyping, and systems engineering:

| Strategic Area | How REA Unlocks It | Direct Value to Our Team |
| :--- | :--- | :--- |
| **Clean-Room Feature Extraction** | Take market-leading proprietary desktop apps (e.g., Obsidian, Raycast, Linear, Notion) and extract their architectural patterns. | Recreate elite UX, search algorithms, local sync engines, and plugin architectures inside our Flutter and web apps without guesswork. |
| **Private API & Protocol Discovery** | Reverse-engineer web sockets, internal APIs, and auth flows from network captures (HAR/mitmproxy) and app bundles. | Build custom clients, unified aggregators, and headless CLI tools for closed services that lack public developer APIs. |
| **Desktop Linux Integration** | Inspect native Linux binaries (GNOME, KDE, system daemons) to uncover exact D-Bus interfaces, X11/Wayland protocols, and file-watching mechanics. | Strengthen `gnresearch`'s native Linux system hooks (Nautilus, Dolphin, `xdg-open`, SQLite FTS5 file indexing). |
| **Competitive Intelligence & Diffing** | Run `compare-application-versions` on competitor updates. | Instantly see what features competitors are shipping, what dependencies they added, and how their data models are changing between releases. |
| **Security Auditing & Hardening** | Statically inspect third-party NPM packages, Flutter plugins, and binary libraries for telemetry, backdoor endpoints, or vulnerabilities. | Ensure our apps remain zero-telemetry, privacy-first, and bulletproof before deployment. |

---

## 6. How Best to Leverage REA in Our Projects

### A. Direct Synergy with `gnresearch` (The 3rd Assistant: Atrey)

`gnresearch` is already built as a high-scale desktop research environment featuring:
- **Atrey (The 3rd Assistant):** Executes finite on-demand goal loops (up to 4 goals), generates summary cards, and supports **[Dig Deeper]** branching.
- **SQLite FTS5 Local Engine:** Sub-3ms full-text search across thousands of records.
- **Local Vault (`gnresearch_vault/`):** File-backed storage for research notes and syntheses.

#### Integration Architecture:
```
                      ┌─────────────────────────────────────────┐
                      │          gnresearch UI (Flutter)        │
                      │  [Dig Deeper] ──► [Inspect Application] │
                      └────────────────────┬────────────────────┘
                                           │
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │         Atrey Multi-Agent Loop          │
                      │   Goal: Reverse-Engineer Target Binary  │
                      └────────────────────┬────────────────────┘
                                           │
                         MCP stdio / JSON-RPC Interface
                                           │
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │              REA Engine                 │
                      │   (analyze-javascript-application /     │
                      │    inspect-native-api / trace-feature)  │
                      └────────────────────┬────────────────────┘
                                           │
                        Evidence JSON & Structured Findings
                                           │
                                           ▼
                      ┌─────────────────────────────────────────┐
                      │     gnresearch Storage Engine           │
                      │  • Markdown Dossier ──► gnresearch_vault│
                      │  • Symbols/APIs ─────► SQLite FTS5 Index│
                      │  • UI Summary Card ──► Atrey Card Deck  │
                      └─────────────────────────────────────────┘
```

1. **Atrey "Decompile & Synthesize" Goal Loop:**
   - Add an Atrey goal type: *"Investigate Local Target"*.
   - Atrey invokes REA via CLI or MCP to extract application structure, IPC routes, and pseudocode.
   - Outputs an Atrey summary card with **[Dig Deeper into Call Graph]** and **[Pin Evidence to Canvas]**.
2. **Instant Vault & FTS5 Indexing:**
   - Every REA run outputs structured Evidence JSON.
   - A simple ingest script parses recovered symbols, functions, and IPC channels into `gnresearch`'s SQLite FTS5 database, allowing the user to search recovered code across 10,000+ functions in < 3ms.

---

### B. Leveraging REA in Other Workspace Projects

1. **`tracepunch` & `uptime` (Process & System Telemetry):**
   - Use REA's `capture-process` and `inspect-binary-layout` to study how native Linux process monitors interact with `/proc` and kernel perf events, creating lightweight system monitoring agents.
2. **`okum` & Web Infrastructure:**
   - Use REA's `analyze-web-bundle` and `inspect-web-network-capture` to parse frontend payloads, reverse-engineer web services, and generate type-safe API clients.
3. **`vunotho` (Mobile Applications):**
   - Use REA's Android toolset (`inspect-android-package`, `inspect-android-method`) to audit APK performance, verify intent security, and inspect third-party SDK behavior.

---

## 7. Practical Quick-Start & Cheatsheet

### 7.1 Verify Environment Readiness
REA requires Node.js >= 24.11. Our system is running **Node.js v24.15.0** (Fully Compatible).

Check tool readiness at any time:
```bash
npx -y rea-agents@latest doctor
```

### 7.2 Connecting REA to Google Antigravity IDE
To enable REA directly inside Google Antigravity, add the MCP server configuration:

In `/home/mphatic/.gemini/config/mcp_config.json`:
```json
{
  "mcpServers": {
    "rea": {
      "command": "npx",
      "args": ["-y", "rea-agents@latest", "--mcp"]
    }
  }
}
```

Or run the interactive setup tool:
```bash
npx -y rea-agents@latest setup
```

### 7.3 Instant Terminal Workflows

#### 1. Reverse-Engineer any Electron / JavaScript Desktop App (Zero Setup)
Extract an app (or point to an unpacked directory/ASAR):
```bash
npx -y rea-agents@latest analyze-javascript-application /path/to/extracted/app --json > evidence.json
```

#### 2. Trace a Specific Feature from an IPC Channel or Keyword
```bash
npx -y rea-agents@latest trace-application-feature --seed "open-database" --evidence evidence.json
```

#### 3. Inspect Native Binary Layout (Linux ELF)
```bash
npx -y rea-agents@latest inspect-binary-layout /usr/bin/target_binary --json
```

#### 4. Analyze Web Traffic / Network Har Capture
```bash
npx -y rea-agents@latest inspect-web-network-capture /path/to/traffic.har --json
```

---

## 8. Summary & Next Recommended Steps

REA is not just another developer utility; it represents a **paradigm shift in software intelligence**. By turning opaque binaries and minified applications into verifiable, evidence-backed knowledge graphs, it enables our team to study, understand, and cleanly implement advanced features at unprecedented speed.

**Immediate Next Steps:**
1. ✅ **Folder Created:** Directory `/home/mphatic/Desktop/gnresearch/rea` initialized with symlinks `rea gnresearch` and `rea_gnresearch`.
2. 🔄 **Enable MCP in Antigravity:** Run `npx -y rea-agents@latest setup` or add the REA entry to `mcp_config.json`.
3. 🚀 **Prototype Atrey Ingestion:** Create a bridge script in `gnresearch` to pipe REA analysis output directly into `gnresearch_vault/` and SQLite FTS5 for instant search.
