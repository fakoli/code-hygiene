from pathlib import Path

import pytest

from code_hygiene.skill.cleanup import cleanup_files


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


def test_cleanup_refuses_files_outside_scope(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")

    with pytest.raises(ValueError):
        cleanup_files(["a.py"], root=tmp_path, scope=[])

