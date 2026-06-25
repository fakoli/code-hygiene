from code_hygiene.refs.loader import load_references


def test_refs_loader_loads_only_requested_rule_references():
    loaded = load_references(rule_ids={"python.broad-except"})

    assert "python.broad-except" in loaded.cards
    assert "python.mutable-default" not in loaded.cards
    assert any("broad" in key for key in loaded.documents)
