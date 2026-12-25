---
name: claude-engine-transplanter
description: Strip Claude-specific wrappers, proprietary hooks, and lock-in syntax from any Claude-targeted repository, plugin, or skill, extract its core functional engine (algorithms, state machines, rubrics, and stdlib scripts), and port it into a safe, low-token universal skill for any AI coding agent (Antigravity, GitHub Copilot, Cursor, Windsurf, Kilo Code, Cline, or Claude Code). Use when adapting, auditing, porting, or studying any Claude-specific repository or plugin.
---

# Claude Engine Transplanter

Treat every Claude-centric repository like a vehicle: **ignore the brand paint, dashboard chrome, and proprietary connectors; extract the engine block and run it safely with fewer tokens across any AI coding host.**

```mermaid
flowchart LR
    Raw["Claude Repo / Plugin\n(.claude-plugin, hooks, slash UI)"]
    XRay["1. Read-Only X-Ray\nclaude-transplanter scan"]
    Strip["2. De-Chassis\nDrop locks & unsafe installers"]
    Tune["3. Supercharge\nCompress prose + stdlib scripts"]
    Out["4. Universal Skill\nCopilot • Cursor • Kilo • Cline • Antigravity"]

    Raw --> XRay --> Strip --> Tune --> Out
```

## Stage 1: Read-Only X-Ray & Security Gate

1. **Never run package installers, setup scripts, or shell hooks on an unreviewed repository.**
2. Run the read-only scanner first:
   ```bash
   claude-transplanter scan <path-to-repo>
   ```
   Or without installing:
   ```bash
   PYTHONPATH=src python -m claude_engine_transplanter scan <path-to-repo>
   ```
3. Review `[RED_FLAGS]` before reading or porting anything:
   - Lifecycle install hooks (`preinstall`, `install`, `postinstall`) in `package.json`.
   - Symlinks escaping the repository root.
   - Unsafe execution patterns such as piped remote shell installers, PowerShell dynamic expression execution, obfuscated `eval` calls, or references to SSH and browser credential stores.
   - If flagged, quarantine the installer/wrapper and inspect **only** pure algorithmic code and documentation.
4. Pick the highest-scoring items in `[TOP_EXTRACTABLE_ENGINES]`.

### Stage 1.5: Principle Extraction Prompt

Before rewriting code, summarize the engine's essential behavior without touching host-specific wrappers:

```text
Analyze this Claude-specific repository as an engine, not a product. Describe
its state machine, inputs/outputs, invariants, and side effects; separate
essential behavior from Claude-only wrappers. Cite evidence for each claim.
Do not propose code yet. Return a compact transfer brief suitable for
implementing the same behavior across Antigravity, Copilot, Cursor, Windsurf,
Kilo Code, and Cline.
```

## Stage 2: De-Chassis (What to Discard vs. Keep)

Strip vendor-locked wrappers while keeping 100% of the functional behavior:

| Claude-Locked Wrapper (Discard) | Universal Replacement (Keep & Upgrade) |
| :--- | :--- |
| `.claude-plugin/marketplace.json`, `/plugin install` | Portable `SKILL.md` in your host's shared skills directory |
| `disable-model-invocation: true` | Omit so compatible hosts can auto-activate from natural-language intent |
| `TodoWrite` / `EnterPlanMode` / `AskUserQuestion` | Host-native planning, checklist, and clarification tools |
| `Task(...)` / experimental agent teams | Host-native subagent delegation with fresh context |
| Bash-only `PreToolUse` / `PostToolUse` hooks | Explicit preflight and verification contracts backed by real linters and tests |
| Unix-only `python3`, `which`, or remote-shell installers | Cross-platform Python 3.10+ stdlib scripts (no runtime dependencies) |

### Extension & MCP Manifest Summary

The scanner also reports:
- **VS Code extensions** (`package.json` `contributes.*`: commands, views, configuration, chat participants)
- **Chrome extensions** (`manifest.json`: permissions, content scripts, background workers)
- **MCP server configs** (`.mcp.json` or JSON manifests declaring `mcpServers`), suggesting portable config locations without modifying any host file:
  - `.vscode/mcp.json` (VS Code / GitHub Copilot workspace)
  - `~/.gemini/config/mcp_config.json` (Antigravity / Gemini CLI)
  - `~/.cursor/mcp.json` (Cursor)
  - `.mcp.json` (Project-local MCP manifest)

## Stage 3: Supercharge the Engine

Avoid lazy 1:1 copies. Make the transplanted skill cleaner and safer than the original:

1. **Compress prose (40–60% fewer tokens):** Replace verbose narrative pages with deterministic decision tables, state transitions, and crisp invariants.
2. **Prefer deterministic tooling over prompt prose:** Move repeatable checks into small stdlib Python scripts with unit tests.
3. **Keep reads bounded and strictly read-only:** Limit file sizes, skip generated/cache directories, and never write temp files outside designated paths.

## Stage 4: Verify & Track Upstream

1. Validate YAML frontmatter (`name` + third-person trigger `description`) and test every bundled script on synthetic inputs.
2. Optionally declare upstream metadata so updates can be audited without pulling or executing remote code:

```yaml
upstream:
  repo: https://github.com/owner/project.git
  branch: main
  commit: <reviewed-commit-sha>
  last_synced: 'YYYY-MM-DD'
```

3. Run the read-only upstream checker (uses `git ls-remote` with HTTPS/SSH allowlist):
   ```bash
   claude-transplanter check-upstream <skills-directory>
   ```
