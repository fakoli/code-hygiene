"""Conservative behavior-preserving cleanup primitives."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable, Iterable
import tokenize
from io import StringIO


@dataclass(frozen=True)
class CleanupResult:
    file: str
    changed: bool
    reason: str


def clean_source_text(source: str) -> str:
    """Remove whitespace noise without altering Python semantics."""

    protected_lines = _string_token_lines(source)
    lines = source.splitlines()
    cleaned: list[str] = []
    blank_run = 0
    for line_number, line in enumerate(lines, start=1):
        protected = line_number in protected_lines
        next_line = line if protected else line.rstrip()
        if next_line:
            blank_run = 0
            cleaned.append(next_line)
        else:
            blank_run += 1
            if protected or blank_run <= 2:
                cleaned.append(next_line)
    return "\n".join(cleaned) + ("\n" if source.endswith("\n") else "")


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
        if behavior_check is None:
            results.append(CleanupResult(rel, False, "behavior-check-required"))
            continue
        if not behavior_check(path, before, after):
            results.append(CleanupResult(rel, False, "behavior-check-failed"))
            continue
        path.write_text(after, encoding="utf-8")
        results.append(CleanupResult(rel, True, "whitespace-only"))
    return results


def _string_token_lines(source: str) -> set[int]:
    protected: set[int] = set()
    try:
        tokens = tokenize.generate_tokens(StringIO(source).readline)
        for token in tokens:
            if token.type == tokenize.STRING:
                protected.update(range(token.start[0], token.end[0] + 1))
    except tokenize.TokenError:
        return set(range(1, len(source.splitlines()) + 1))
    return protected
