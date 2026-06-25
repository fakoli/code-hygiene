import sys

from code_hygiene.adapters.linters import run_optional_tool


def test_missing_tool_is_skipped_without_error(monkeypatch):
    monkeypatch.setenv("PATH", "")

    result = run_optional_tool("definitely-missing-code-hygiene-tool", [])

    assert result.status == "skipped"
    assert result.returncode is None


def test_available_tool_runs_only_when_explicitly_invoked():
    result = run_optional_tool(sys.executable, ["-c", "print('adapter-ok')"])

    assert result.status == "passed"
    assert "adapter-ok" in result.stdout
