from code_hygiene.skill.report import build_report


def test_smell_report_is_read_only_and_honors_thresholds(tmp_path):
    marker = tmp_path / "marker.py"
    marker.write_text("x = 1\n", encoding="utf-8")

    report = build_report(
        [
            {"rule_id": "keep", "file": str(marker), "line": 1, "severity": "medium", "confidence": 0.80},
            {"rule_id": "drop", "file": str(marker), "line": 1, "severity": "medium", "confidence": 0.20},
        ]
    )

    assert "keep" in report
    assert "drop" not in report
    assert marker.read_text(encoding="utf-8") == "x = 1\n"

