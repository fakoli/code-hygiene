from code_hygiene.skill.idiom import check_python_idioms


def test_idiom_check_reports_python_clarity_issues():
    findings = check_python_idioms(
        "def add(value, seen=[]):\n    try:\n        return seen\n    except:\n        return []\n",
        file="demo.py",
    )

    assert {finding.rule_id for finding in findings} == {"py.mutable-default", "py.broad-except"}

