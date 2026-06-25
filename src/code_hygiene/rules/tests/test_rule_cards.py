from pathlib import Path

from code_hygiene.rules import (
    DEFAULT_CARDS_PATH,
    build_index,
    load_cards,
    load_rule_index,
    refresh_rule_index,
)


def test_rule_cards_validate_and_build_constant_time_index():
    cards = load_cards(DEFAULT_CARDS_PATH)
    index = build_index(cards, cards_hash="test-hash", generated_from="cards.jsonl")

    assert index.get("python.broad-except").severity == "medium"
    assert index.require("python.mutable-default").language == "python"
    assert "python.broad-except" in index.rule_ids_for_language("python")
    assert "neutral.todo-comment" in index.rule_ids_for_language("python")
    assert "python.broad-except" in index.rule_ids_for_path("changed.py")
    assert "neutral.todo-comment" in index.rule_ids_for_path("changed.txt")


def test_load_index_without_refresh_does_not_write_missing_index(tmp_path):
    cards_path = tmp_path / "cards.jsonl"
    index_path = tmp_path / "index.json"
    cards_path.write_text(DEFAULT_CARDS_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    index = load_rule_index(cards_path=cards_path, index_path=index_path, allow_refresh=False)

    assert index.get("python.broad-except") is not None
    assert not index_path.exists()


def test_explicit_refresh_writes_loadable_index(tmp_path):
    cards_path = tmp_path / "cards.jsonl"
    index_path = tmp_path / "index.json"
    cards_path.write_text(DEFAULT_CARDS_PATH.read_text(encoding="utf-8"), encoding="utf-8")

    refreshed = refresh_rule_index(cards_path=cards_path, index_path=index_path)
    loaded = load_rule_index(cards_path=cards_path, index_path=index_path, allow_refresh=False)

    assert index_path.exists()
    assert loaded.cards_hash == refreshed.cards_hash
    assert loaded.require("python.debug-print").detector == "python.lexical.debug_print"


def test_example_fixture_is_valid_jsonl():
    cards = load_cards(Path("examples/rules.jsonl"))

    assert list(cards) == ["python.broad-except"]
