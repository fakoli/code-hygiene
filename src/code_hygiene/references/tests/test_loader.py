import json

from code_hygiene.references import load_references


def _write_card(handle, *, rule_id, language, reference_file, example_file=None):
    card = {
        "schema": 1,
        "rule_id": rule_id,
        "language": language,
        "extensions": [".py"] if language == "python" else ["*"],
        "severity": "medium",
        "confidence": 0.8,
        "rule_family": "test",
        "detector": f"{language}.test",
        "message": f"{rule_id} message",
        "reference_keys": [rule_id],
        "reference_files": [reference_file],
    }
    if example_file:
        card["example_files"] = [example_file]
    handle.write(json.dumps(card) + "\n")


def _fixture(tmp_path):
    cards_path = tmp_path / "cards.jsonl"
    refs_dir = tmp_path / "refs"
    (refs_dir / "rules").mkdir(parents=True)
    (refs_dir / "examples").mkdir()
    (refs_dir / "languages").mkdir()
    with cards_path.open("w", encoding="utf-8") as handle:
        _write_card(
            handle,
            rule_id="python.broad-except",
            language="python",
            reference_file="rules/broad.md",
            example_file="examples/broad.md",
        )
        _write_card(
            handle,
            rule_id="python.mutable-default",
            language="python",
            reference_file="rules/mutable.md",
        )
        _write_card(
            handle,
            rule_id="neutral.todo-comment",
            language="neutral",
            reference_file="rules/todo.md",
        )
    (refs_dir / "rules" / "broad.md").write_text("broad reference", encoding="utf-8")
    (refs_dir / "examples" / "broad.md").write_text("broad example", encoding="utf-8")
    (refs_dir / "rules" / "mutable.md").write_text("mutable reference", encoding="utf-8")
    (refs_dir / "rules" / "todo.md").write_text("todo reference", encoding="utf-8")
    (refs_dir / "languages" / "python.md").write_text("python language notes", encoding="utf-8")
    (refs_dir / "languages" / "neutral.md").write_text("neutral language notes", encoding="utf-8")
    return cards_path, refs_dir


def test_no_requested_rule_or_language_loads_no_markdown(tmp_path):
    bundle = load_references(
        cards_path=tmp_path / "missing-cards.jsonl",
        markdown_dir=tmp_path / "missing-refs",
    )

    assert bundle.cards == {}
    assert bundle.documents == {}


def test_rule_request_loads_only_that_rule_reference_and_examples(tmp_path):
    cards_path, refs_dir = _fixture(tmp_path)

    bundle = load_references(
        rule_ids=["python.broad-except"],
        cards_path=cards_path,
        index_path=tmp_path / "index.json",
        markdown_dir=refs_dir,
    )

    assert set(bundle.cards) == {"python.broad-except"}
    assert set(bundle.documents) == {"examples/broad.md", "rules/broad.md"}
    assert "mutable reference" not in bundle.document_text()
    assert "todo reference" not in bundle.document_text()


def test_language_request_loads_language_specific_rules_without_neutral_rules(tmp_path):
    cards_path, refs_dir = _fixture(tmp_path)

    bundle = load_references(
        languages=["python"],
        cards_path=cards_path,
        index_path=tmp_path / "index.json",
        markdown_dir=refs_dir,
    )

    assert set(bundle.cards) == {"python.broad-except", "python.mutable-default"}
    assert "languages/python.md" in bundle.documents
    assert "rules/todo.md" not in bundle.documents
