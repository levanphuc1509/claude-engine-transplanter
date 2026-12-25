"""Read-only X-Ray scanner and upstream tracker for portable AI agent skills."""

from .scanner import (
    DEFAULT_MAX_FILE_BYTES,
    PORTABLE_MCP_TARGETS,
    EngineCandidate,
    ScanReport,
    format_json as format_scan_json,
    format_markdown,
    scan_repo,
)
from .upstream import (
    MAX_WORKERS,
    UpdateResult,
    check_directory,
    check_skill,
    read_upstream_metadata,
    validate_branch_name,
    validate_repo_url,
)

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_MAX_FILE_BYTES",
    "MAX_WORKERS",
    "PORTABLE_MCP_TARGETS",
    "EngineCandidate",
    "ScanReport",
    "UpdateResult",
    "__version__",
    "check_directory",
    "check_skill",
    "format_markdown",
    "format_scan_json",
    "read_upstream_metadata",
    "scan_repo",
    "validate_branch_name",
    "validate_repo_url",
]
