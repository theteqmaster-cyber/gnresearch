# gnresearch Workspace Memory Protocol

This directory (`/home/mphatic/Desktop/gnresearch`) is mirrored live by the **gnresearch** desktop application. Every project folder inside this workspace should maintain a lightweight, accurate `.gnresearch.json` manifest at the root of that project folder so the live workspace mirror, `QLinker` offline search, and `mRead`-style grounded AI chat stay 100% up to date.

## Rule for All AI Agents Working in `/home/mphatic/Desktop/gnresearch/<project_dir>/`

Whenever you create a new project folder OR finish a meaningful build, fix, experiment, or milestone inside any subfolder of `/home/mphatic/Desktop/gnresearch/`:

1. **Create or update `<project_dir>/.gnresearch.json`** (keep it concise, factual, and strictly grounded in files on disk — never invent metrics or files).
2. **Never store secrets, API keys, passwords, or private PII** inside `.gnresearch.json`.
3. **Do not touch other folders' manifests** unless explicitly auditing multiple projects.
4. Keep `summary`, `problem`, `solution`, and `impact` tight (1–2 sentences each) so the grounded BM25 index stays crisp and noise-free.

## Required `.gnresearch.json` Schema (`schema_version: 1`)

```json
{
  "schema_version": 1,
  "name": "Human-Readable Project Name",
  "category": "Flagship & AI Systems | Systems & Linux Ops | Academic & Research | Career & Client | Inbox & Planned",
  "subcategory": "Short Subcategory (e.g. Wireless Display, Banking AI, Linux Networking)",
  "status": "active | completed | paused | planned | archived",
  "completion_pct": 85,
  "summary": "One crisp sentence describing what this project is.",
  "problem": "What real problem this project solves.",
  "solution": "Key technical architecture or approach implemented.",
  "stack": ["Python", "Flutter", "SQLite"],
  "impact": "Verified measurable outcome, working artifact, or current state.",
  "key_files": ["README.md", "main.py"],
  "launch_cmd": "./run.sh",
  "next_steps": ["Next concrete milestone"],
  "tags": ["lowercase", "search", "keywords"],
  "updated_at": "YYYY-MM-DDTHH:MM:SS+02:00"
}
```

- Set `"launch_cmd"` to `""` if the folder is research/docs/notes rather than a runnable app.
- Update `"updated_at"` to the current ISO-8601 local timestamp whenever you modify the manifest.

