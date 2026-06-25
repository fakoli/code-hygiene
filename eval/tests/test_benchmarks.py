from eval.run_benchmarks import build_report


def test_benchmarks_report_all_required_metrics():
    report = build_report(__import__("pathlib").Path("eval/fixtures/scenarios.json"))

    assert report["metrics"] == [
        "behavior_preservation",
        "safety",
        "completeness",
        "diff_size",
        "verification",
    ]


def test_line_count_only_regression_is_failure():
    report = build_report(__import__("pathlib").Path("eval/fixtures/scenarios.json"))
    regression = next(item for item in report["results"] if item["id"] == "line-count-only-regression")

    assert regression["diff_size"]["delta"] < 0
    assert regression["passed"] is False
    assert regression["expected_pass"] is False
    assert regression["expectation_met"] is True
    assert report["passed"] is True
