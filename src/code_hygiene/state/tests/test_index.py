import json

from code_hygiene.state.index import resolve_observations, write_index
from code_hygiene.state.writer import JsonlStateWriter


def test_index_resolves_observations_by_repo_file_and_span_hash(tmp_path):
    writer = JsonlStateWriter(tmp_path)
    writer.write_observation(
        {
            "repo": "repo",
            "file": "src/a.py",
            "span_hash": "abc",
            "rule_id": "rule.one",
            "severity": "low",
            "confidence": 0.8,
            "message": "message",
        }
    )

    index_path = write_index(tmp_path)

    assert json.loads(index_path.read_text(encoding="utf-8"))["records"] == 1
    resolved = resolve_observations(tmp_path, repo="repo", file="src/a.py", rule_id="rule.one", span_hash="abc")
    assert resolved[0]["rule_id"] == "rule.one"


def test_index_resolution_includes_rule_id_for_same_span(tmp_path):
    writer = JsonlStateWriter(tmp_path)
    for rule_id in ("rule.one", "rule.two"):
        writer.write_observation(
            {
                "repo": "repo",
                "file": "src/a.py",
                "span_hash": "same",
                "rule_id": rule_id,
                "severity": "low",
                "confidence": 0.8,
                "message": "message",
            }
        )
    write_index(tmp_path)

    resolved = resolve_observations(tmp_path, repo="repo", file="src/a.py", rule_id="rule.one", span_hash="same")
    assert [record["rule_id"] for record in resolved] == ["rule.one"]


def test_hook_entry_does_not_import_or_refresh_index():
    import code_hygiene.hook.entry as entry

    assert "state.index" not in entry.__loader__.get_source(entry.__name__)
