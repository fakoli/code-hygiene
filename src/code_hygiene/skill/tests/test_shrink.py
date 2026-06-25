from code_hygiene.skill.shrink import shrink_source


def test_shrink_requires_behavior_check_to_pass():
    source = "def value():\n\n\n\n    return 1\n"

    failed = shrink_source(source, behavior_check=lambda _old, _new: False)
    passed = shrink_source(source, behavior_check=lambda _old, _new: True)

    assert failed.success is False
    assert failed.changed is False
    assert passed.success is True
    assert passed.changed is True
    assert "return 1" in passed.source
