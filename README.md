# Claude Engine Transplanter

[![CI](https://github.com/levanphuc1509/claude-engine-transplanter/actions/workflows/ci.yml/badge.svg)](https://github.com/levanphuc1509/claude-engine-transplanter/actions/workflows/ci.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Dependencies: Zero](https://img.shields.io/badge/dependencies-zero-brightgreen)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

**A project that helps convert repositories, plugins, skills, etc., designed for Claude into skills that can be used by other AIs.**
**Read-only X-Ray scanner, de-chassis methodology, and upstream tracker** for turning Claude-specific repositories, plugins, and skills into safe, portable, low-token capabilities for **any AI coding agent**.

> Don't install untrusted third-party AI plugins blind. X-Ray the repo read-only, strip the vendor-locked wrapper, extract the real engine, and ship a clean universal `SKILL.md`.

```mermaid
flowchart LR
    Raw["Claude Repo / Plugin\n(.claude-plugin, hooks, slash UI)"]
    XRay["1. Read-Only X-Ray\nclaude-transplanter scan"]
    Strip["2. De-Chassis\nDrop locks & unsafe hooks"]
    Tune["3. Supercharge\nCompact tables + stdlib scripts"]
    Out["4. Universal Skill\nCopilot • Cursor • Windsurf\nKilo • Cline • Antigravity"]

    Raw --> XRay --> Strip --> Tune --> Out
```

---

## Why This Exists

The ecosystem is full of useful Claude Code plugins, skills, and MCP setups—but many of them are wrapped in:
- Proprietary hooks and manifest files (`.claude-plugin/`, `PreToolUse` / `PostToolUse`, `CLAUDE_PLUGIN_ROOT`)
- Hardcoded Unix-only shell commands or risky lifecycle install scripts (`postinstall`)
- Verbose multi-page markdown prompts that burn context tokens

**Claude Engine Transplanter** gives you:
1. **Read-Only X-Ray Scanner (`scan`)** — Inventories skills, agents, commands, Claude plugin manifests, hooks, scripts, VS Code / Chrome extension manifests, and MCP configs without executing a single line of target code.
2. **Security Red-Flag Gate (`--fail-on-red-flags`)** — Flags package install hooks, symlink escapes outside the repo root, piped remote shell installers, PowerShell dynamic expression execution, obfuscated `eval` calls, and SSH or browser credential-store references.
3. **Engine Ranking** — Scores Markdown and Python files by algorithmic/rubric signal density so you know where the reusable logic lives immediately.
4. **Upstream Sync Tracker (`check-upstream`)** — Read-only `git ls-remote` checker for skills that declare optional `upstream:` frontmatter, hardened against Git option injection and unsafe URL schemes.
5. **Zero Runtime Dependencies** — Pure Python 3.10+ standard library. Cross-platform (Windows, macOS, Linux).

---

## Quick Start

### Option A: Run directly without installing

```bash
git clone https://github.com/levanphuc1509/claude-engine-transplanter.git
cd claude-engine-transplanter
```

**macOS / Linux:**
```bash
PYTHONPATH=src python -m claude_engine_transplanter scan /path/to/target-repo
```

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH = "src"
python -m claude_engine_transplanter scan C:\path\to\target-repo
```

### Option B: Install as a CLI command

```bash
pip install -e .
claude-transplanter --help
```

### Common Commands

```bash
# Markdown X-Ray report (privacy-safe: omits caller's full local path)
claude-transplanter scan ./some-claude-repo

# Structured JSON output for automation
claude-transplanter scan ./some-claude-repo --format json

# CI / pre-review security gate (exits with status 2 if red flags are found)
claude-transplanter scan ./some-claude-repo --fail-on-red-flags

# Custom per-file byte limit (default: 300000)
claude-transplanter scan ./some-claude-repo --max-file-bytes 150000

# Read-only upstream commit check for skills declaring upstream: metadata
claude-transplanter check-upstream ./skills --workers 2
```

---

## Use as an AI Agent Skill

Copy [`skill/SKILL.md`](skill/SKILL.md) into your AI host's skills directory:

| AI Host | Suggested Skill Path |
| :--- | :--- |
| Antigravity / Shared `.agents` | `.agents/skills/claude-engine-transplanter/SKILL.md` |
| GitHub Copilot | `.github/skills/claude-engine-transplanter/SKILL.md` |
| Cursor | `.cursor/skills/claude-engine-transplanter/SKILL.md` |
| Claude Code | `.claude/skills/claude-engine-transplanter/SKILL.md` |
| Windsurf / Cline / Kilo Code | Project rules or shared skills directory |

Once registered, ask your agent to audit, adapt, or port any Claude-specific repository or plugin.

---

## Safety & Threat Model

This project is designed around strict non-execution:

- **Zero code execution:** Target files are only read as text or parsed via `json.loads`.
- **Symlink escape protection:** Walks with `followlinks=False` and flags/skips symlinks resolving outside the repository root.
- **Bounded memory:** Skips files exceeding `--max-file-bytes` (default `300_000` bytes).
- **Hardened upstream checks:** `git ls-remote -- <repo> <ref>` runs with `GIT_TERMINAL_PROMPT=0`, `GIT_ALLOW_PROTOCOL=https:ssh`, strict URL allowlisting (`https://`, `ssh://`, `git@host:path`), branch-name validation, and a 30-second timeout.
- **Privacy-safe reports:** Markdown output displays only the repository directory name, never your full local filesystem path.

See [`SECURITY.md`](SECURITY.md) for the complete threat model and reporting process.

---

## Documentation

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Pipeline design, threat model, and host mapping reference
- [`docs/EXAMPLES.md`](docs/EXAMPLES.md) — End-to-end synthetic walkthrough (Markdown, JSON, and portable `SKILL.md`)
- [`skill/SKILL.md`](skill/SKILL.md) — Ready-to-use universal AI Agent Skill

---

## Propose Rules, Adapters & Improvements

Contributions and proposals are designed to be quick and structured:

- [Propose a new Engine / Host Mapping](https://github.com/levanphuc1509/claude-engine-transplanter/issues/new?template=engine-proposal.yml)
- [Propose a new Security Scanner Rule](https://github.com/levanphuc1509/claude-engine-transplanter/issues/new?template=security-rule-proposal.yml)
- [Report a Bug](https://github.com/levanphuc1509/claude-engine-transplanter/issues/new?template=bug-report.yml)

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

---

## License

[MIT](LICENSE)
