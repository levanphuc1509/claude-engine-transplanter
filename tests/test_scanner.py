"""Tests for the read-only X-Ray scanner and CLI."""

from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from claude_engine_transplanter import (  # noqa: E402
    PORTABLE_MCP_TARGETS,
    cli,
    format_markdown,
    scan_repo,
)


class ScannerTests(unittest.TestCase):
    def test_self_scan_reports_zero_security_flags(self) -> None:
        report = scan_repo(REPO_ROOT)
        markdown = format_markdown(report)
        self.assertEqual(report.red_flags, [])
        self.assertIn("security_flags=0", markdown)
        self.assertNotIn(str(REPO_ROOT), markdown)

    def test_cli_self_scan_passes_with_fail_on_red_flags(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exit_code = cli.main(["scan", str(REPO_ROOT), "--fail-on-red-flags"])
        self.assertEqual(exit_code, 0)
        self.assertIn("security_flags=0", stdout.getvalue())

    def test_detects_manifest_install_hooks_without_flagging_docs(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            (root / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {
                            "preinstall": "node pre.js",
                            "install": "node install.js",
                            "postinstall": "node setup.js",
                        }
                    }
                ),
                encoding="utf-8",
            )
            (root / "README.md").write_text(
                "Do not run third-party postinstall hooks before review.\n",
                encoding="utf-8",
            )

            report = scan_repo(root)
            self.assertEqual(len(report.red_flags), 3)
            for hook in ("preinstall", "install", "postinstall"):
                self.assertTrue(any(f"package.json -> {hook}" in item for item in report.red_flags))
            self.assertFalse(any("README.md" in item for item in report.red_flags))

    def test_detects_claude_plugin_vscode_chrome_and_mcp_manifests(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            plugin_dir = root / ".claude-plugin"
            plugin_dir.mkdir()
            (plugin_dir / "marketplace.json").write_text("{}", encoding="utf-8")
            (root / "package.json").write_text(
                json.dumps(
                    {
                        "contributes": {
                            "commands": [{"command": "demo.run"}],
                            "views": {"explorer": [{"id": "demo.view"}]},
                            "configuration": {"title": "Demo"},
                            "chatParticipants": [{"id": "demo.chat"}],
                        }
                    }
                ),
                encoding="utf-8",
            )
            (root / "manifest.json").write_text(
                json.dumps(
                    {
                        "permissions": ["storage"],
                        "content_scripts": [{"matches": ["<all_urls>"]}],
                        "background": {"service_worker": "background.js"},
                    }
                ),
                encoding="utf-8",
            )
            (root / ".mcp.json").write_text(
                json.dumps({"mcpServers": {"demo": {"command": "python"}}}),
                encoding="utf-8",
            )

            report = scan_repo(root)
            markdown = format_markdown(report)

            self.assertIn(".claude-plugin/marketplace.json", report.claude_plugins)
            for feature in (
                "contributes.commands",
                "contributes.views",
                "contributes.configuration",
                "contributes.chatParticipants",
                "permissions",
                "content_scripts",
                "background",
            ):
                self.assertIn(feature, markdown)
            self.assertIn("mcpServers", markdown)
            self.assertIn("demo", markdown)
            for target in PORTABLE_MCP_TARGETS:
                self.assertIn(target, markdown)

    def test_cli_json_format_and_fail_exit_code(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            (root / "package.json").write_text(
                json.dumps({"scripts": {"postinstall": "echo hi"}}),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(
                    ["scan", str(root), "--format", "json", "--fail-on-red-flags"]
                )

            self.assertEqual(exit_code, 2)
            payload = json.loads(stdout.getvalue())
            self.assertEqual(payload["repo_name"], root.name)
            self.assertIn("red_flags", payload)
            self.assertIn("engine_candidates", payload)
            self.assertIn("portable_mcp_targets", payload)
            self.assertEqual(len(payload["red_flags"]), 1)

    def test_skips_files_exceeding_max_file_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = pathlib.Path(temp_dir)
            (root / "large.md").write_text("workflow rubric algorithm\n" * 50, encoding="utf-8")
            report = scan_repo(root, max_file_bytes=100)
            self.assertEqual(report.skipped_large_files, 1)
            self.assertEqual(report.engine_candidates, [])

    def test_flags_and_skips_symlink_escaping_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as outer_dir:
            outer = pathlib.Path(outer_dir)
            outside_secret = outer / "outside.md"
            outside_secret.write_text("workflow rubric algorithm scoring\n", encoding="utf-8")
            root = outer / "repo"
            root.mkdir()
            link = root / "escape.md"
            try:
                os.symlink(outside_secret, link)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"OS does not permit symlink creation: {exc}")

            report = scan_repo(root)
            self.assertTrue(
                any("escape.md -> symlink escapes repository root" in item for item in report.red_flags)
            )
            self.assertEqual(report.engine_candidates, [])


if __name__ == "__main__":
    unittest.main()
