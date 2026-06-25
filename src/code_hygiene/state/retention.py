"""Retention and size pruning for append-oriented JSONL state files."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterable


@dataclass(frozen=True)
class StateLimits:
    """Configurable safety limits for cached state."""

    max_file_bytes: int = 5 * 1024 * 1024
    max_records: int = 5_000
    max_record_bytes: int = 16 * 1024
    max_age_seconds: int = 30 * 24 * 60 * 60


def prune_jsonl(
    path: Path,
    limits: StateLimits,
    *,
    now: datetime | None = None,
) -> None:
    """Trim oldest JSONL records until age, record, and byte limits fit."""

    if not path.exists():
        return

    cutoff_now = now or datetime.now(timezone.utc)
    original_lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    records = list(_records_from_lines(original_lines))
    records = _drop_expired(records, limits, cutoff_now)
    if limits.max_records == 0:
        records = []
    elif limits.max_records > 0:
        records = records[-limits.max_records :]

    lines = [_record_to_line(record) for record in records]
    while lines and _total_bytes(lines) > limits.max_file_bytes:
        lines.pop(0)

    if lines != original_lines:
        _rewrite_lines(path, lines)


def compact_json_line(record: dict[str, object], limits: StateLimits) -> str:
    """Encode a record and trim the message field if one line is too large."""

    line = _record_to_line(record)
    if len(line.encode("utf-8")) <= limits.max_record_bytes:
        return line

    compacted = dict(record)
    message = compacted.get("message")
    if isinstance(message, str) and message:
        overhead = len(_record_to_line({**compacted, "message": ""}).encode("utf-8"))
        budget = max(0, limits.max_record_bytes - overhead - 4)
        compacted["message"] = message.encode("utf-8")[:budget].decode(
            "utf-8", errors="ignore"
        )
        line = _record_to_line(compacted)

    if len(line.encode("utf-8")) <= limits.max_record_bytes:
        return line

    minimal = {
        key: compacted.get(key)
        for key in (
            "schema",
            "ts",
            "kind",
            "host",
            "event",
            "tool",
            "repo",
            "file",
            "line",
            "rule_id",
            "severity",
            "confidence",
            "message",
            "correlation_hash",
        )
    }
    line = _record_to_line(minimal)
    drop_order = ["message", "correlation_hash", "confidence", "severity", "rule_id", "line", "file"]
    while len(line.encode("utf-8")) > limits.max_record_bytes and drop_order:
        minimal.pop(drop_order.pop(0), None)
        line = _record_to_line(minimal)
    return line


def _read_jsonl(path: Path) -> Iterable[dict[str, object]]:
    return _records_from_lines(path.read_text(encoding="utf-8").splitlines(keepends=True))


def _records_from_lines(lines: Iterable[str]) -> Iterable[dict[str, object]]:
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            yield value


def _drop_expired(
    records: list[dict[str, object]],
    limits: StateLimits,
    now: datetime,
) -> list[dict[str, object]]:
    if limits.max_age_seconds < 0:
        return records

    kept: list[dict[str, object]] = []
    for record in records:
        ts = record.get("ts")
        if not isinstance(ts, str):
            kept.append(record)
            continue
        parsed = _parse_ts(ts)
        if parsed is None or (now - parsed).total_seconds() <= limits.max_age_seconds:
            kept.append(record)
    return kept


def _parse_ts(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _record_to_line(record: dict[str, object]) -> str:
    return json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"


def _total_bytes(lines: list[str]) -> int:
    return sum(len(line.encode("utf-8")) for line in lines)


def _rewrite_lines(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        tmp.writelines(lines)
        tmp_path = Path(tmp.name)
    tmp_path.replace(path)
