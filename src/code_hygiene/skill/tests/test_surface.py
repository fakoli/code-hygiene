from code_hygiene.skill.surface import surface_findings


def test_default_threshold_filters_low_confidence_medium_findings():
    findings = [
        {"rule_id": "x.low", "file": "a.py", "severity": "medium", "confidence": 0.74},
        {"rule_id": "x.keep", "file": "a.py", "severity": "medium", "confidence": 0.75},
    ]

    assert [f.rule_id for f in surface_findings(findings)] == ["x.keep"]


def test_high_severity_surfaces_at_lower_threshold_and_verbose_shows_all():
    findings = [
        {"rule_id": "x.high", "file": "a.py", "severity": "high", "confidence": 0.60},
        {"rule_id": "x.debug", "file": "a.py", "severity": "low", "confidence": 0.10},
    ]

    assert [f.rule_id for f in surface_findings(findings)] == ["x.high"]
    assert [f.rule_id for f in surface_findings(findings, verbose=True)] == ["x.high", "x.debug"]

