from datetime import datetime, timezone

from code_hygiene.skill.correlate import correlate_observations, span_hash


def test_correlates_matching_span_hash(tmp_path):
    source = "def run():\n    return 1\n"
    path = tmp_path / "demo.py"
    path.write_text(source, encoding="utf-8")

    findings = correlate_observations(
        [
            {
                "rule_id": "py.demo",
                "file": "demo.py",
                "line": 2,
                "span_hash": span_hash("    return 1"),
                "metadata": {"timestamp": datetime.now(timezone.utc).isoformat()},
            }
        ],
        repo_root=tmp_path,
    )

    assert len(findings) == 1
    assert findings[0].stale is False


def test_flags_moved_or_mismatched_spans_as_stale(tmp_path):
    path = tmp_path / "demo.py"
    original_hash = span_hash("    return 1")
    path.write_text("def run():\n    x = 0\n    return 1\n", encoding="utf-8")

    findings = correlate_observations(
        [{"rule_id": "py.demo", "file": "demo.py", "line": 2, "span_hash": original_hash}],
        repo_root=tmp_path,
        drop_stale=False,
    )

    assert findings[0].stale is True
    assert findings[0].metadata["stale_reason"] == "moved-span"
    assert correlate_observations([findings[0].to_dict()], repo_root=tmp_path) == []

