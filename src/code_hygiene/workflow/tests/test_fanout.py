from code_hygiene.workflow.fanout import resolve_concurrency


def test_workflow_fanout_uses_default_concurrency():
    assert resolve_concurrency(None) == 6
    assert resolve_concurrency(3) == 3

