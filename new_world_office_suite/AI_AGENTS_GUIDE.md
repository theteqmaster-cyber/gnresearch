# Driving the Craft Suite with AI Agents — Developer & Architecture Guide

> **Focus:** Model Context Protocol (MCP), Autonomous Document Generation, and Token-Efficient Agent Patterns  
> **Workspace Path:** `/home/mphatic/Desktop/gnresearch/new_world_office_suite/AI_AGENTS_GUIDE.md`

---

## 1. The Core Paradigm: Why Agents Love Craft Apps

Traditional office software forces AI agents to use **Computer Vision (screenshots + coordinates)** or **complex cloud OAuth APIs**. This has massive drawbacks:
1. **High Token Cost:** Sending 1080p screenshots to an LLM burns 1,000–3,000 vision tokens per step.
2. **Brittle Execution:** A minor resolution change or dialog popup causes the agent to click the wrong button.
3. **Latency:** Cloud API round-trips take several seconds per edit.

### The Craft App Solution: The Command & AST Model
In WordCraft and DeckCraft:
* **Zero Vision Tokens Needed:** The agent reads document state as a structured **Abstract Syntax Tree (AST)** via `inspect_document`. It knows the exact paragraphs, headings, tables, and styles with 100% mathematical precision.
* **Atomic Command IDs:** The agent dispatches discrete verbs (e.g. `format.bold`, `insert.table`, `slide.new`).
* **Sub-Millisecond Execution:** Commands execute in-process or over stdio in microseconds.

```
┌────────────────────────┐      ┌─────────────────────────┐      ┌─────────────────────────┐
│     AI CODING AGENT    │      │    MCP SERVER (STDIO)   │      │    CRAFT ENGINE (RUST)  │
│ (Antigravity / Claude) │ ───► │ (wordcraft-cli mcp)     │ ───► │ (Session & Document AST)│
│                        │ ◄─── │                         │ ◄─── │                         │
│ • Plans Document       │      │ Tools:                  │      │ • Cached Layout (1.4ms) │
│ • Inspects Sections    │      │ • inspect_document      │      │ • Evaluates Formulas    │
│ • Emits Commands       │      │ • execute / batch       │      │ • Renders GPU / PDF     │
└────────────────────────┘      └─────────────────────────┘      └─────────────────────────┘
```

---

## 2. MCP Tools Reference Catalog

### 2.1 WordCraft MCP Tools (`wordcraft-cli mcp`)
| Tool Name | Parameters | What It Does |
| :--- | :--- | :--- |
| `inspect_document` | `{"scope": "all" \| "headings" \| "selection"}` | Returns the structured JSON tree of headings, text nodes, and styles. |
| `execute` | `{"command": "format.bold", "params": {...}}` | Runs any of the 422 built-in WordCraft commands with undo support. |
| `batch` | `{"commands": [...]}` | Executes multiple formatting/typing actions atomically in a single turn. |
| `type_text` | `{"text": "Executive Summary"}` | Inserts text at the current caret position. |
| `format_heading` | `{"level": 1 \| 2 \| 3}` | Applies Heading styles with proper document outline hierarchy. |
| `insert_table` | `{"rows": 4, "cols": 3, "banded": true}` | Generates a styled table with alternating row colors. |
| `save_document` | `{"path": "/path/to/report.docx"}` | Saves clean, fully compliant OOXML `.docx` file. |

### 2.2 DeckCraft MCP Tools (`deckcraft-cli mcp`)
| Tool Name | Parameters | What It Does |
| :--- | :--- | :--- |
| `slide_new` | `{"layout": "titleAndContent", "theme": "NorthernLights"}` | Adds a new slide inheriting theme master styles. |
| `set_title` | `{"slide_index": 2, "text": "Market Analysis"}` | Sets slide title placeholder. |
| `add_bullet_points`| `{"slide_index": 2, "points": ["Point 1", "Point 2"]}` | Populates bulleted body text. |
| `insert_shape` | `{"type": "rounded_rectangle", "x": 100, "y": 200, "fill": "#1F4E79"}` | Inserts vector graphics from 150+ preset shapes. |
| `export_deck` | `{"path": "presentation.pptx"}` | Writes standard PowerPoint presentation. |

---

## 3. Practical Recipe: Autonomous Document Generation from Terminal

You can run an automated pipeline directly from a shell script without launching any GUI window.

### Example: Scripting WordCraft Headlessly
```bash
# 1. Start from a sample or blank template
# 2. Insert text, format heading, add bold, and save as .docx
./bin/wordcraft.AppImage --headless run \
  --template sample \
  --cmd 'select.all' \
  --cmd 'type.text={"text":"Division of Research & Development Report\n\n"}' \
  --cmd 'format.style={"name":"Heading 1"}' \
  --cmd 'type.text={"text":"This autonomous report was compiled natively by AI agents."}' \
  --save output_report.docx

# 3. Convert immediately to PDF in one command:
./bin/wordcraft.AppImage --headless convert output_report.docx output_report.pdf
```

---

## 4. Best Practices for Working with AI Agents

1. **Use Scoped Inspection:** When documents exceed 20 pages, instruct your agent to use `inspect_document` with `{"scope": "headings"}` or target specific sections rather than dumping the whole document. This keeps token usage minimal and context clear.
2. **Leverage Batching:** Instead of sending 20 tool calls for 20 formatting changes, instruct the agent to bundle them into a single `batch` payload.
3. **Use Verified Formats:** Because WordCraft reads and writes Markdown, you can have your agent draft fast in Markdown first, then pass it to WordCraft for final typography, table styling, and `.docx` generation.
