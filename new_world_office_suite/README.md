# New World Office Suite — The Autonomous, Local-First Office Stack

> **Ecosystem:** The ArtCraft Open-Source Suite (by Brandon Thomas / [`@storytold`](https://github.com/storytold))  
> **Location:** `/home/mphatic/Desktop/gnresearch/new_world_office_suite`  
> **Target Environment:** Linux Mint 22.1 / Ubuntu (x86_64) & Autonomous AI Agents  
> **License:** Dual MIT / Apache-2.0 (100% Free & Open Source)

---

## 1. What This Is & Why It Changes Everything

For decades, developers and researchers working on Linux and with AI agents have been trapped by three major office bottlenecks:
1. **Linux Incompatibility:** Microsoft Office does not run natively on Linux. Users are forced into laggy browser tabs (Office 365 Web) or slow, clunky LibreOffice.
2. **AI Agent Blindness:** Proprietary office apps are closed black boxes. You cannot give an AI coding agent direct, deterministic control over a Word document or PowerPoint slide deck without expensive proprietary cloud add-ins or brittle mouse clicks.
3. **Bloat & Cloud Hostage:** Documents are held hostage to cloud accounts, telemetry, and constant subscription price increases.

### The New World Solution: Pure Rust, Clean-Room Office Apps
**New World Office Suite** brings the entire **ArtCraft** family into our local workspace. Built completely in pure Rust by Brandon Thomas using Anthropic's Claude:
* 📝 **WordCraft:** Native Microsoft Word alternative (`.docx`, `.odt`, `.rtf`, `.html`, `.md`, `.tex`, `.pdf`)
* 📽️ **DeckCraft:** Native Microsoft PowerPoint alternative (`.pptx`, `.pdf`, `.png`, slide masters, morph transitions)
* 📊 **GridCraft:** Native Microsoft Excel alternative (`.xlsx`, `.csv`, `.ods`, 513+ functions, dynamic arrays)
* 📄 **PDFCraft:** Native Adobe Acrobat alternative (PDF viewing, markup, forms, export)
* 🎨 **PhotoCraft:** Native Photoshop alternative (layers, PSD, non-destructive editing)

---

## 2. Setup Instructions: Getting Them on Your PC

All Craft applications are distributed as universal, standalone **Linux AppImages** that run directly on your Linux Mint system without needing root privileges or package manager dependencies.

### Step 1: Run the Automated Installer
We have provided an automated download script in this folder:
```bash
cd /home/mphatic/Desktop/gnresearch/new_world_office_suite
# To download the core office suite (WordCraft, DeckCraft, GridCraft):
./download_all_craft_apps.sh

# Or to download the full creative suite (adds PDFCraft, PhotoCraft, ArtCraft Launcher):
./download_all_craft_apps.sh --all
```

### Step 2: Launching the Applications (GUI Mode)
Once downloaded into the `bin/` directory, simply run any app:
```bash
# Launch WordCraft (Microsoft Word equivalent)
./bin/wordcraft.AppImage &

# Launch DeckCraft (PowerPoint equivalent)
./bin/deckcraft.AppImage &

# Launch GridCraft (Excel equivalent)
./bin/gridcraft.AppImage &
```
*Note: The apps initialize with GPU acceleration via `egui` at 60+ FPS and start up in under 100 milliseconds.*

### Step 3: Running Headlessly from the Terminal
Every app can run in headless CLI mode without opening a graphical window:
```bash
# Convert Word .docx to PDF or Markdown:
./bin/wordcraft.AppImage --headless convert document.docx output.pdf
./bin/wordcraft.AppImage --headless convert document.docx output.md

# Evaluate spreadsheet formulas from shell:
./bin/gridcraft.AppImage --headless eval '=SUM(A1:A10)'
```

---

## 3. The Game Changer: How AI Agents Can Write Real Office Files

Because Brandon Thomas built these apps using Claude, he engineered an **"Everything is a Command"** architecture. Every UI action is an atomic command with a permanent string ID (`format.bold`, `slide.new`, `insert.table`, etc.).

### 1. Model Context Protocol (MCP) Integration
Your AI coding agents (Google Antigravity, Claude Code, Cursor, and Atrey) can talk directly to WordCraft and DeckCraft over standard MCP stdio.

Add to your Antigravity config (`/home/mphatic/.gemini/config/mcp_config.json`):
```json
{
  "mcpServers": {
    "wordcraft": {
      "command": "/home/mphatic/Desktop/gnresearch/new_world_office_suite/bin/wordcraft.AppImage",
      "args": ["--headless", "mcp"]
    },
    "deckcraft": {
      "command": "/home/mphatic/Desktop/gnresearch/new_world_office_suite/bin/deckcraft.AppImage",
      "args": ["--headless", "mcp"]
    }
  }
}
```

### 2. What Your Agents Can Do Autonomously:
* **Write & Format Documents:** The agent executes tools like `type_text`, `select_text`, `format_heading`, and `insert_table`.
* **Inspect the Document AST:** The agent runs `inspect_document` to read the exact JSON structure of headings, paragraphs, and styles—verifying its work without burning tokens on screenshot vision.
* **Autonomous Deck Generation:** The agent creates slide decks (`slide.new={"layout":"titleAndContent"}`), fills bullet points, applies color themes, and saves valid `.pptx` files.

---

## 4. Strategic Opportunities for Our Projects

| Opportunity | Description | Impact on `gnresearch` & Ecosystem |
| :--- | :--- | :--- |
| **Autonomous Research Dossiers** | Atrey (the 3rd Assistant) can convert Focus Room markdown notes into styled `.docx` executive reports with tables, figures, and APA citations. | Professional client-ready deliverables generated instantly at the click of a button. |
| **Instant Slide Deck Generation** | Turn a 10-page research synthesis into a clean, 7-slide `.pptx` presentation deck. | Ready for presentations without manual layout work. |
| **100% Offline & Private** | Documents never leave your Linux machine. Zero telemetry, zero cloud scanning. | Safe for confidential projects and sensitive proprietary data. |
| **Local Office on Linux Mint** | Blazing-fast, native word processor and slide builder that does not freeze or lag. | Replaces sluggish web apps with instant native tools. |

---

## 5. Limitations & Caveats to Keep in Mind

To ensure smooth operations, be aware of these current boundaries:

1. **Pre-1.0 Alpha Status (`v0.6.1`):**
   - Ribbon breadth is high (~88%), but depth on complex enterprise files is ~60%.
   - Not suitable yet for documents requiring obscure 1990s Word fields or deeply nested SmartArt.
2. **No VBA Macros or ActiveX:**
   - WordCraft and GridCraft explicitly forbid legacy Visual Basic for Applications (VBA). Workbooks relying on legacy Excel macros will run data and formulas, but macro buttons will not fire.
3. **Font Metrics & Pagination:**
   - Proprietary Microsoft fonts (Calibri, Aptos, Cambria) are substituted with metric-compatible open fonts (`craft-fonts`). A 50-page document created in MS Word may lay out across 49 or 51 pages in WordCraft.
4. **Token Management for AI Agents:**
   - When letting an AI agent inspect a huge 100-page document, do not ask it to dump the entire document AST at once. Instruct the agent to inspect specific sections or headings to preserve token budget.

---

## 6. Directory File Index

* [`download_all_craft_apps.sh`](file:///home/mphatic/Desktop/gnresearch/new_world_office_suite/download_all_craft_apps.sh): Automated installer for all Craft binaries.
* [`AI_AGENTS_GUIDE.md`](file:///home/mphatic/Desktop/gnresearch/new_world_office_suite/AI_AGENTS_GUIDE.md): Developer guide for wiring AI agents to WordCraft and DeckCraft via MCP.
* [`bin/`](file:///home/mphatic/Desktop/gnresearch/new_world_office_suite/bin): Local storage directory for downloaded AppImages and CLI tools.
