"""State path resolution for hook/cache data."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping

PLUGIN_DATA_ENV = "PLUGIN_DATA"
CLAUDE_PLUGIN_DATA_ENV = "CLAUDE_PLUGIN_DATA"
FALLBACK_STATE_DIR = Path(".code-hygiene") / "state"


def resolve_state_dir(
    repo_root: str | os.PathLike[str] | None = None,
    env: Mapping[str, str] | None = None,
) -> Path:
    """Resolve the directory used for Code Hygiene JSONL state."""

    values = env if env is not None else os.environ
    for key in (PLUGIN_DATA_ENV, CLAUDE_PLUGIN_DATA_ENV):
        value = values.get(key)
        if value:
            return Path(value).expanduser()

    root = Path(repo_root) if repo_root is not None else Path.cwd()
    return root / FALLBACK_STATE_DIR


def find_git_root(start: str | os.PathLike[str] | None = None) -> Path:
    """Find a git root by walking upward, falling back to ``start``."""

    current = Path(start or Path.cwd()).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return current


def repo_name(repo_root: str | os.PathLike[str]) -> str:
    """Return a compact repository display name from a root path."""

    return Path(repo_root).resolve().name
