"""Shared scanner result types."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from code_hygiene.rules import RuleCard


@dataclass(frozen=True)
class Observation:
    """A single fast scanner observation for a changed file or source string."""

    rule_id: str
    severity: str
    confidence: float
    file: str
    line: int
    message: str
    span_hash: str | None = None
    col: int | None = None
    end_line: int | None = None
    language: str | None = None
    rule_family: str | None = None

    def to_mapping(self) -> dict[str, object]:
        data: dict[str, object] = {
            "rule_id": self.rule_id,
            "severity": self.severity,
            "confidence": self.confidence,
            "file": self.file,
            "line": self.line,
            "message": self.message,
        }
        for key in ("span_hash", "col", "end_line", "language", "rule_family"):
            value = getattr(self, key)
            if value is not None:
                data[key] = value
        return data


def make_observation(
    card: RuleCard,
    *,
    file: str,
    line: int,
    span: str | None,
    col: int | None = None,
    end_line: int | None = None,
    message: str | None = None,
) -> Observation:
    return Observation(
        rule_id=card.rule_id,
        severity=card.severity,
        confidence=card.confidence,
        file=file,
        line=line,
        col=col,
        end_line=end_line,
        language=card.language,
        rule_family=card.rule_family,
        message=message or card.message,
        span_hash=hash_span(span) if span else None,
    )


def hash_span(span: str) -> str:
    normalized = "\n".join(line.strip() for line in span.splitlines() if line.strip())
    if not normalized:
        normalized = span.strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()
