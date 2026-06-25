"""Compact JSONL rule-card schema and generated indexes."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Mapping

SCHEMA_VERSION = 1
INDEX_SCHEMA_VERSION = 1

DEFAULT_CARDS_PATH = Path(__file__).with_name("cards.jsonl")
DEFAULT_INDEX_PATH = Path(__file__).with_name("index.json")

SEVERITIES = {"low", "medium", "high"}
REQUIRED_FIELDS = {
    "schema",
    "rule_id",
    "language",
    "severity",
    "confidence",
    "rule_family",
    "detector",
    "message",
    "reference_keys",
    "reference_files",
}


class RuleCardError(ValueError):
    """Raised when a rule card or index fails validation."""


@dataclass(frozen=True)
class RuleCard:
    """One compact smell rule used by fast scanners and reference loading."""

    rule_id: str
    language: str
    severity: str
    confidence: float
    rule_family: str
    detector: str
    message: str
    reference_keys: tuple[str, ...]
    reference_files: tuple[str, ...]
    extensions: tuple[str, ...] = ()
    example_files: tuple[str, ...] = ()
    schema: int = SCHEMA_VERSION

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any], *, source: str = "<mapping>") -> "RuleCard":
        missing = sorted(REQUIRED_FIELDS - data.keys())
        if missing:
            raise RuleCardError(f"{source}: missing required field(s): {', '.join(missing)}")

        schema = data["schema"]
        if schema != SCHEMA_VERSION:
            raise RuleCardError(f"{source}: unsupported schema {schema!r}")

        rule_id = _required_string(data, "rule_id", source)
        language = _required_string(data, "language", source)
        severity = _required_string(data, "severity", source)
        if severity not in SEVERITIES:
            raise RuleCardError(f"{source}: severity must be one of {sorted(SEVERITIES)}")

        confidence = data["confidence"]
        if not isinstance(confidence, (int, float)) or isinstance(confidence, bool):
            raise RuleCardError(f"{source}: confidence must be a number")
        confidence = float(confidence)
        if confidence < 0 or confidence > 1:
            raise RuleCardError(f"{source}: confidence must be between 0 and 1")

        card = cls(
            schema=schema,
            rule_id=rule_id,
            language=language,
            severity=severity,
            confidence=confidence,
            rule_family=_required_string(data, "rule_family", source),
            detector=_required_string(data, "detector", source),
            message=_required_string(data, "message", source),
            reference_keys=_string_tuple(data, "reference_keys", source, require_non_empty=True),
            reference_files=_string_tuple(data, "reference_files", source, require_non_empty=True),
            extensions=_string_tuple(data, "extensions", source),
            example_files=_string_tuple(data, "example_files", source),
        )
        if not card.rule_id.startswith(f"{card.language}.") and card.language != "neutral":
            raise RuleCardError(f"{source}: rule_id should be namespaced by language")
        return card

    def to_mapping(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "schema": self.schema,
            "rule_id": self.rule_id,
            "language": self.language,
            "extensions": list(self.extensions),
            "severity": self.severity,
            "confidence": self.confidence,
            "rule_family": self.rule_family,
            "detector": self.detector,
            "message": self.message,
            "reference_keys": list(self.reference_keys),
            "reference_files": list(self.reference_files),
        }
        if self.example_files:
            data["example_files"] = list(self.example_files)
        return data


@dataclass(frozen=True)
class RuleIndex:
    """Generated constant-time lookup index for rule cards."""

    cards: Mapping[str, RuleCard]
    by_language: Mapping[str, tuple[str, ...]]
    by_extension: Mapping[str, tuple[str, ...]]
    by_detector: Mapping[str, tuple[str, ...]]
    cards_hash: str
    generated_from: str
    schema: int = INDEX_SCHEMA_VERSION

    def get(self, rule_id: str) -> RuleCard | None:
        return self.cards.get(rule_id)

    def require(self, rule_id: str) -> RuleCard:
        card = self.get(rule_id)
        if card is None:
            raise KeyError(rule_id)
        return card

    def rule_ids_for_language(self, language: str, *, include_neutral: bool = True) -> tuple[str, ...]:
        rule_ids = list(self.by_language.get(language, ()))
        if include_neutral and language != "neutral":
            rule_ids.extend(self.by_language.get("neutral", ()))
        return tuple(dict.fromkeys(rule_ids))

    def rule_ids_for_path(self, path: str | Path) -> tuple[str, ...]:
        suffix = Path(path).suffix.lower()
        rule_ids = list(self.by_extension.get(suffix, ()))
        rule_ids.extend(self.by_extension.get("*", ()))
        return tuple(dict.fromkeys(rule_ids))

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any], *, source: str = "<index>") -> "RuleIndex":
        schema = data.get("schema")
        if schema != INDEX_SCHEMA_VERSION:
            raise RuleCardError(f"{source}: unsupported index schema {schema!r}")
        raw_rules = data.get("rules")
        if not isinstance(raw_rules, dict):
            raise RuleCardError(f"{source}: rules must be an object")
        cards = {
            rule_id: RuleCard.from_mapping(raw_card, source=f"{source}:{rule_id}")
            for rule_id, raw_card in raw_rules.items()
        }
        return cls(
            schema=schema,
            cards=cards,
            by_language=_tuple_mapping(data, "by_language", source),
            by_extension=_tuple_mapping(data, "by_extension", source),
            by_detector=_tuple_mapping(data, "by_detector", source),
            cards_hash=_required_string(data, "cards_hash", source),
            generated_from=_required_string(data, "generated_from", source),
        )

    def to_mapping(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "generated_from": self.generated_from,
            "cards_hash": self.cards_hash,
            "rules": {rule_id: self.cards[rule_id].to_mapping() for rule_id in sorted(self.cards)},
            "by_language": _sorted_mapping(self.by_language),
            "by_extension": _sorted_mapping(self.by_extension),
            "by_detector": _sorted_mapping(self.by_detector),
        }


def load_cards(path: str | Path = DEFAULT_CARDS_PATH) -> dict[str, RuleCard]:
    """Load and validate rule cards from compact JSONL."""

    cards_path = Path(path)
    cards: dict[str, RuleCard] = {}
    with cards_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RuleCardError(f"{cards_path}:{line_number}: invalid JSON: {exc.msg}") from exc
            card = RuleCard.from_mapping(data, source=f"{cards_path}:{line_number}")
            if card.rule_id in cards:
                raise RuleCardError(f"{cards_path}:{line_number}: duplicate rule_id {card.rule_id}")
            cards[card.rule_id] = card
    if not cards:
        raise RuleCardError(f"{cards_path}: no rule cards found")
    return cards


def validate_cards(path: str | Path = DEFAULT_CARDS_PATH) -> dict[str, RuleCard]:
    """Validate cards and return them keyed by rule id."""

    return load_cards(path)


def build_index(
    cards: Mapping[str, RuleCard] | Iterable[RuleCard],
    *,
    cards_hash: str = "",
    generated_from: str = "",
) -> RuleIndex:
    if isinstance(cards, Mapping):
        card_values = list(cards.values())
    else:
        card_values = list(cards)

    by_language: dict[str, list[str]] = {}
    by_extension: dict[str, list[str]] = {}
    by_detector: dict[str, list[str]] = {}
    card_map = {card.rule_id: card for card in card_values}

    for card in card_values:
        by_language.setdefault(card.language, []).append(card.rule_id)
        by_detector.setdefault(card.detector, []).append(card.rule_id)
        for extension in card.extensions:
            by_extension.setdefault(extension.lower(), []).append(card.rule_id)

    return RuleIndex(
        cards=card_map,
        by_language={key: tuple(sorted(set(values))) for key, values in by_language.items()},
        by_extension={key: tuple(sorted(set(values))) for key, values in by_extension.items()},
        by_detector={key: tuple(sorted(set(values))) for key, values in by_detector.items()},
        cards_hash=cards_hash,
        generated_from=generated_from,
    )


def load_rule_index(
    *,
    cards_path: str | Path = DEFAULT_CARDS_PATH,
    index_path: str | Path = DEFAULT_INDEX_PATH,
    allow_refresh: bool = False,
) -> RuleIndex:
    """Load an index, rebuilding on disk only when explicitly allowed."""

    cards_path = Path(cards_path)
    index_path = Path(index_path)
    cards_hash = file_sha256(cards_path)

    if index_path.exists():
        with index_path.open("r", encoding="utf-8") as handle:
            index = RuleIndex.from_mapping(json.load(handle), source=str(index_path))
        if index.cards_hash == cards_hash:
            return index
        if allow_refresh:
            return refresh_rule_index(cards_path=cards_path, index_path=index_path)

    if allow_refresh:
        return refresh_rule_index(cards_path=cards_path, index_path=index_path)

    return build_index(
        load_cards(cards_path),
        cards_hash=cards_hash,
        generated_from=str(cards_path),
    )


def refresh_rule_index(
    *,
    cards_path: str | Path = DEFAULT_CARDS_PATH,
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> RuleIndex:
    """Build and write the generated rule index for explicit maintenance runs."""

    cards_path = Path(cards_path)
    index_path = Path(index_path)
    index = build_index(
        load_cards(cards_path),
        cards_hash=file_sha256(cards_path),
        generated_from=str(cards_path),
    )
    index_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = index_path.with_suffix(index_path.suffix + ".tmp")
    tmp_path.write_text(
        json.dumps(index.to_mapping(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp_path.replace(index_path)
    return index


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 64), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _required_string(data: Mapping[str, Any], key: str, source: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise RuleCardError(f"{source}: {key} must be a non-empty string")
    return value


def _string_tuple(
    data: Mapping[str, Any],
    key: str,
    source: str,
    *,
    require_non_empty: bool = False,
) -> tuple[str, ...]:
    if key not in data:
        value = []
    else:
        value = data[key]
    if value is None:
        value = []
    if not isinstance(value, list):
        raise RuleCardError(f"{source}: {key} must be a list of strings")
    if require_non_empty and not value:
        raise RuleCardError(f"{source}: {key} must not be empty")
    if not all(isinstance(item, str) and item for item in value):
        raise RuleCardError(f"{source}: {key} must contain only non-empty strings")
    return tuple(value)


def _tuple_mapping(data: Mapping[str, Any], key: str, source: str) -> dict[str, tuple[str, ...]]:
    raw = data.get(key)
    if not isinstance(raw, dict):
        raise RuleCardError(f"{source}: {key} must be an object")
    result: dict[str, tuple[str, ...]] = {}
    for group, values in raw.items():
        if not isinstance(group, str) or not isinstance(values, list):
            raise RuleCardError(f"{source}: {key} entries must map strings to lists")
        if not all(isinstance(value, str) for value in values):
            raise RuleCardError(f"{source}: {key}.{group} must contain only strings")
        result[group] = tuple(values)
    return result


def _sorted_mapping(mapping: Mapping[str, Iterable[str]]) -> dict[str, list[str]]:
    return {key: sorted(set(values)) for key, values in sorted(mapping.items())}
