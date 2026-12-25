"""Unified CLI for claude-engine-transplanter."""

from __future__ import annotations

import argparse
import pathlib
import sys
from typing import Sequence

from .scanner import DEFAULT_MAX_FILE_BYTES, format_json as format_scan_json, format_markdown, scan_repo
from .upstream import MAX_WORKERS, check_directory, format_json as format_upstream_json, format_text


def _configure_utf8_stdout() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="claude-transplanter",
        description=(
            "Read-only X-Ray scanner and upstream commit tracker for porting "
            "Claude-specific repositories, plugins, and skills to any AI coding agent."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser(
        "scan",
        help="Scan a repository directory without executing code or modifying files.",
    )
    scan_parser.add_argument("path", type=pathlib.Path, help="Repository directory to scan.")
    scan_parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    scan_parser.add_argument(
        "--max-file-bytes",
        type=int,
        default=DEFAULT_MAX_FILE_BYTES,
        help=f"Maximum size per inspected file in bytes (default: {DEFAULT_MAX_FILE_BYTES}).",
    )
    scan_parser.add_argument(
        "--fail-on-red-flags",
        action="store_true",
        help="Exit with status 2 when one or more security red flags are detected.",
    )

    upstream_parser = subparsers.add_parser(
        "check-upstream",
        help="Check optional skill upstream metadata using read-only git ls-remote.",
    )
    upstream_parser.add_argument(
        "skills_root",
        type=pathlib.Path,
        help="Directory containing skill subdirectories (or a single SKILL.md).",
    )
    upstream_parser.add_argument(
        "--workers",
        type=int,
        default=MAX_WORKERS,
        help=f"Maximum concurrent git ls-remote checks, clamped to 1..8 (default: {MAX_WORKERS}).",
    )
    upstream_parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_utf8_stdout()
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "scan":
        try:
            report = scan_repo(args.path, max_file_bytes=args.max_file_bytes)
        except (FileNotFoundError, NotADirectoryError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        output = format_scan_json(report) if args.format == "json" else format_markdown(report)
        print(output)
        if args.fail_on_red_flags and report.red_flags:
            return 2
        return 0

    if args.command == "check-upstream":
        try:
            results = check_directory(args.skills_root, max_workers=args.workers)
        except NotADirectoryError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1
        output = (
            format_upstream_json(results)
            if args.format == "json"
            else format_text(results, args.skills_root)
        )
        print(output)
        return 1 if any(item.status == "error" for item in results) else 0

    parser.error(f"Unknown command: {args.command}")
    return 1
