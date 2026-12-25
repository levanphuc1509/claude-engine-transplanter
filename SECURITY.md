# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `0.1.x` | Yes |

## Built-In Safety Controls

- **Static, read-only scanning:** `scan` inspects files as plain text or JSON and never executes code, package managers, or shell hooks.
- **Symlink escape protection:** Directory walks disable symlink traversal (`followlinks=False`). Symlinks resolving outside the repository root are flagged under `red_flags` and skipped.
- **Bounded reads:** Files exceeding `--max-file-bytes` (default `300_000` bytes) are skipped to avoid memory exhaustion.
- **Hardened Git remote checks:** `check-upstream` validates URLs against `https://`, `ssh://`, and `git@host:path` only, rejects option-injection prefixes, validates branch names, passes `--` before the repo argument, enforces `GIT_ALLOW_PROTOCOL=https:ssh`, disables prompts (`GIT_TERMINAL_PROMPT=0`), and applies a 30-second timeout.
- **Privacy-safe Markdown output:** `format_markdown()` prints only the repository directory name, not the caller's full local path.

## Important Limitations

This scanner is a **heuristic pre-review aid**, not a sandbox or formal malware detector. A result of `security_flags=0` does not guarantee that a third-party repository is safe to execute. Always inspect code manually before running any external script or installing dependencies.

## Reporting a Vulnerability

Please **do not** open a public issue for security vulnerabilities (for example, scanner bypasses, path traversal, or command/option injection).

Use **GitHub Private Vulnerability Reporting** (Security tab -> *Report a vulnerability*) on this repository and include:
- A minimal synthetic reproduction case
- Affected command or module
- Expected vs. actual behavior
- OS and Python version

We aim to acknowledge reports within 72 hours.
