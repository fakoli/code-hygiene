"""Fast scanners for a single changed file or source string."""

from __future__ import annotations

from pathlib import Path

from code_hygiene.rules import DEFAULT_CARDS_PATH, DEFAULT_INDEX_PATH, RuleCard, RuleIndex, load_rule_index

from . import lexical_rules, python_rules
from .types import Observation

EXTENSION_LANGUAGES = {".py": "python"}

__all__ = ["Observation", "infer_language", "scan_file", "scan_source"]


def scan_file(
    path: str | Path,
    *,
    language: str | None = None,
    cards_path: str | Path = DEFAULT_CARDS_PATH,
    index_path: str | Path = DEFAULT_INDEX_PATH,
    refresh_index: bool = False,
    rule_index: RuleIndex | None = None,
) -> list[Observation]:
    file_path = Path(path)
    return scan_source(
        file_path.read_text(encoding="utf-8"),
        file=str(file_path),
        language=language,
        cards_path=cards_path,
        index_path=index_path,
        refresh_index=refresh_index,
        rule_index=rule_index,
    )


def scan_source(
    source: str,
    *,
    file: str = "<string>",
    language: str | None = None,
    cards_path: str | Path = DEFAULT_CARDS_PATH,
    index_path: str | Path = DEFAULT_INDEX_PATH,
    refresh_index: bool = False,
    rule_index: RuleIndex | None = None,
) -> list[Observation]:
    index = rule_index or load_rule_index(
        cards_path=cards_path,
        index_path=index_path,
        allow_refresh=refresh_index,
    )
    language = language or infer_language(file)
    cards = _cards_for_scan(index, file=file, language=language)
    cards_by_detector = {card.detector: card for card in cards}

    observations = lexical_rules.detect(source, file=file, cards_by_detector=cards_by_detector)
    if language == "python":
        observations.extend(python_rules.detect(source, file=file, cards_by_detector=cards_by_detector))

    return sorted(observations, key=lambda item: (item.file, item.line, item.rule_id))


def infer_language(file: str | Path) -> str:
    return EXTENSION_LANGUAGES.get(Path(file).suffix.lower(), "neutral")


def _cards_for_scan(index: RuleIndex, *, file: str, language: str) -> tuple[RuleCard, ...]:
    rule_ids = set(index.rule_ids_for_language(language))
    rule_ids.update(index.rule_ids_for_path(file))
    return tuple(index.require(rule_id) for rule_id in sorted(rule_ids))
