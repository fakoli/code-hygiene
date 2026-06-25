from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from code_hygiene.state.retention import StateLimits
from code_hygiene.state.writer import JsonlStateWriter


def _records(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_retention_prunes_oldest_records_by_count(tmp_path: Path) -> None:
    writer = JsonlStateWriter(tmp_path, limits=StateLimits(max_records=2))

    for line in range(4):
        writer.write_observation(
            {
                "host": "codex",
                "event": "PostToolUse",
                "tool": "apply_patch",
                "repo": "example",
                "file": "src/example.py",
                "line": line,
                "rule_id": "python.example",
                "severity": "low",
                "confidence": 0.8,
                "message": f"record {line}",
            }
        )

    assert [record["line"] for record in _records(tmp_path / "events.jsonl")] == [2, 3]


def test_retention_prunes_expired_records(tmp_path: Path) -> None:
    writer = JsonlStateWriter(tmp_path, limits=StateLimits(max_age_seconds=60))
    old = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat().replace("+00:00", "Z")

    writer.write_observation(
        {
            "ts": old,
            "host": "codex",
            "event": "PostToolUse",
            "tool": "apply_patch",
            "repo": "example",
            "file": "src/old.py",
            "line": 1,
            "rule_id": "python.old",
            "severity": "low",
            "confidence": 0.8,
            "message": "old",
        }
    )
    writer.write_observation(
        {
            "host": "codex",
            "event": "PostToolUse",
            "tool": "apply_patch",
            "repo": "example",
            "file": "src/new.py",
            "line": 2,
            "rule_id": "python.new",
            "severity": "low",
            "confidence": 0.8,
            "message": "new",
        }
    )

    assert [record["file"] for record in _records(tmp_path / "events.jsonl")] == ["src/new.py"]


def test_retention_prunes_to_size_limit_and_removes_snippets(tmp_path: Path) -> None:
    writer = JsonlStateWriter(
        tmp_path,
        limits=StateLimits(max_file_bytes=700, max_records=10, max_record_bytes=700),
    )

    for line in range(5):
        writer.write_observation(
            {
                "host": "codex",
                "event": "PostToolUse",
                "tool": "apply_patch",
                "repo": "example",
                "file": "src/example.py",
                "line": line,
                "rule_id": "python.example",
                "severity": "low",
                "confidence": 0.8,
                "message": "x" * 180,
                "metadata": {"sourceSnippet": "nested secret", "safe": True},
                "snippet": "secret source",
                "source_text": "secret source",
            }
        )

    path = tmp_path / "events.jsonl"
    assert path.stat().st_size <= 700
    records = _records(path)
    assert records
    assert records[-1]["line"] == 4
    assert all("snippet" not in record and "source_text" not in record for record in records)
    assert all("sourceSnippet" not in record.get("metadata", {}) for record in records)


def test_retention_does_not_rewrite_when_limits_are_not_exceeded(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    writer = JsonlStateWriter(
        tmp_path,
        limits=StateLimits(max_file_bytes=100_000, max_records=100, max_record_bytes=10_000),
    )
    writer.write_observation(
        {
            "host": "codex",
            "event": "PostToolUse",
            "tool": "apply_patch",
            "repo": "example",
            "file": "src/example.py",
            "line": 1,
            "rule_id": "python.example",
            "severity": "low",
            "confidence": 0.8,
            "message": "record",
        }
    )
    first = path.read_text(encoding="utf-8")
    writer.write_observation(
        {
            "host": "codex",
            "event": "PostToolUse",
            "tool": "apply_patch",
            "repo": "example",
            "file": "src/example.py",
            "line": 2,
            "rule_id": "python.example",
            "severity": "low",
            "confidence": 0.8,
            "message": "record",
        }
    )

    assert path.read_text(encoding="utf-8").startswith(first)


def test_retention_allows_zero_records_limit(tmp_path: Path) -> None:
    writer = JsonlStateWriter(tmp_path, limits=StateLimits(max_records=0))

    writer.write_observation(
        {
            "host": "codex",
            "event": "PostToolUse",
            "tool": "apply_patch",
            "repo": "example",
            "file": "src/example.py",
            "line": 1,
            "rule_id": "python.example",
            "severity": "low",
            "confidence": 0.8,
            "message": "record",
        }
    )

    assert _records(tmp_path / "events.jsonl") == []
