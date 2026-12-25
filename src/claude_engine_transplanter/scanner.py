"""Read-only X-Ray scanner for Claude-centric repositories, plugins, and skills.

Separates:
  1. Security red flags (install hooks, unsafe patterns, symlink escapes)
  2. Claude-only chassis / wrapper couplings
  3. Extractable core engines (rubrics, heuristics, workflows, state machines)

Strictly read-only, zero third-party dependencies, zero temp files.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
import pathlib
import re
from typing import Any

IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".mypy_cache",
    ".pytest_cache",
}
DEFAULT_MAX_FILE_BYTES = 300_000
SCAN_TEXT_EXTENSIONS = {".md", ".py", ".js", ".mjs", ".ts", ".sh", ".ps1"}
INSTALL_HOOK_KEYS = ("preinstall", "install", "postinstall")
VSCODE_CONTRIBUTION_KEYS = ("commands", "views", "configuration", "chatParticipants")
CHROME_FEATURE_KEYS = ("permissions", "content_scripts", "background")

PORTABLE_MCP_TARGETS = (
    ".vscode/mcp.json (VS Code / GitHub Copilot workspace)",
    "~/.gemini/config/mcp_config.json (Antigravity / Gemini CLI)",
    "~/.cursor/mcp.json (Cursor)",
    ".mcp.json (Project-local MCP manifest)",
)

CLAUDE_CHASSIS_RE = re.compile(
    r"(?:\.claude-plugin|\b(?:TodoWrite|AskUserQuestion|EnterPlanMode|ExitPlanMode"
    r"|CLAUDE_PLUGIN_ROOT|disable-model-invocation|PreToolUse|PostToolUse"
    r"|claude\s+mcp\s+add)\b|/plugin\s+install)"
)
SECURITY_RE = re.compile(
    r"(Invoke-Expression|\biex\b|curl\s+[^|\n]*\|\s*(?:sh|bash)"
    r"|wget\s+[^|\n]*\|\s*(?:sh|bash)|base64\s+-d[^|\n]*\|\s*(?:sh|bash)"
    r"|eval\(atob|~/.ssh|Login Data|Cookies\\)"
)
ENGINE_SIGNAL_RE = re.compile(
    r"\b(rubric|heuristic|state\s+machine|decision\s+matrix|workflow|algorithm"
    r"|scoring|threshold|invariant|verification|phase\s+1)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class EngineCandidate:
    """File ranked by density of reusable algorithmic or rubric signals."""

    score: int
    path: str
    title: str


@dataclass
class ScanReport:
    """Structured result returned by :func:`scan_repo`."""

    repo_name: str
    skills: list[str] = field(default_factory=list)
    agents: list[str] = field(default_factory=list)
    commands: list[str] = field(default_factory=list)
    claude_plugins: list[str] = field(default_factory=list)
    hooks: list[str] = field(default_factory=list)
    scripts: list[str] = field(default_factory=list)
    claude_chassis_couplings: int = 0
    red_flags: list[str] = field(default_factory=list)
    vscode_extensions: list[str] = field(default_factory=list)
    chrome_extensions: list[str] = field(default_factory=list)
    mcp_configs: list[str] = field(default_factory=list)
    manifest_errors: list[str] = field(default_factory=list)
    engine_candidates: list[EngineCandidate] = field(default_factory=list)
    skipped_large_files: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert report to a JSON-serializable dictionary."""
        data = asdict(self)
        data["portable_mcp_targets"] = list(PORTABLE_MCP_TARGETS)
        return data


def _entry_count(value: object) -> int:
    if isinstance(value, (dict, list)):
        return len(value)
    return 1


def _symlink_escapes_root(path: pathlib.Path, root_resolved: pathlib.Path) -> bool:
    try:
        target = path.resolve(strict=False)
    except OSError:
        return True
    try:
        return not target.is_relative_to(root_resolved)
    except ValueError:
        return True


def _is_within_size_limit(
    path: pathlib.Path,
    max_file_bytes: int,
    report: ScanReport,
) -> bool:
    try:
        size = path.lstat().st_size
    except OSError as exc:
        report.manifest_errors.append(f"{path.name}: {exc}")
        return False
    if size > max_file_bytes:
        report.skipped_large_files += 1
        return False
    return True


def _read_json_object(
    path: pathlib.Path,
    rel: str,
    report: ScanReport,
    *,
    record_errors: bool = True,
) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    except (OSError, json.JSONDecodeError) as exc:
        if record_errors:
            report.manifest_errors.append(f"{rel}: {exc}")
        return None
    if not isinstance(data, dict):
        if record_errors:
            report.manifest_errors.append(f"{rel}: expected a JSON object")
        return None
    return data


def _inspect_package_json(path: pathlib.Path, rel: str, report: ScanReport) -> None:
    pkg = _read_json_object(path, rel, report)
    if pkg is None:
        return
    scripts = pkg.get("scripts")
    if isinstance(scripts, dict):
        for key in INSTALL_HOOK_KEYS:
            if key in scripts:
                report.red_flags.append(f"{rel} -> {key}: {scripts[key]}")
    contributes = pkg.get("contributes")
    if isinstance(contributes, dict):
        feature_counts = [
            f"contributes.{key}={_entry_count(contributes[key])}"
            for key in VSCODE_CONTRIBUTION_KEYS
            if contributes.get(key)
        ]
        if feature_counts:
            report.vscode_extensions.append(f"{rel}: {', '.join(feature_counts)}")


def _inspect_chrome_manifest(path: pathlib.Path, rel: str, report: ScanReport) -> None:
    manifest = _read_json_object(path, rel, report)
    if manifest is None:
        return
    features = [
        f"{key}={_entry_count(manifest[key])}"
        for key in CHROME_FEATURE_KEYS
        if manifest.get(key)
    ]
    if features:
        report.chrome_extensions.append(f"{rel}: {', '.join(features)}")


def _inspect_mcp_json(
    path: pathlib.Path,
    rel: str,
    is_mcp_file: bool,
    report: ScanReport,
) -> None:
    config = _read_json_object(path, rel, report, record_errors=is_mcp_file)
    if config is None:
        return
    servers = config.get("mcpServers")
    if isinstance(servers, dict):
        names = ", ".join(sorted(servers)) or "(none)"
        report.mcp_configs.append(f"{rel}: servers={names}")


def scan_repo(
    root: pathlib.Path,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> ScanReport:
    """Scan a repository directory without executing code or modifying files.

    Raises:
        FileNotFoundError: If ``root`` does not exist.
        NotADirectoryError: If ``root`` is not a directory.
        ValueError: If ``max_file_bytes`` is not positive.
    """
    if max_file_bytes <= 0:
        raise ValueError("max_file_bytes must be a positive integer")

    root_resolved = root.resolve()
    if not root_resolved.exists():
        raise FileNotFoundError(f"Path not found: {root}")
    if not root_resolved.is_dir():
        raise NotADirectoryError(f"Expected a directory: {root}")

    report = ScanReport(repo_name=root_resolved.name)
    self_path = pathlib.Path(__file__).resolve()

    for dirpath, dirnames, filenames in os.walk(root_resolved, followlinks=False):
        current_dir = pathlib.Path(dirpath)
        kept_dirs: list[str] = []
        for dirname in sorted(dirnames):
            if dirname in IGNORE_DIRS:
                continue
            dir_path = current_dir / dirname
            rel_dir = dir_path.relative_to(root_resolved).as_posix()
            if dir_path.is_symlink():
                if _symlink_escapes_root(dir_path, root_resolved):
                    report.red_flags.append(f"{rel_dir} -> symlink escapes repository root")
                # Never traverse symlinked directories.
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            path = current_dir / filename
            rel = path.relative_to(root_resolved).as_posix()
            if path.is_symlink():
                if _symlink_escapes_root(path, root_resolved):
                    report.red_flags.append(f"{rel} -> symlink escapes repository root")
                continue

            ext = path.suffix.lower()
            lower_rel = rel.lower()

            if filename == "SKILL.md":
                report.skills.append(rel)
            elif "/agents/" in f"/{rel}" and ext == ".md":
                report.agents.append(rel)
            elif "/commands/" in f"/{rel}" and ext == ".md":
                report.commands.append(rel)
            elif filename == "hooks.json":
                report.hooks.append(rel)
            elif ext in {".py", ".mjs", ".js", ".ps1", ".sh"} and "test" not in lower_rel:
                report.scripts.append(rel)

            if filename in {"CLAUDE.md"} or rel.endswith(
                (".claude-plugin/marketplace.json", ".claude-plugin/plugin.json")
            ):
                report.claude_plugins.append(rel)

            is_mcp_file = filename == ".mcp.json"
            needs_json_check = filename in {"package.json", "manifest.json"} or is_mcp_file or ext == ".json"
            needs_text_check = ext in SCAN_TEXT_EXTENSIONS

            if not (needs_json_check or needs_text_check):
                continue
            if not _is_within_size_limit(path, max_file_bytes, report):
                continue

            if filename == "package.json":
                _inspect_package_json(path, rel, report)
            if filename == "manifest.json":
                _inspect_chrome_manifest(path, rel, report)
            if is_mcp_file or ext == ".json":
                _inspect_mcp_json(path, rel, is_mcp_file, report)

            if needs_text_check:
                text = path.read_text(encoding="utf-8", errors="ignore")
                if (
                    path.resolve() != self_path
                    and "audit" not in lower_rel
                    and "test" not in lower_rel
                ):
                    match = SECURITY_RE.search(text)
                    if match:
                        report.red_flags.append(f"{rel} -> {match.group(0)}")
                report.claude_chassis_couplings += len(CLAUDE_CHASSIS_RE.findall(text))
                score = len(ENGINE_SIGNAL_RE.findall(text))
                if score >= 3 and (filename == "SKILL.md" or ext in {".md", ".py"}):
                    title = next(
                        (
                            line.lstrip("# ").strip()
                            for line in text.splitlines()
                            if line.startswith("#")
                        ),
                        path.stem,
                    )
                    report.engine_candidates.append(
                        EngineCandidate(score=score, path=rel, title=title[:70])
                    )

    report.engine_candidates.sort(key=lambda item: (-item.score, item.path))
    return report


def format_markdown(report: ScanReport) -> str:
    """Format a scan report as privacy-safe Markdown (omits caller full path)."""
    lines = [
        f"# [ENGINE_XRAY] `{report.repo_name}`",
        (
            f"inventory: skills={len(report.skills)} | agents={len(report.agents)}"
            f" | commands={len(report.commands)} | claude_plugins={len(report.claude_plugins)}"
            f" | hooks={len(report.hooks)} | scripts={len(report.scripts)}"
        ),
        (
            f"claude_chassis_couplings={report.claude_chassis_couplings}"
            f" | security_flags={len(report.red_flags)}"
            f" | skipped_large_files={report.skipped_large_files}"
        ),
    ]

    if report.red_flags:
        lines.append("\n## [RED_FLAGS — DO NOT EXECUTE RAW]")
        for item in report.red_flags[:20]:
            lines.append(f"- {item}")

    if report.claude_plugins:
        lines.append("\n## [CLAUDE_PLUGIN_MANIFESTS]")
        for item in report.claude_plugins:
            lines.append(f"- {item}")

    if report.vscode_extensions:
        lines.append("\n## [VSCODE_EXTENSION_MANIFESTS]")
        for item in report.vscode_extensions:
            lines.append(f"- {item}")

    if report.chrome_extensions:
        lines.append("\n## [CHROME_EXTENSION_MANIFESTS]")
        for item in report.chrome_extensions:
            lines.append(f"- {item}")

    if report.mcp_configs:
        lines.append("\n## [MCP_SERVER_CONFIGS]")
        for item in report.mcp_configs:
            lines.append(f"- mcpServers: {item}")
        lines.append("- Portable targets:")
        for target in PORTABLE_MCP_TARGETS:
            lines.append(f"  - `{target}`")

    if report.manifest_errors:
        lines.append("\n## [MANIFEST_PARSE_ERRORS]")
        for item in report.manifest_errors[:12]:
            lines.append(f"- {item}")

    lines.append("\n## [TOP_EXTRACTABLE_ENGINES] (Ranked by Algorithmic/Rubric Density)")
    if report.engine_candidates:
        for candidate in report.engine_candidates[:15]:
            lines.append(f"- [score={candidate.score:02d}] `{candidate.path}` — {candidate.title}")
    else:
        lines.append("- (none detected above threshold)")

    return "\n".join(lines)


def format_json(report: ScanReport) -> str:
    """Format a scan report as indented JSON."""
    return json.dumps(report.to_dict(), indent=2)
