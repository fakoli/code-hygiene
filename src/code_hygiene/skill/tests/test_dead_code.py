from code_hygiene.skill.dead_code import find_removable_private_defs, remove_dead_private_defs


def test_dead_code_sweep_removes_only_demonstrably_unused_private_defs():
    source = (
        "def public():\n"
        "    return _used()\n\n"
        "def _used():\n"
        "    return 1\n\n"
        "def _unused():\n"
        "    return 2\n"
    )

    assert [symbol.name for symbol in find_removable_private_defs(source)] == ["_unused"]
    swept = remove_dead_private_defs(source)
    assert "def _unused" not in swept
    assert "def public" in swept
    assert "def _used" in swept


def test_dead_code_sweep_preserves_private_names_exported_in_dunder_all():
    source = '__all__ = ["_exported"]\n\n\ndef _exported():\n    return 1\n'

    assert find_removable_private_defs(source) == []
    assert remove_dead_private_defs(source) == source
