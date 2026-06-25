"""Readable source reduction helpers."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Callable

from .cleanup import clean_source_text


@dataclass(frozen=True)
class ShrinkResult:
    source: str
    changed: bool
    success: bool
    reason: str
    before_lines: int
    after_lines: int


def shrink_source(
    source: str,
    *,
    behavior_check: Callable[[str, str], bool] | None = None,
) -> ShrinkResult:
    """Reduce whitespace surface only when readability and behavior are intact."""

    candidate = clean_source_text(source)
    before_lines = len(source.splitlines())
    after_lines = len(candidate.splitlines())
    if candidate == source:
        return ShrinkResult(source, False, True, "already-minimal-readable", before_lines, after_lines)
    if behavior_check is None:
        return ShrinkResult(source, False, False, "behavior-check-required", before_lines, before_lines)
    if not behavior_check(source, candidate):
        return ShrinkResult(source, False, False, "behavior-check-failed", before_lines, before_lines)
    return ShrinkResult(candidate, True, True, "readable-whitespace-reduction", before_lines, after_lines)
