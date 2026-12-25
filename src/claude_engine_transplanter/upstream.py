"""Read-only upstream commit checker for portable skills declaring ``upstream:`` metadata."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
import json
import os
import pathlib
import re
import subprocess
from typing import Iterable

MAX_WORKERS = 2
MIN_WORKERS = 1
MAX_ALLOWED_WORKERS = 8

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
UPSTREAM_RE = re.compile(
    r"(?m)^upstream:\s*\r?\n((?:[ \t]+[A-Za-z0-9_-]+:\s*.*(?:\r?\n|\Z))*)"
)
SAFE_BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]+$")
ALLOWED_URL_RE = re.compile(
    r"^(?:https://[^\s]+|ssh://[^\s]+|git@[A-Za-z0-9._-]+:[A-Za-z0-9._/-]+(?:\.git)?)$"
)
COMMIT_PREFIX_MIN_LEN = 7


@dataclass(frozen=True)
class UpdateResult:
    """Outcome of checking a single skill's upstream commit."""

    skill: str
    status: str
    current_commit: str = ""
    remote_commit: str = ""
    message: str = ""


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value


def validate_repo_url(repo: str) -> str | None:
    """Validate an upstream Git repository URL.

    Allow only ``https://``, ``ssh://``, and ``git@host:path`` URLs while
    rejecting option-injection prefixes, whitespace, and local/file schemes.
    Returns an error message if invalid, or ``None`` if valid.
    """
    if not repo:
        return "upstream repo URL is empty"
    if repo.startswith("-"):
        return "upstream repo URL must not start with '-'"
    if any(ch.isspace() or ch == "\x00" for ch in repo):
        return "upstream repo URL must not contain whitespace or control characters"
    if not ALLOWED_URL_RE.match(repo):
        return "upstream repo URL must use https://, ssh://, or git@host:path"
    return None


def validate_branch_name(branch: str) -> str | None:
    """Validate an optional Git branch name against ref injection rules.

    Returns an error message if invalid, or ``None`` if valid.
    """
    if not branch:
        return None
    if branch.startswith(("-", "/")):
        return "branch name must not start with '-' or '/'"
    if ".." in branch or "@{" in branch:
        return "branch name must not contain '..' or '@{'"
    if not SAFE_BRANCH_RE.match(branch):
        return "branch name contains unsupported characters"
    return None


def read_upstream_metadata(skill_file: pathlib.Path) -> dict[str, str] | None:
    """Parse optional ``upstream:`` YAML frontmatter without external dependencies."""
    text = skill_file.read_text(encoding="utf-8")
    frontmatter = FRONTMATTER_RE.match(text)
    if not frontmatter:
        return None

    block = UPSTREAM_RE.search(frontmatter.group(1))
    if not block:
        return None

    metadata: dict[str, str] = {}
    for line in block.group(1).splitlines():
        key, separator, value = line.strip().partition(":")
        if separator:
            metadata[key] = _unquote(value)
    return metadata


def _commits_match(current_commit: str, remote_commit: str) -> bool:
    if remote_commit == current_commit:
        return True
    if (
        len(current_commit) >= COMMIT_PREFIX_MIN_LEN
        and re.fullmatch(r"[0-9a-fA-F]+", current_commit)
        and remote_commit.lower().startswith(current_commit.lower())
    ):
        return True
    return False


def check_skill(skill_file: pathlib.Path) -> UpdateResult:
    """Compare a skill's declared upstream commit against ``git ls-remote``."""
    skill = skill_file.parent.name
    metadata = read_upstream_metadata(skill_file)
    if metadata is None:
        return UpdateResult(skill, "no_upstream")

    repo = metadata.get("repo", "").strip()
    current_commit = metadata.get("commit", "").strip()
    branch = metadata.get("branch", "").strip()
    if not repo or not current_commit:
        return UpdateResult(
            skill,
            "error",
            current_commit,
            message="upstream metadata must include repo and commit",
        )

    repo_error = validate_repo_url(repo)
    if repo_error:
        return UpdateResult(skill, "error", current_commit, message=repo_error)

    branch_error = validate_branch_name(branch)
    if branch_error:
        return UpdateResult(skill, "error", current_commit, message=branch_error)

    ref = f"refs/heads/{branch}" if branch else "HEAD"
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_ALLOW_PROTOCOL"] = "https:ssh"
    try:
        completed = subprocess.run(
            ["git", "ls-remote", "--", repo, ref],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
            env=env,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        return UpdateResult(skill, "error", current_commit, message=str(exc))

    remote_commit = completed.stdout.split(maxsplit=1)[0] if completed.stdout.strip() else ""
    if not remote_commit:
        return UpdateResult(
            skill,
            "error",
            current_commit,
            message=f"no commit returned for {ref}",
        )

    status = "up_to_date" if _commits_match(current_commit, remote_commit) else "update_available"
    return UpdateResult(skill, status, current_commit, remote_commit)


def check_directory(
    skills_root: pathlib.Path,
    max_workers: int = MAX_WORKERS,
) -> list[UpdateResult]:
    """Check all ``*/SKILL.md`` files declaring upstream metadata under ``skills_root``."""
    if not skills_root.is_dir():
        raise NotADirectoryError(f"skills root not found: {skills_root}")

    direct = skills_root / "SKILL.md"
    skill_files = sorted(skills_root.glob("*/SKILL.md"))
    if direct.is_file():
        skill_files.insert(0, direct)

    candidates = [
        skill_file
        for skill_file in skill_files
        if read_upstream_metadata(skill_file) is not None
    ]
    if not candidates:
        return []

    bounded_workers = max(MIN_WORKERS, min(MAX_ALLOWED_WORKERS, max_workers))
    with ThreadPoolExecutor(max_workers=bounded_workers) as executor:
        return list(executor.map(check_skill, candidates))


def format_result(result: UpdateResult) -> str:
    """Format a single :class:`UpdateResult` as a one-line status string."""
    if result.status == "update_available":
        return (
            f"UPDATE_AVAILABLE {result.skill} "
            f"current={result.current_commit} upstream={result.remote_commit}"
        )
    if result.status == "up_to_date":
        return f"UP_TO_DATE {result.skill} commit={result.current_commit}"
    if result.status == "error":
        return f"ERROR {result.skill}: {result.message}"
    return f"NO_UPSTREAM {result.skill}"


def format_text(results: Iterable[UpdateResult], skills_root: pathlib.Path) -> str:
    """Format upstream results as plain text."""
    items = list(results)
    if not items:
        return f"No skills declare upstream metadata under {skills_root.name}"
    return "\n".join(format_result(item) for item in items)


def format_json(results: Iterable[UpdateResult]) -> str:
    """Format upstream results as indented JSON."""
    return json.dumps([asdict(item) for item in results], indent=2)
