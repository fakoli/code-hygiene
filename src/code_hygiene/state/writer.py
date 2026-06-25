"""Append-oriented JSONL writers for Code Hygiene hook state."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping, MutableMapping

from code_hygiene.state.paths import find_git_root, repo_name, resolve_state_dir
from code_hygiene.state.retention import StateLimits, compact_json_line, prune_jsonl

SCHEMA_VERSION = 1
OBSERVATIONS_FILE = "events.jsonl"
METRICS_FILE = "metrics.jsonl"
PENDING_FILE = "pending.jsonl"

BASE_FIELDS = (
    "host",
    "event",
    "tool",
    "repo",
    "git_root",
    "commit",
    "session_id",
    "span",
    "file",
    "line",
    "col",
    "end_line",
    "language",
    "rule_id",
    "rule_family",
    "severity",
    "confidence",
    "message",
    "span_hash",
    "diff_hash",
    "content_hash",
    "tool_call_hash",
    "correlation_hash",
    "source",
)

SNIPPET_FIELD_NAMES = {
    "after",
    "before",
    "code",
    "content",
    "line_text",
    "new_text",
    "old_text",
    "raw_source",
    "replacement",
    "snippet",
    "source_code",
    "source_snippet",
    "source_text",
    "span",
    "text",
}


class JsonlStateWriter:
    """Write observation, metric, and pending records to local JSONL state."""

    def __init__(
        self,
        state_dir: str | os.PathLike[str],
        *,
        limits: StateLimits | None = None,
        store_source_snippets: bool = False,
    ) -> None:
        self.state_dir = Path(state_dir)
        self.limits = limits or StateLimits()
        self.store_source_snippets = store_source_snippets

    @classmethod
    def from_environment(
        cls,
        *,
        repo_root: str | os.PathLike[str] | None = None,
        env: Mapping[str, str] | None = None,
        limits: StateLimits | None = None,
    ) -> "JsonlStateWriter":
        return cls(resolve_state_dir(repo_root=repo_root, env=env), limits=limits)

    def write_observation(self, record: Mapping[str, object]) -> dict[str, object]:
        return self._write(OBSERVATIONS_FILE, "observation", record)

    def write_metric(self, record: Mapping[str, object]) -> dict[str, object]:
        return self._write(METRICS_FILE, "metric", record)

    def write_pending(self, record: Mapping[str, object]) -> dict[str, object]:
        return self._write(PENDING_FILE, "pending", record)

    def _write(
        self,
        filename: str,
        kind: str,
        record: Mapping[str, object],
    ) -> dict[str, object]:
        normalized = normalize_record(
            record,
            kind=kind,
            store_source_snippets=self.store_source_snippets,
        )
        path = self.state_dir / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        line = compact_json_line(normalized, self.limits)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line)
        prune_jsonl(path, self.limits)
        return normalized


def normalize_record(
    record: Mapping[str, object],
    *,
    kind: str,
    store_source_snippets: bool = False,
    now: datetime | None = None,
) -> dict[str, object]:
    """Return a cache-safe record with stable core fields."""

    values: MutableMapping[str, object] = dict(record)
    if not store_source_snippets:
        values = _without_snippets(values)

    ts = values.pop("ts", None)
    if not isinstance(ts, str) or not ts:
        ts = _format_ts(now or datetime.now(timezone.utc))

    normalized: dict[str, object] = {
        "schema": SCHEMA_VERSION,
        "ts": ts,
        "kind": kind,
    }
    for field in BASE_FIELDS:
        normalized[field] = values.pop(field, None)

    if normalized["source"] is None:
        normalized["source"] = "hook-fast"
    if normalized["correlation_hash"] is None:
        normalized["correlation_hash"] = _correlation_hash(normalized)

    for key, value in values.items():
        normalized[key] = value
    return normalized


def base_context(
    *,
    host: str = "codex",
    event: str = "PostToolUse",
    tool: str | None = None,
    repo_root: str | os.PathLike[str] | None = None,
    session_id: str | None = None,
    commit: str | None = None,
) -> dict[str, object]:
    root = find_git_root(repo_root)
    return {
        "host": host,
        "event": event,
        "tool": tool,
        "repo": repo_name(root),
        "git_root": str(root),
        "commit": commit,
        "session_id": session_id,
    }


def _without_snippets(values: MutableMapping[str, object]) -> MutableMapping[str, object]:
    return {
        key: _scrub_snippet_value(value)
        for key, value in values.items()
        if _normalized_key(key) not in {_normalized_key(field) for field in SNIPPET_FIELD_NAMES}
    }


def _scrub_snippet_value(value: object) -> object:
    if isinstance(value, Mapping):
        return {
            key: _scrub_snippet_value(item)
            for key, item in value.items()
            if _normalized_key(str(key)) not in {_normalized_key(field) for field in SNIPPET_FIELD_NAMES}
        }
    if isinstance(value, list):
        return [_scrub_snippet_value(item) for item in value]
    return value


def _normalized_key(key: str) -> str:
    return key.replace("-", "").replace("_", "").lower()


def _correlation_hash(record: Mapping[str, object]) -> str:
    parts = [
        str(record.get(key) or "")
        for key in (
            "host",
            "event",
            "tool",
            "repo",
            "file",
            "line",
            "rule_id",
            "span_hash",
            "diff_hash",
            "content_hash",
            "message",
        )
    ]
    payload = "\0".join(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _format_ts(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _run_selftest() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        writer = JsonlStateWriter(tmp, limits=StateLimits(max_records=10))
        context = base_context(repo_root=Path.cwd(), tool="selftest")
        writer.write_observation(
            {
                **context,
                "file": "src/example.py",
                "line": 1,
                "rule_id": "python.example",
                "severity": "low",
                "confidence": 0.8,
                "message": "example",
                "source_snippet": "print('do not store')",
            }
        )
        writer.write_metric({**context, "message": "selftest", "elapsed_ms": 1})
        writer.write_pending({**context, "file": "src/example.py", "message": "queued"})
        observation = json.loads((Path(tmp) / OBSERVATIONS_FILE).read_text().splitlines()[0])
        assert observation["rule_id"] == "python.example"
        assert "source_snippet" not in observation
        assert (Path(tmp) / METRICS_FILE).exists()
        assert (Path(tmp) / PENDING_FILE).exists()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Code Hygiene JSONL state writer")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        _run_selftest()
        print("ok")
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
