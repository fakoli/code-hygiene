from __future__ import annotations

import json
from pathlib import Path

from code_hygiene.state.paths import resolve_state_dir
from code_hygiene.state.retention import StateLimits
from code_hygiene.state.writer import JsonlStateWriter


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_state_dir_prefers_plugin_data_then_claude_then_repo_fallback(tmp_path: Path) -> None:
    plugin = tmp_path / "plugin-data"
    claude = tmp_path / "claude-data"
    repo = tmp_path / "repo"

    assert (
        resolve_state_dir(repo, {"PLUGIN_DATA": str(plugin), "CLAUDE_PLUGIN_DATA": str(claude)})
        == plugin
    )
    assert resolve_state_dir(repo, {"CLAUDE_PLUGIN_DATA": str(claude)}) == claude
    assert resolve_state_dir(repo, {}) == repo / ".code-hygiene" / "state"


def test_writer_appends_observation_metric_and_pending_records(tmp_path: Path) -> None:
    writer = JsonlStateWriter(tmp_path, limits=StateLimits(max_records=10))
    base = {
        "host": "codex",
        "event": "PostToolUse",
        "tool": "apply_patch",
        "repo": "example",
        "file": "src/example.py",
        "line": 10,
        "rule_id": "python.example",
        "severity": "medium",
        "confidence": 0.82,
        "message": "example smell",
        "span_hash": "span",
        "diff_hash": "diff",
    }

    writer.write_observation({**base, "source_snippet": "print('private')", "span": "print('private')"})
    writer.write_observation({**base, "line": 11})
    writer.write_metric({**base, "message": "hook completed", "elapsed_ms": 7})
    writer.write_pending({**base, "message": "queued", "reason": "scanner_unavailable"})

    observations = _read_jsonl(tmp_path / "events.jsonl")
    assert [record["line"] for record in observations] == [10, 11]
    assert observations[0]["host"] == "codex"
    assert observations[0]["event"] == "PostToolUse"
    assert observations[0]["tool"] == "apply_patch"
    assert observations[0]["repo"] == "example"
    assert observations[0]["rule_id"] == "python.example"
    assert observations[0]["severity"] == "medium"
    assert observations[0]["confidence"] == 0.82
    assert observations[0]["message"] == "example smell"
    assert observations[0]["span_hash"] == "span"
    assert observations[0]["diff_hash"] == "diff"
    assert "correlation_hash" in observations[0]
    assert "source_snippet" not in observations[0]
    assert observations[0]["span"] is None
    assert (tmp_path / "metrics.jsonl").exists()
    assert (tmp_path / "pending.jsonl").exists()
    assert not (tmp_path / "index.json").exists()
