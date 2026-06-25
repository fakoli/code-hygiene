from __future__ import annotations

import io
import json
from pathlib import Path

from code_hygiene.hook.entry import main, run_hook


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_hook_routes_payload_observations_to_writer(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    state = tmp_path / "state"
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "apply_patch",
        "cwd": str(repo),
        "observations": [
            {
                "file": "src/example.py",
                "line": 12,
                "rule_id": "python.example",
                "severity": "medium",
                "confidence": 0.88,
                "message": "example finding",
                "span_hash": "span",
            }
        ],
    }

    result = run_hook(payload, env={"PLUGIN_DATA": str(state), "PWD": str(repo)})

    assert result.observations == 1
    events = _read_jsonl(state / "events.jsonl")
    assert events[0]["host"] == "codex"
    assert events[0]["event"] == "PostToolUse"
    assert events[0]["tool"] == "apply_patch"
    assert events[0]["repo"] == "repo"
    assert events[0]["file"] == "src/example.py"
    assert events[0]["rule_id"] == "python.example"
    assert (state / "metrics.jsonl").exists()


def test_main_is_quiet_and_successful_for_python_invocation(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    state = tmp_path / "state"
    payload = {"hook_event_name": "PostToolUse", "tool_name": "apply_patch", "cwd": str(repo)}
    out = io.StringIO()
    err = io.StringIO()

    code = main(
        stdin=io.StringIO(json.dumps(payload)),
        stdout=out,
        stderr=err,
        env={"PLUGIN_DATA": str(state), "PWD": str(repo)},
    )

    assert code == 0
    assert out.getvalue() == ""
    assert err.getvalue() == ""
    assert _read_jsonl(state / "metrics.jsonl")[0]["status"] == "no_files"


def test_hook_scans_changed_file_and_writes_observations(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    source_dir = repo / "src"
    source_dir.mkdir(parents=True)
    (repo / ".git").mkdir()
    (source_dir / "example.py").write_text(
        "try:\n    pass\nexcept Exception:\n    print('debug')\n",
        encoding="utf-8",
    )
    state = tmp_path / "state"
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "apply_patch",
        "cwd": str(repo),
        "tool_input": {"file_path": "src/example.py"},
    }

    result = run_hook(payload, env={"PLUGIN_DATA": str(state), "PWD": str(repo)})

    assert result.observations >= 1
    events = _read_jsonl(state / "events.jsonl")
    assert {event["rule_id"] for event in events} >= {"python.broad-except"}
    assert {event["file"] for event in events} == {"src/example.py"}


def test_hook_ignores_relative_paths_outside_repo(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    outside = tmp_path / "outside.py"
    outside.write_text("print('outside')\n", encoding="utf-8")
    state = tmp_path / "state"
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "apply_patch",
        "cwd": str(repo),
        "tool_input": {"file_path": "../outside.py"},
    }

    result = run_hook(payload, env={"PLUGIN_DATA": str(state), "PWD": str(repo)})

    assert result.files_considered == 0
    assert _read_jsonl(state / "metrics.jsonl")[0]["status"] == "no_files"


def test_hooks_manifest_has_strict_root_object() -> None:
    manifest = json.loads((Path(__file__).resolve().parents[4] / "hooks" / "hooks.json").read_text())
    assert set(manifest) == {"hooks"}
    hook = manifest["hooks"]["PostToolUse"][0]["hooks"][0]
    assert hook["type"] == "command"
    assert "code_hygiene.hook.entry" in hook["command"]
