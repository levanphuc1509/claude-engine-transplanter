"""Repository hygiene tests ensuring zero personal paths or secrets leak."""

from __future__ import annotations

import os
import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}

# Construct patterns indirectly so this test file contains no literal personal strings.
FORBIDDEN_PATTERNS = (
    ("private_workspace_path", re.compile(r"(?i)[a-z]:\\" + "Dev" + "Workspace")),
    ("windows_user_path", re.compile(r"(?i)C:\\" + "Us" + r"ers\\[A-Za-z0-9._-]+")),
    ("local_vscode_profile", re.compile(r"(?i)VSCode" + "_" + "Roaming")),
    ("local_engine_name", re.compile(r"(?i)multi_ai" + "_" + "engine")),
    ("local_cpu_model", re.compile(r"(?i)i5-" + "7200U")),
    ("github_token", re.compile(r"\bgh[pousr]_" + r"[A-Za-z0-9]{20,}\b")),
    ("openai_like_key", re.compile(r"\bsk-" + r"[A-Za-z0-9]{20,}\b")),
    ("private_key_block", re.compile(r"-----BEGIN " + r"[A-Z ]+ PRIVATE KEY-----")),
)


class RepoHygieneTests(unittest.TestCase):
    def test_no_private_paths_or_secrets_in_repository(self) -> None:
        violations: list[str] = []
        for dirpath, dirnames, filenames in os.walk(REPO_ROOT, followlinks=False):
            dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_DIRS]
            for filename in sorted(filenames):
                path = pathlib.Path(dirpath) / filename
                rel = path.relative_to(REPO_ROOT).as_posix()
                try:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                for label, pattern in FORBIDDEN_PATTERNS:
                    if pattern.search(text):
                        violations.append(f"{rel}: matched {label}")

        self.assertEqual(violations, [], msg="Hygiene violations found:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
