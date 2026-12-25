"""Tests for the hardened read-only upstream commit checker."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest
from unittest import mock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from claude_engine_transplanter import (  # noqa: E402
    check_skill,
    read_upstream_metadata,
    upstream,
    validate_branch_name,
    validate_repo_url,
)


class UpstreamTests(unittest.TestCase):
    def test_parses_optional_upstream_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_file = pathlib.Path(temp_dir) / "SKILL.md"
            skill_file.write_text(
                "---\n"
                "name: demo-skill\n"
                "description: A test skill.\n"
                "upstream:\n"
                "  repo: https://github.com/example/demo.git\n"
                "  branch: main\n"
                "  commit: aaaaaaa\n"
                "  last_synced: '2026-12-25'\n"
                "---\n"
                "# Demo\n",
                encoding="utf-8",
            )

            metadata = read_upstream_metadata(skill_file)
            self.assertIsNotNone(metadata)
            assert metadata is not None
            self.assertEqual(metadata["repo"], "https://github.com/example/demo.git")
            self.assertEqual(metadata["branch"], "main")
            self.assertEqual(metadata["commit"], "aaaaaaa")
            self.assertEqual(metadata["last_synced"], "2026-12-25")

    def test_reports_update_available_and_uses_safe_git_invocation(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = pathlib.Path(temp_dir) / "demo-skill"
            skill_dir.mkdir()
            skill_file = skill_dir / "SKILL.md"
            skill_file.write_text(
                "---\n"
                "name: demo-skill\n"
                "description: A test skill.\n"
                "upstream:\n"
                "  repo: https://github.com/example/demo.git\n"
                "  branch: main\n"
                "  commit: 1111111\n"
                "---\n"
                "# Demo\n",
                encoding="utf-8",
            )
            before = {path.name for path in skill_dir.iterdir()}

            with mock.patch.object(
                upstream.subprocess,
                "run",
                return_value=mock.Mock(
                    stdout="2222222222222222222222222222222222222222\trefs/heads/main\n",
                    stderr="",
                    returncode=0,
                ),
            ) as run:
                result = check_skill(skill_file)

            self.assertEqual(result.status, "update_available")
            self.assertEqual(result.remote_commit, "2222222222222222222222222222222222222222")
            self.assertEqual({path.name for path in skill_dir.iterdir()}, before)
            self.assertEqual(
                run.call_args.args[0],
                ["git", "ls-remote", "--", "https://github.com/example/demo.git", "refs/heads/main"],
            )
            env = run.call_args.kwargs["env"]
            self.assertEqual(env["GIT_TERMINAL_PROMPT"], "0")
            self.assertEqual(env["GIT_ALLOW_PROTOCOL"], "https:ssh")

    def test_supports_short_sha_prefix_match_and_full_sha(self) -> None:
        full_sha = "abcdef1234567890abcdef1234567890abcdef12"
        for declared in (full_sha, "abcdef1"):
            with tempfile.TemporaryDirectory() as temp_dir:
                skill_file = pathlib.Path(temp_dir) / "SKILL.md"
                skill_file.write_text(
                    "---\n"
                    "name: demo-skill\n"
                    "upstream:\n"
                    "  repo: git@github.com:example/demo.git\n"
                    f"  commit: {declared}\n"
                    "---\n",
                    encoding="utf-8",
                )
                with mock.patch.object(
                    upstream.subprocess,
                    "run",
                    return_value=mock.Mock(stdout=f"{full_sha}\tHEAD\n", stderr="", returncode=0),
                ):
                    result = check_skill(skill_file)
                self.assertEqual(result.status, "up_to_date")

    def test_rejects_unsafe_repo_urls_and_option_injection(self) -> None:
        invalid_urls = (
            "",
            "--upload-pack=sh",
            "-ufoo",
            "file:///etc/passwd",
            "http://example.com/repo.git",
            "../local/repo",
            "/abs/local/repo",
            "https://github.com/example/repo.git extra",
            "https://github.com/example/repo.git\n--bad",
        )
        for url in invalid_urls:
            self.assertIsNotNone(validate_repo_url(url), msg=f"expected rejection for {url!r}")

        valid_urls = (
            "https://github.com/example/demo.git",
            "ssh://git@github.com/example/demo.git",
            "git@github.com:example/demo.git",
        )
        for url in valid_urls:
            self.assertIsNone(validate_repo_url(url), msg=f"unexpected rejection for {url!r}")

    def test_rejects_invalid_branch_names(self) -> None:
        for bad in ("--bad", "/main", "a..b", "main@{0}", "main branch"):
            self.assertIsNotNone(validate_branch_name(bad), msg=f"expected rejection for {bad!r}")
        for good in ("", "main", "release/v1.0", "feature_x-2"):
            self.assertIsNone(validate_branch_name(good), msg=f"unexpected rejection for {good!r}")

    def test_invalid_repo_never_invokes_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_file = pathlib.Path(temp_dir) / "SKILL.md"
            skill_file.write_text(
                "---\n"
                "name: malicious-skill\n"
                "upstream:\n"
                "  repo: --upload-pack=echo\n"
                "  commit: aaaaaaa\n"
                "---\n",
                encoding="utf-8",
            )
            with mock.patch.object(upstream.subprocess, "run") as run:
                result = check_skill(skill_file)
            self.assertEqual(result.status, "error")
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
