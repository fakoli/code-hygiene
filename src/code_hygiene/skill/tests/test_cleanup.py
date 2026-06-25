from pathlib import Path

import pytest

from code_hygiene.skill.cleanup import clean_source_text, cleanup_files


def _exec_result(source: str) -> int:
    namespace: dict[str, object] = {}
    exec(source, namespace)
    return namespace["value"]()  # type: ignore[index,operator]


def test_cleanup_preserves_fixture_behavior(tmp_path):
    path = tmp_path / "sample.py"
    before = "def value():    \n\n\n    return 3\n"
    path.write_text(before, encoding="utf-8")

    def check(_: Path, old: str, new: str) -> bool:
        return _exec_result(old) == _exec_result(new)

    result = cleanup_files(["sample.py"], root=tmp_path, scope=["sample.py"], behavior_check=check)

    assert result[0].changed is True
    assert _exec_result(path.read_text(encoding="utf-8")) == 3


def test_cleanup_requires_behavior_check_before_writing(tmp_path):
    path = tmp_path / "sample.py"
    path.write_text("def value():    \n    return 3\n", encoding="utf-8")

    result = cleanup_files(["sample.py"], root=tmp_path, scope=["sample.py"])

    assert result[0].changed is False
    assert result[0].reason == "behavior-check-required"
    assert path.read_text(encoding="utf-8") == "def value():    \n    return 3\n"


def test_cleanup_preserves_triple_quoted_string_content():
    source = 'def value():\n    return """a  \n\n\nb"""\n'

    assert clean_source_text(source) == source


def test_cleanup_refuses_files_outside_scope(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")

    with pytest.raises(ValueError):
        cleanup_files(["a.py"], root=tmp_path, scope=[])
