# Architecture & Design

## Overview

`claude-engine-transplanter` is a zero-dependency, read-only toolkit structured around a 4-stage pipeline that converts Claude-specific plugins and repositories into portable skills usable by any AI coding agent.

```mermaid
flowchart TD
    A["Target Repository Directory"] --> B["scanner.scan_repo()"]
    B --> C{"Symlink or Size Guard"}
    C -->|escapes root| D["Record in red_flags & skip"]
    C -->|exceeds max_file_bytes| E["Increment skipped_large_files & skip"]
    C -->|safe regular file| F["Classify & Inspect"]
    F --> G["Manifests: package.json, manifest.json, .mcp.json, .claude-plugin"]
    F --> H["Text Signals: security flags, chassis couplings, engine density"]
    G --> I["ScanReport"]
    H --> I
    I --> J["format_markdown() (privacy-safe)"]
    I --> K["format_json()"]
```

## Module Layout

| Module | Responsibility |
| :--- | :--- |
| `src/claude_engine_transplanter/scanner.py` | Read-only filesystem walk, manifest parsing, regex classification, privacy-safe formatters |
| `src/claude_engine_transplanter/upstream.py` | Dependency-free YAML `upstream:` frontmatter parser, URL/branch validators, bounded concurrent `git ls-remote` checker |
| `src/claude_engine_transplanter/cli.py` | Unified `argparse` CLI (`scan`, `check-upstream`) with deterministic exit codes |
| `skill/SKILL.md` | Portable agent skill encoding the 4-stage de-chassis workflow |

## Exit Codes

| Command | Exit `0` | Exit `1` | Exit `2` |
| :--- | :--- | :--- | :--- |
| `scan` | Scan completed (and no red flags when `--fail-on-red-flags` is set) | Invalid arguments, missing path, or non-directory | `--fail-on-red-flags` set and at least one red flag detected |
| `check-upstream` | All checks succeeded (or no skills declare `upstream:`) | Missing directory or one or more skill check errors | — |

## Security Threat Model

| Threat | Mitigation |
| :--- | :--- |
| Malicious lifecycle scripts (`postinstall`) | Never executes package managers or target scripts; surfaces hooks under `red_flags` |
| Symlink traversal outside target directory | Walks with `followlinks=False`; resolves symlink targets and flags/skips any target outside `root` |
| Memory exhaustion on oversized files | Uses `lstat().st_size` before reading; skips files larger than `max_file_bytes` (default `300_000`) |
| Git option injection via `upstream.repo` | Validates against strict scheme allowlist (`https://`, `ssh://`, `git@host:path`), rejects leading `-`, whitespace, and passes `--` separator to `git ls-remote` |
| Unsafe Git protocols (`file://`, `ext::`) | Sets `GIT_ALLOW_PROTOCOL=https:ssh` and `GIT_TERMINAL_PROMPT=0` |
| Branch/ref injection | Validates optional `branch` with strict character allowlist and rejects leading `-`/`/`, `..`, and `@{` |
| Local path leakage in shared reports | `format_markdown()` prints only `repo_name`, omitting the caller's full local directory path |

## De-Chassis Host Mapping Reference

| Concern | Claude-Specific Pattern | Portable Convention |
| :--- | :--- | :--- |
| Packaging | `.claude-plugin/marketplace.json` | Standalone `SKILL.md` directory |
| Auto-activation | `disable-model-invocation: true` | Omit flag; rely on clear trigger `description` |
| Planning & checklists | `TodoWrite`, `EnterPlanMode`, `AskUserQuestion` | Native host checklist/plan/prompt tools |
| Delegation | `Task(...)`, agent team syntax | Native host subagent or handoff mechanism |
| Safety checks | Shell-only `PreToolUse` / `PostToolUse` hooks | Explicit verification contract + tests/linters |
| MCP registration | `claude mcp add` | Portable JSON targets (`.vscode/mcp.json`, `~/.cursor/mcp.json`, `~/.gemini/config/mcp_config.json`, `.mcp.json`) |
