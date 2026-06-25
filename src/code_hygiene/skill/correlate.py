"""Correlation between cached observations and current source files."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Iterable, Mapping
import hashlib
import os

from code_hygiene.models import Finding, normalize_finding


def span_hash(text: str) -> str:
    """Stable hash for a source span without storing the span itself."""

    normalized = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not normalized:
        normalized = text.strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def line_span_hash(path: Path, line: int, end_line: int | None = None) -> str | None:
    if line < 1 or not path.exists():
        return None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return None
    if line > len(lines):
        return None
    end = end_line or line
    return span_hash("\n".join(lines[line - 1 : end]))


def _parse_timestamp(value: object) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    text = str(value).replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _mtime(path: Path) -> datetime | None:
    try:
        return datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc)
    except OSError:
        return None


def correlate_observations(
    observations: Iterable[Finding | Mapping[str, object]],
    *,
    repo_root: str | Path = ".",
    drop_stale: bool = True,
) -> list[Finding]:
    """Keep observations whose hashed span still matches current source.

    If a span hash is found elsewhere in the same file, the finding is flagged
    stale rather than silently treated as current. If `drop_stale` is true, all
    stale or missing observations are omitted from the returned list.
    """

    root = Path(repo_root)
    correlated: list[Finding] = []
    for raw in observations:
        finding = normalize_finding(raw)
        path = root / finding.file
        timestamp = _parse_timestamp(finding.metadata.get("timestamp") if finding.metadata else None)
        file_mtime = _mtime(path)
        stale_reason: str | None = None

        if not path.exists():
            stale_reason = "missing-file"
        elif finding.span_hash:
            current_hash = line_span_hash(path, finding.line, finding.end_line)
            if current_hash != finding.span_hash:
                try:
                    hashes = [span_hash(line) for line in path.read_text(encoding="utf-8").splitlines()]
                except UnicodeDecodeError:
                    hashes = []
                stale_reason = "moved-span" if finding.span_hash in hashes else "span-mismatch"
        elif timestamp and file_mtime and file_mtime > timestamp:
            stale_reason = "timestamp-older-than-file"

        next_finding = finding
        if stale_reason:
            next_finding = replace(
                finding,
                stale=True,
                metadata={**dict(finding.metadata), "stale_reason": stale_reason},
            )
        if not next_finding.stale or not drop_stale:
            correlated.append(next_finding)
    return correlated


def relevant_rule_ids(findings: Iterable[Finding | Mapping[str, object]]) -> set[str]:
    return {normalize_finding(item).rule_id for item in findings}
