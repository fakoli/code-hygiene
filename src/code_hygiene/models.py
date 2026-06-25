"""Shared data shapes for Code Hygiene modules."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


HIGH_SEVERITIES = {"high", "critical"}


@dataclass(frozen=True)
class Finding:
    """A normalized hygiene finding."""

    rule_id: str
    message: str
    file: str
    line: int = 1
    end_line: int | None = None
    col: int | None = None
    severity: str = "medium"
    confidence: float = 0.75
    span_hash: str | None = None
    language: str | None = None
    stale: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "Finding":
        rule_id = str(value.get("rule_id") or value.get("rule") or "")
        if not rule_id:
            raise ValueError("finding requires rule_id")
        return cls(
            rule_id=rule_id,
            message=str(value.get("message") or rule_id),
            file=str(value.get("file") or value.get("path") or ""),
            line=int(value.get("line") or 1),
            end_line=int(value["end_line"]) if value.get("end_line") is not None else None,
            col=int(value["col"]) if value.get("col") is not None else None,
            severity=str(value.get("severity") or "medium").lower(),
            confidence=float(value.get("confidence") if value.get("confidence") is not None else 0.75),
            span_hash=value.get("span_hash"),
            language=value.get("language"),
            stale=bool(value.get("stale", False)),
            metadata=dict(value.get("metadata") or {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "message": self.message,
            "file": self.file,
            "line": self.line,
            "end_line": self.end_line,
            "col": self.col,
            "severity": self.severity,
            "confidence": self.confidence,
            "span_hash": self.span_hash,
            "language": self.language,
            "stale": self.stale,
            "metadata": dict(self.metadata),
        }


def normalize_finding(value: Finding | Mapping[str, Any]) -> Finding:
    if isinstance(value, Finding):
        return value
    return Finding.from_mapping(value)
