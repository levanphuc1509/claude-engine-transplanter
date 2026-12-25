# Examples

All examples below use **synthetic** directory layouts and placeholder values.

## 1. Sample Input Repository

```text
demo-claude-plugin/
├── .claude-plugin/
│   └── marketplace.json
├── .mcp.json
├── package.json
├── skills/
│   └── code-review/
│       └── SKILL.md
└── scripts/
    └── analyze.py
```

## 2. Scan Report (Markdown)

```bash
claude-transplanter scan ./demo-claude-plugin
```

Example output:

```markdown
# [ENGINE_XRAY] `demo-claude-plugin`
inventory: skills=1 | agents=0 | commands=0 | claude_plugins=1 | hooks=0 | scripts=1
claude_chassis_couplings=3 | security_flags=1 | skipped_large_files=0

## [RED_FLAGS — DO NOT EXECUTE RAW]
- package.json -> postinstall: node setup.js

## [CLAUDE_PLUGIN_MANIFESTS]
- .claude-plugin/marketplace.json

## [MCP_SERVER_CONFIGS]
- mcpServers: .mcp.json: servers=demo-mcp
- Portable targets:
  - `.vscode/mcp.json (VS Code / GitHub Copilot workspace)`
  - `~/.gemini/config/mcp_config.json (Antigravity / Gemini CLI)`
  - `~/.cursor/mcp.json (Cursor)`
  - `.mcp.json (Project-local MCP manifest)`

## [TOP_EXTRACTABLE_ENGINES] (Ranked by Algorithmic/Rubric Density)
- [score=06] `skills/code-review/SKILL.md` — Structured Code Review Rubric
- [score=04] `scripts/analyze.py` — analyze
```

Notice that your full local filesystem path is **not** printed, so the report can safely be pasted into GitHub issues or PR reviews.

## 3. Scan Report (JSON)

```bash
claude-transplanter scan ./demo-claude-plugin --format json
```

```json
{
  "repo_name": "demo-claude-plugin",
  "skills": ["skills/code-review/SKILL.md"],
  "agents": [],
  "commands": [],
  "claude_plugins": [".claude-plugin/marketplace.json"],
  "hooks": [],
  "scripts": ["scripts/analyze.py"],
  "claude_chassis_couplings": 3,
  "red_flags": ["package.json -> postinstall: node setup.js"],
  "vscode_extensions": [],
  "chrome_extensions": [],
  "mcp_configs": [".mcp.json: servers=demo-mcp"],
  "manifest_errors": [],
  "engine_candidates": [
    {
      "score": 6,
      "path": "skills/code-review/SKILL.md",
      "title": "Structured Code Review Rubric"
    }
  ],
  "skipped_large_files": 0,
  "portable_mcp_targets": [
    ".vscode/mcp.json (VS Code / GitHub Copilot workspace)",
    "~/.gemini/config/mcp_config.json (Antigravity / Gemini CLI)",
    "~/.cursor/mcp.json (Cursor)",
    ".mcp.json (Project-local MCP manifest)"
  ]
}
```

## 4. Resulting Portable `SKILL.md`

After discarding `.claude-plugin/` and the flagged `postinstall` script, record the reviewed source commit in optional frontmatter:

```markdown
---
name: structured-code-review
description: Apply a deterministic rubric to review diffs for correctness, safety, and maintainability across any AI coding agent.
upstream:
  repo: https://github.com/example/demo-claude-plugin.git
  branch: main
  commit: a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0
  last_synced: '2026-12-25'
---

# Structured Code Review

Apply the rubric in order: correctness, security boundaries, error handling, and test coverage.
```

Then check for upstream changes without cloning or executing anything:

```bash
claude-transplanter check-upstream ./skills
```
