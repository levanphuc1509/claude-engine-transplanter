## Summary

Describe what changed and why.

## Related Issue / Proposal

Closes #

## Safety & Quality Checklist

- [ ] Strictly read-only (never executes target code, installers, or hooks)
- [ ] Zero new runtime dependencies (Python 3.10+ stdlib only)
- [ ] Cross-platform compatible (Windows, macOS, Linux)
- [ ] Tests pass (`python -m unittest discover -s tests -v`)
- [ ] Self-scan passes (`python -m claude_engine_transplanter scan . --fail-on-red-flags`)
- [ ] No personal paths, usernames, secrets, tokens, or generated cache files committed
