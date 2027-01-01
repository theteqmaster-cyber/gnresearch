# Old gnresearch — Retired Features & Data Archive (2027-01-01)

This folder permanently preserves all legacy data and architectural blueprints from features retired during the **`gnresearch v3.1` Unified Workspace Studio** cleanup so zero historical data is lost.

## Archived Data Files
- [`legacy_scratchpad_tasks.md`](legacy_scratchpad_tasks.md) / [`legacy_scratchpad_tasks.json`](legacy_scratchpad_tasks.json) — 6 legacy Focus/Library Scratchpad tasks (including the *Antique Chandeliers* essay, *Vault Backup Architecture*, and *Fastest Car* assignment) + 3 session logs.
- [`legacy_atrey_runs.md`](legacy_atrey_runs.md) / [`legacy_atrey_runs.json`](legacy_atrey_runs.json) — 7 historical Atrey 4-goal synthesis runs.
- [`legacy_grounded_ai_history.md`](legacy_grounded_ai_history.md) / [`legacy_grounded_ai_history.json`](legacy_grounded_ai_history.json) — Full 26-message Grounded AI chat transcript & citations.
- [`vault_backup/`](vault_backup/) — Exact copy of the original `gnresearch_vault/gnresearch.sqlite`, `config.json`, and `tasks/` directory.

## Why These Features Were Retired
1. **Mission Control vs Workspace Mirror Redundancy:** Both screens surfaced the same mirrored folders inside `~/Desktop/gnresearch/`. Merged into a single flagship **Workspace** screen (`Ctrl+1`) combining live telemetry KPIs, a collapsible recent-activity strip, Search/Status/Category filters, Bento/Table/Kanban modes, and the 3-Tab Project Dossier.
2. **Legacy Scratchpad (`FocusRoom`, `LibraryRoom`, `GalleryRoom`, `HomeLaunchRoom`, `AtreyAgentService`):** Early pre-mirror prototype task scratchpad that no longer fit the live zero-copy workspace mirror workflow.
3. **Grounded AI (`GroundedChatRoom`, `GroundedChatService`, `RagIndexService`):** Frequently returned off-context project answers (e.g., citing `egrossa1` Arduino rover firmware while pinned strictly to `mcr core`) and forced synchronous SQLite + BM25 index rebuilds on startup.
