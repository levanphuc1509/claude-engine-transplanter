# Contributing to Claude Engine Transplanter

Thanks for helping make third-party AI skills and plugins safer and more portable!

## Ways to Contribute

- **New Claude chassis patterns** — Identify vendor-locked hooks, manifest fields, or wrapper syntax that should be counted or mapped to universal equivalents.
- **New security scanner rules** — Suggest high-signal, low-false-positive patterns for unsafe install hooks or credential-access behaviors.
- **New AI host mapping profiles** — Document skill and MCP paths for additional AI coding hosts.
- **Bug fixes & cross-platform improvements** — Improve accuracy on Windows, macOS, and Linux.
- **Documentation & synthetic examples** — Clarify workflows using synthetic, privacy-safe examples.

## Non-Negotiable Invariants

1. **Strictly read-only:** Scanning and upstream checks must never execute target code, installers, or hooks, and must never modify scanned repositories.
2. **Zero runtime dependencies:** Stick to Python 3.10+ standard library modules only.
3. **Cross-platform:** Avoid Unix-only or Windows-only shell assumptions.
4. **Privacy & hygiene:** Never commit personal paths, usernames, credentials, tokens, `.env` files, or private repository dumps.

## Proposal Workflow

Before sending a large PR, open a structured proposal issue:

- [Engine / Host Mapping Proposal](.github/ISSUE_TEMPLATE/engine-proposal.yml)
- [Security Scanner Rule Proposal](.github/ISSUE_TEMPLATE/security-rule-proposal.yml)
- [Bug Report](.github/ISSUE_TEMPLATE/bug-report.yml)

## Local Development & Verification

Run the test suite and self-scan safety gate before opening a PR:

**macOS / Linux:**
```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m claude_engine_transplanter scan . --fail-on-red-flags
```

**Windows (PowerShell):**
```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python -m claude_engine_transplanter scan . --fail-on-red-flags
```

Both commands must exit `0` with `security_flags=0` and passing repository hygiene checks.
