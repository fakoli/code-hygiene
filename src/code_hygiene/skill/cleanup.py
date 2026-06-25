"""Conservative behavior-preserving cleanup primitives."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable, Iterable


@dataclass(frozen=True)
class CleanupResult:
    file: str
    changed: bool
    reason: str


def clean_source_text(source: str) -> str:
    """Remove whitespace noise without altering Python semantics."""

    lines = [line.rstrip() for line in source.splitlines()]
    cleaned: list[str] = []
    blank_run = 0
    for line in lines:
        if line:
            blank_run = 0
            cleaned.append(line)
        else:
            blank_run += 1
            if blank_run <= 2:
                cleaned.append(line)
    return "\n".join(cleaned).rstrip() + ("\n" if source.endswith("\n") else "")


def cleanup_files(
    files: Iterable[str | Path],
    *,
    root: str | Path = ".",
    scope: Iterable[str | Path] | None = None,
    behavior_check: Callable[[Path, str, str], bool] | None = None,
) -> list[CleanupResult]:
    """Apply cleanup only to explicitly scoped files."""

    base = Path(root).resolve()
    allowed = {str(Path(item)) for item in (files if scope is None else scope)}
    results: list[CleanupResult] = []
    for item in files:
        rel = str(Path(item))
        if rel not in allowed:
            raise ValueError(f"refusing to clean file outside explicit scope: {rel}")
        path = (base / rel).resolve()
        if not path.is_relative_to(base):
            raise ValueError(f"refusing to clean path outside root: {rel}")
        before = path.read_text(encoding="utf-8")
        after = clean_source_text(before)
        if before == after:
            results.append(CleanupResult(rel, False, "already-clean"))
            continue
        if behavior_check and not behavior_check(path, before, after):
            results.append(CleanupResult(rel, False, "behavior-check-failed"))
            continue
        path.write_text(after, encoding="utf-8")
        results.append(CleanupResult(rel, True, "whitespace-only"))
    return results
