from __future__ import annotations

import io
import json
from pathlib import Path

import code_hygiene.hook.entry as hook_entry
from code_hygiene.hook.entry import main


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_hook_default_output_is_empty_when_queueing_pending_file(
    tmp_path: Path, monkeypatch
) -> None:
    repo = tmp_path / "repo"
    source_dir = repo / "src"
    source_dir.mkdir(parents=True)
    (repo / ".git").mkdir()
    (source_dir / "example.py").write_text("def example():\n    return 1\n", encoding="utf-8")
    state = tmp_path / "state"
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "apply_patch",
        "cwd": str(repo),
        "tool_input": {"file_path": "src/example.py"},
    }
    out = io.StringIO()
    err = io.StringIO()
    monkeypatch.setattr(hook_entry, "_load_scanner", lambda: None)

    code = main(
        stdin=io.StringIO(json.dumps(payload)),
        stdout=out,
        stderr=err,
        env={"PLUGIN_DATA": str(state), "PWD": str(repo)},
    )

    assert code == 0
    assert out.getvalue() == ""
    assert err.getvalue() == ""
    assert _read_jsonl(state / "pending.jsonl")[0]["file"] == "src/example.py"
    assert _read_jsonl(state / "metrics.jsonl")[0]["status"] == "pending"
