"""Load only Markdown references relevant to matched rules or languages."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Mapping

from code_hygiene.rules import DEFAULT_CARDS_PATH, DEFAULT_INDEX_PATH, RuleCard, RuleIndex, load_rule_index

DEFAULT_MARKDOWN_DIR = Path(__file__).with_name("markdown")


@dataclass(frozen=True)
class ReferenceDocument:
    key: str
    path: Path
    content: str


@dataclass(frozen=True)
class ReferenceBundle:
    cards: Mapping[str, RuleCard]
    documents: Mapping[str, ReferenceDocument]

    def document_text(self) -> str:
        return "\n\n".join(document.content for _, document in sorted(self.documents.items()))


def load_references(
    *,
    rule_ids: Iterable[str] = (),
    languages: Iterable[str] = (),
    cards_path: str | Path = DEFAULT_CARDS_PATH,
    index_path: str | Path = DEFAULT_INDEX_PATH,
    markdown_dir: str | Path = DEFAULT_MARKDOWN_DIR,
    rule_index: RuleIndex | None = None,
    allow_refresh: bool = False,
) -> ReferenceBundle:
    """Load Markdown for selected rules and languages only.

    Calling this with no rule ids and no languages returns an empty bundle and
    does not inspect the Markdown directory.
    """

    requested_rule_ids = tuple(dict.fromkeys(rule_ids))
    requested_languages = tuple(dict.fromkeys(languages))
    if not requested_rule_ids and not requested_languages:
        return ReferenceBundle(cards={}, documents={})

    index = rule_index or load_rule_index(
        cards_path=cards_path,
        index_path=index_path,
        allow_refresh=allow_refresh,
    )
    selected_ids = set(requested_rule_ids)
    for language in requested_languages:
        selected_ids.update(index.rule_ids_for_language(language, include_neutral=False))

    selected_cards = {
        rule_id: index.require(rule_id)
        for rule_id in sorted(selected_ids)
    }

    selected_files: set[str] = set()
    for card in selected_cards.values():
        selected_files.update(card.reference_files)
        if card.rule_id in requested_rule_ids:
            selected_files.update(card.example_files)
    for language in requested_languages:
        selected_files.add(f"languages/{language}.md")

    base_dir = Path(markdown_dir)
    documents = {
        relative_path: _load_document(base_dir, relative_path)
        for relative_path in sorted(selected_files)
        if relative_path
    }
    return ReferenceBundle(cards=selected_cards, documents=documents)


def _load_document(base_dir: Path, relative_path: str) -> ReferenceDocument:
    path = base_dir / relative_path
    return ReferenceDocument(
        key=relative_path,
        path=path,
        content=path.read_text(encoding="utf-8"),
    )
