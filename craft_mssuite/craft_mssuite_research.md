# The ArtCraft Suite (WordCraft, GridCraft, DeckCraft) — Deep-Dive Research & Strategic Integration Blueprint

> **Creator:** Brandon Thomas ([`@storytold`](https://github.com/storytold) / ArtCraft Team)  
> **Target Products:** Open-Source Reimplementations of Microsoft Word, Excel, and PowerPoint in Pure Rust  
> **Official Website:** [`getartcraft.com`](https://getartcraft.com/) | **GitHub Organization:** [`github.com/storytold`](https://github.com/storytold)  
> **Workspace Location:** `/home/mphatic/Desktop/gnresearch/craft_mssuite`  
> **Date:** October 2026

---

## 1. Executive Summary: Who Built This and Why Did It Go Viral?

In early-to-mid 2026, software engineer and entrepreneur **Brandon Thomas** (former founder/CEO of Storyteller / Storytold) went viral across the developer community for pulling off an unprecedented feat: **single-handedly architecting and building production-grade, clean-room, open-source clones of Microsoft Word, Excel, and PowerPoint (and Adobe Creative Cloud tools) in pure Rust using Anthropic's Claude (specifically Claude Sonnet 3.5 and Claude Code)**.

### The Problem He Set Out to Solve
Modern productivity software has become:
1. **Subscription-locked & hostile:** Constant rent-seeking, account requirements, telemetry, and cancellation fees.
2. **Bloated & slow:** Web/Electron-wrapped desktop applications consuming gigabytes of RAM.
3. **Cloud-dependent & privacy-invasive:** Documents scanned for AI training and locked to cloud drives.
4. **Hostile to AI Agent Automation:** Proprietary GUI software lacks clean, programmatic APIs that AI agents can inspect and control without flaky computer-vision clicks.

### The ArtCraft MS Suite Lineup
Thomas created the **ArtCraft** suite under a dual **MIT / Apache-2.0** license:
- 📝 **WordCraft (`storytold/wordcraft`)**: A native Microsoft Word clone (`.docx`, `.odt`, `.rtf`, `.html`, `.md`, `.tex`, PDF export) with ribbon UI, live style previews, tracked changes, references/citations, and mail merge.
- 📊 **GridCraft (`storytold/gridcraft`)**: A native Microsoft Excel clone (`.xlsx`, `.xls`, `.xlsb`, `.ods`, `.csv`) with 513+ functions (LET, LAMBDA, dynamic arrays), virtualized grid, copy-on-write workbooks, and PivotTables.
- 📽️ **DeckCraft (`storytold/deckcraft`)**: A native Microsoft PowerPoint clone (`.pptx`, PDF, image export) with slide masters, 150+ vector shapes, morph transitions, animations, and presenter view.
- *Companion Apps:* PhotoCraft (Photoshop), FilmCraft (Premiere), VectorCraft (Illustrator), CADCraft (AutoCAD), and SoundCraft (Audition).

---

## 2. Technical Architecture: How He Built Them with Claude

Brandon Thomas did not simply ask an LLM to "generate an office suite" — he established a rigorous, industrial-grade **autonomous agent development harness** documented in [`craftrules`](https://github.com/storytold/craftrules) and [`AGENTS.md`](https://github.com/storytold/wordcraft/blob/main/AGENTS.md).

### 2.1 The "Clean-Room" Engineering Discipline
To prevent legal action from Microsoft and Adobe, Thomas enforced strict clean-room rules for Claude:
- **Zero Proprietary Code or Binaries:** Neither developer nor Claude ever disassembled or copied Microsoft Office binaries.
- **Specification-Only Implementations:** File formats were engineered strictly from open public standards: **ECMA-376** and **ISO/IEC 29500 (OOXML)** for `.docx`/`.xlsx`/`.pptx`, and published OASIS ODF 1.3 specs.
- **Zero Microsoft / Adobe Assets:** Not a single icon, template, cursor, or sound is copied. All vector icons are mathematically drawn in code (`ui-egui/src/icons.rs`) or licensed under CC0/MIT in an explicit attribution ledger (`ATTRIBUTION.md`).

### 2.2 The "Never-Crash" Safety Invariant
Office software must protect user data at all costs. Thomas forced Claude to adhere to compiler-enforced invariants:
- `#![deny(clippy::unwrap_used, clippy::expect_used, clippy::panic, clippy::unimplemented, clippy::todo, clippy::unreachable)]`
- `unsafe_code = "forbid"`
- Every failure must return `Result<T, E>` through structured error types.
- All numbers from inputs, files, and commands are treated as hostile: bounded recursion, saturating arithmetic, and capped memory allocations.

### 2.3 The "Everything is a Command" Pattern (The Agent Superpower)
Every single UI interaction, keyboard shortcut, dialog change, or formatting tweak is an atomic `CommandSpec` with a permanent command ID (e.g. `format.bold`, `slide.new`, `home.fill`):
- **422 commands** in WordCraft
- **513 commands** in GridCraft
- **200+ commands** in DeckCraft

Because the entire application state is driven by command IDs, the same exact engine powers:
1. The **egui GPU Desktop UI** (for human users),
2. The **Command-Line Interface (`-cli`)** (for shell scripting),
3. The **TCP Socket Control Channel** (for remote UI driving),
4. The **Model Context Protocol (MCP) Server** (for AI coding assistants like Claude, Antigravity, and Cursor).

---

## 3. How to Get Access to and Use Those Apps Today

There are four distinct ways to access and run WordCraft, GridCraft, and DeckCraft on your Linux Mint machine:

### Method 1: Instant Web Access (Zero Installation)
The entire suite compiles to WebAssembly (WASM). You can test and use them directly in any browser:
- 🌐 **WordCraft Online:** [`https://getartcraft.com/apps/wordcraft`](https://getartcraft.com/apps/wordcraft)
- 🌐 **GridCraft Online:** [`https://getartcraft.com/apps/gridcraft`](https://getartcraft.com/apps/gridcraft)
- 🌐 **DeckCraft Online:** [`https://getartcraft.com/apps/deckcraft`](https://getartcraft.com/apps/deckcraft)

### Method 2: Standalone Universal Linux Binaries (AppImage & .deb)
The team provides pre-compiled `v0.6.1` Linux x86_64 binaries directly on GitHub Releases:

#### Download via Terminal:
```bash
# WordCraft (Word alternative)
wget https://github.com/storytold/wordcraft/releases/download/v0.6.1/wordcraft-0.6.1-linux-x86_64.AppImage
chmod +x wordcraft-0.6.1-linux-x86_64.AppImage
./wordcraft-0.6.1-linux-x86_64.AppImage &

# GridCraft (Excel alternative)
wget https://github.com/storytold/gridcraft/releases/download/v0.6.1/gridcraft-0.6.1-linux-x86_64.AppImage
chmod +x gridcraft-0.6.1-linux-x86_64.AppImage
./gridcraft-0.6.1-linux-x86_64.AppImage &

# DeckCraft (PowerPoint alternative)
wget https://github.com/storytold/deckcraft/releases/download/v0.6.1/deckcraft-0.6.1-linux-x86_64.AppImage
chmod +x deckcraft-0.6.1-linux-x86_64.AppImage
./deckcraft-0.6.1-linux-x86_64.AppImage &
```
*(Debian packages `.deb` are also available if you prefer installing via `sudo dpkg -i`)*.

### Method 3: Headless CLI & Format Conversion
The CLI binaries (`wordcraft-cli`, `gridcraft-cli`, `deckcraft-cli`) run headlessly in the background without launching a window:
```bash
# Convert Word .docx to PDF, Markdown, or HTML in sub-second speed:
wordcraft-cli convert report.docx report.pdf
wordcraft-cli convert report.docx report.md

# Evaluate Excel formulas instantly from the shell:
gridcraft-cli eval '=XLOOKUP("b",{"a","b"},{1,2})'
# Output: 2

# Inspect document AST structure as JSON:
wordcraft-cli inspect report.docx --json
```

### Method 4: Model Context Protocol (MCP) Integration
WordCraft, GridCraft, and DeckCraft feature first-party MCP servers that integrate directly into Google Antigravity, Claude Code, Cursor, and Gemini CLI.

Add them to your Antigravity config (`/home/mphatic/.gemini/config/mcp_config.json`):
```json
{
  "mcpServers": {
    "wordcraft": {
      "command": "wordcraft-cli",
      "args": ["mcp"]
    },
    "gridcraft": {
      "command": "gridcraft-cli",
      "args": ["mcp"]
    },
    "deckcraft": {
      "command": "deckcraft-cli",
      "args": ["mcp"]
    }
  }
}
```
**Available Agent Tools:** `type_text`, `select_text`, `read_range`, `write_range`, `evaluate_formula`, `insert_chart`, `slide_new`, `inspect_document`, `save_document`.

---

## 4. Critical Assessment: Do They Make a Difference to Us?

### The Honest Truth: Current Alpha Limitations
Before over-relying on them, understand where they stand today:
- **Status:** **Alpha (`v0.6.1`)**. Parity breadth is ~79%–89%, but depth/file fidelity on complex legacy enterprise documents with nested SmartArt, VBA macros, or active controls is ~50%–60%.
- **No VBA / Macros:** WordCraft and GridCraft explicitly exclude legacy Visual Basic for Applications (VBA) runtime support.
- **Typography:** Proprietary fonts (Calibri, Aptos, Cambria) are substituted with open metric-compatible fonts (`craft-fonts`), which can cause minor pagination differences compared to Microsoft Office 365.

### Where They Make a MASSIVE Difference for Us

| Strategic Advantage | Why It Matters for Our Projects (`gnresearch`, `okum`, `tracepunch`) |
| :--- | :--- |
| **1. Native Linux Offline Office** | Our machine runs **Linux Mint 22.1**. Linux has always lacked high-speed, modern native Microsoft 365 apps (LibreOffice is heavy and clunky; Microsoft 365 Web is cloud-bound). WordCraft, GridCraft, and DeckCraft launch in **< 100ms** and run at **60+ FPS** natively on the GPU. |
| **2. Autonomous Report & Deck Synthesis** | In `gnresearch`, the **Atrey 3rd Assistant** can now generate real, styled `.docx` executive dossiers and `.pptx` presentation slide decks automatically at the end of a research loop instead of plain Markdown! |
| **3. Instant Headless Format Conversion** | Eliminates dependencies on `pandoc`, Python `python-docx`, or heavy Node libraries. A single Rust binary converts `.docx` ↔ `.md` ↔ `.pdf` in milliseconds. |
| **4. Architectural Blueprint for Atrey** | The "Everything is a command ID" pattern is the exact missing architecture for building agent-controlled desktop software. We can adopt this directly in `gnresearch`'s Flutter views. |

---

## 5. How Best We Can Leverage Them in Our Projects

### Blueprint 1: Deep Integration with `gnresearch` (The 3rd Assistant: Atrey)

```mermaid
flowchart TD
    subgraph GNRESEARCH["gnresearch Workspace (Flutter Desktop)"]
        UI["Active Focus Room / Canvas"]
        Atrey["Atrey 3rd Assistant (Multi-Goal Loop)"]
        Vault["gnresearch_vault/ & SQLite FTS5"]
    end

    subgraph CRAFT["ArtCraft Engine (Rust / MCP)"]
        WordCLI["wordcraft-cli (Headless / MCP)"]
        DeckCLI["deckcraft-cli (Headless / MCP)"]
        GridCLI["gridcraft-cli (Headless / MCP)"]
    end

    subgraph OUTPUT["Executive Artifacts"]
        DocxFile["Executive Dossier (.docx)"]
        PptxFile["Presentation Deck (.pptx)"]
        XlsxFile["Data Matrix / Model (.xlsx)"]
    end

    UI -->|Trigger Synthesis| Atrey
    Atrey -->|JSON-RPC / MCP Call| WordCLI
    Atrey -->|JSON-RPC / MCP Call| DeckCLI
    Atrey -->|JSON-RPC / MCP Call| GridCLI
    WordCLI --> DocxFile
    DeckCLI --> PptxFile
    GridCLI --> XlsxFile
    DocxFile & PptxFile & XlsxFile --> Vault
```

1. **"Export Research as Executive Deck" Action:**
   - In `gnresearch`'s Active Focus Room, add an action button: **[Synthesize DeckCraft Presentation]**.
   - Atrey calls `deckcraft-cli` to construct a 5-to-10 slide presentation summarizing the research cards, complete with themes, headings, and bullet points.
2. **"Export Research as Styled Word Document":**
   - Atrey takes the Document Canvas markdown and calls `wordcraft-cli convert canvas.md report.docx` (with live table-of-contents, custom headings, and APA/IEEE citations).
3. **Vault Auto-Ingestion:**
   - Saved `.docx` and `.pptx` files are placed directly into `gnresearch_vault/tasks/`, and their text content is indexed into `gnresearch`'s **SQLite FTS5** table for instant sub-3ms full-text search.

---

### Blueprint 2: Leveraging across Other Desktop Projects

1. **`tracepunch` & `uptime` (Telemetry & Performance Metrics):**
   - Use `gridcraft-cli` to pipe system benchmarks, uptime logs, and process metrics directly into automated Excel workbooks with sparklines, totals rows, and clustered column charts.
2. **`okum` (Backend & Web Framework):**
   - Use `wordcraft-cli` as a lightning-fast server-side document rendering daemon (converting user reports to PDF/DOCX without Java or LibreOffice dependencies).
3. **Cross-Language FFI:**
   - Because the core crates (`wordcraft-doc`, `gridcraft-calc`, `deckcraft-core`) are decoupled from egui, they can be compiled as C dynamic libraries (`.so`) and called directly from Flutter/Dart via **Dart FFI**!

---

## 6. Actionable Implementation Checklist

- [x] **Workspace Directory Initialized:** `/home/mphatic/Desktop/gnresearch/craft_mssuite` created with symlinks `craft mssuite`, `mssuite`, `craft mssuite gnresearch`.
- [x] **Technical Research Completed:** Brandon Thomas's methodology, architecture, and repositories thoroughly documented.
- [ ] **Download AppImages:** Download `wordcraft`, `gridcraft`, and `deckcraft` AppImages into `craft_mssuite/bin/` for instant local testing.
- [ ] **Register with Antigravity MCP:** Add the CLI MCP server configurations to `/home/mphatic/.gemini/config/mcp_config.json`.
- [ ] **Build Atrey Export Hook:** Create a Dart utility in `gnresearch/lib/services/` that invokes `wordcraft-cli` / `deckcraft-cli` to turn Canvas notes into `.docx` and `.pptx` files.
