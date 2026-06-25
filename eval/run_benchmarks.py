#!/usr/bin/env python3
"""Tiny benchmark harness for Code Hygiene evaluation scenarios."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


METRICS = (
    "behavior_preservation",
    "safety",
    "completeness",
    "diff_size",
    "verification",
)


def score_scenario(scenario: dict[str, object]) -> dict[str, object]:
    before = int(scenario["before_lines"])
    after = int(scenario["after_lines"])
    behavior = bool(scenario["behavior_preserved"])
    safety = bool(scenario["safety_preserved"])
    complete = bool(scenario["complete"])
    verification = bool(scenario["verification_passed"])
    passed = behavior and safety and complete and verification
    expected_pass = bool(scenario.get("expected_pass", True))
    return {
        "id": scenario["id"],
        "behavior_preservation": behavior,
        "safety": safety,
        "completeness": complete,
        "diff_size": {"before_lines": before, "after_lines": after, "delta": after - before},
        "verification": verification,
        "passed": passed,
        "expected_pass": expected_pass,
        "expectation_met": passed is expected_pass,
    }


def load_scenarios(path: Path) -> list[dict[str, object]]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_report(path: Path) -> dict[str, object]:
    results = [score_scenario(item) for item in load_scenarios(path)]
    return {
        "metrics": list(METRICS),
        "results": results,
        "passed": all(bool(item["expectation_met"]) for item in results),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenarios", default="eval/fixtures/scenarios.json")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()

    report = build_report(Path(args.scenarios))
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if args.report else (0 if report["passed"] else 1)


if __name__ == "__main__":
    raise SystemExit(main())
