"""Machine-readable shard result schema."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Mapping

from .packet import SHARD_OUTPUT_SCHEMA, HygienePacket, PacketValidationError

RESULT_SCHEMA_VERSION = 1
MERGED_OUTPUT_SCHEMA = "hygiene-merged-result-v1"
RESULT_STATUSES = frozenset({"completed", "failed", "blocked"})
VERIFICATION_STATUSES = frozenset({"passed", "failed", "skipped", "not_run"})
SEVERITIES = frozenset({"info", "low", "medium", "high", "critical"})


def _stable_digest(parts: Mapping[str, Any], *, prefix: str) -> str:
    payload = json.dumps(parts, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return f"{prefix}_{hashlib.sha256(payload.encode('utf-8')).hexdigest()[:16]}"


def stable_span_hash(
    file: str,
    line: int,
    end_line: int | None = None,
    column: int | None = None,
    end_column: int | None = None,
) -> str:
    return _stable_digest(
        {
            "file": file,
            "line": line,
            "end_line": end_line or line,
            "column": column,
            "end_column": end_column,
        },
        prefix="span",
    )


def stable_finding_id(repo: str, file: str, span_hash: str, rule_id: str) -> str:
    return _stable_digest(
        {"repo": repo, "file": file, "span_hash": span_hash, "rule_id": rule_id},
        prefix="finding",
    )


def _require_str(raw: Any, name: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise PacketValidationError(f"{name} must be a non-empty string")
    return raw.strip()


def _optional_str(raw: Any, name: str) -> str | None:
    if raw is None:
        return None
    return _require_str(raw, name)


def _non_negative_int(raw: Any, name: str) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 0:
        raise PacketValidationError(f"{name} must be a non-negative integer")
    return raw


def _positive_int(raw: Any, name: str) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool) or raw <= 0:
        raise PacketValidationError(f"{name} must be a positive integer")
    return raw


def _mapping(raw: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(raw, Mapping):
        raise PacketValidationError(f"{name} must be an object")
    return raw


def _list(raw: Any, name: str) -> list[Any]:
    if not isinstance(raw, list):
        raise PacketValidationError(f"{name} must be a list")
    return raw


@dataclass(frozen=True)
class Finding:
    """One mergeable hygiene finding."""

    repo: str
    file: str
    line: int
    rule_id: str
    severity: str
    confidence: float
    summary: str
    suggested_action: str
    end_line: int | None = None
    column: int | None = None
    end_column: int | None = None
    span_hash: str | None = None
    finding_id: str | None = None

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise PacketValidationError(f"severity must be one of {sorted(SEVERITIES)}")
        if not isinstance(self.confidence, (float, int)) or not 0 <= float(self.confidence) <= 1:
            raise PacketValidationError("confidence must be a number from 0 through 1")
        if self.end_line is not None and self.end_line < self.line:
            raise PacketValidationError("end_line cannot be before line")
        span = self.span_hash or stable_span_hash(
            self.file,
            self.line,
            self.end_line,
            self.column,
            self.end_column,
        )
        finding_id = self.finding_id or stable_finding_id(
            self.repo,
            self.file,
            span,
            self.rule_id,
        )
        object.__setattr__(self, "confidence", float(self.confidence))
        object.__setattr__(self, "end_line", self.end_line or self.line)
        object.__setattr__(self, "span_hash", span)
        object.__setattr__(self, "finding_id", finding_id)

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any], *, default_repo: str = "") -> "Finding":
        mapping = _mapping(raw, "finding")
        return cls(
            repo=_require_str(mapping.get("repo", default_repo), "finding.repo"),
            file=_require_str(mapping.get("file"), "finding.file"),
            line=_positive_int(mapping.get("line"), "finding.line"),
            end_line=mapping.get("end_line"),
            column=mapping.get("column"),
            end_column=mapping.get("end_column"),
            rule_id=_require_str(mapping.get("rule_id"), "finding.rule_id"),
            severity=_require_str(mapping.get("severity"), "finding.severity"),
            confidence=mapping.get("confidence"),
            summary=_require_str(mapping.get("summary"), "finding.summary"),
            suggested_action=_require_str(mapping.get("suggested_action"), "finding.suggested_action"),
            span_hash=mapping.get("span_hash"),
            finding_id=mapping.get("finding_id"),
        )

    @property
    def dedupe_key(self) -> tuple[str, str, str, str]:
        return (self.repo, self.file, self.span_hash or "", self.rule_id)

    def to_mapping(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "finding_id": self.finding_id,
            "repo": self.repo,
            "file": self.file,
            "line": self.line,
            "end_line": self.end_line,
            "rule_id": self.rule_id,
            "severity": self.severity,
            "confidence": self.confidence,
            "summary": self.summary,
            "suggested_action": self.suggested_action,
            "span_hash": self.span_hash,
        }
        if self.column is not None:
            payload["column"] = self.column
        if self.end_column is not None:
            payload["end_column"] = self.end_column
        return payload


@dataclass(frozen=True)
class Edit:
    file: str
    action: str
    summary: str

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "Edit":
        mapping = _mapping(raw, "edit")
        action = _require_str(mapping.get("action"), "edit.action")
        if action not in {"created", "modified", "deleted"}:
            raise PacketValidationError("edit.action must be created, modified, or deleted")
        return cls(
            file=_require_str(mapping.get("file"), "edit.file"),
            action=action,
            summary=_require_str(mapping.get("summary"), "edit.summary"),
        )

    def to_mapping(self) -> dict[str, Any]:
        return {"file": self.file, "action": self.action, "summary": self.summary}


@dataclass(frozen=True)
class VerificationRecord:
    status: str
    command: str | None = None
    summary: str | None = None
    elapsed_ms: int = 0

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "VerificationRecord":
        mapping = _mapping(raw, "verification")
        status = _require_str(mapping.get("status"), "verification.status")
        if status not in VERIFICATION_STATUSES:
            raise PacketValidationError(
                f"verification.status must be one of {sorted(VERIFICATION_STATUSES)}"
            )
        return cls(
            status=status,
            command=_optional_str(mapping.get("command"), "verification.command"),
            summary=_optional_str(mapping.get("summary"), "verification.summary"),
            elapsed_ms=_non_negative_int(mapping.get("elapsed_ms", 0), "verification.elapsed_ms"),
        )

    def to_mapping(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"status": self.status, "elapsed_ms": self.elapsed_ms}
        if self.command:
            payload["command"] = self.command
        if self.summary:
            payload["summary"] = self.summary
        return payload


@dataclass(frozen=True)
class ResultError:
    kind: str
    message: str
    transient: bool = False

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "ResultError":
        mapping = _mapping(raw, "error")
        transient = mapping.get("transient", False)
        if not isinstance(transient, bool):
            raise PacketValidationError("error.transient must be a boolean")
        return cls(
            kind=_require_str(mapping.get("kind"), "error.kind"),
            message=_require_str(mapping.get("message"), "error.message"),
            transient=transient,
        )

    def to_mapping(self) -> dict[str, Any]:
        return {"kind": self.kind, "message": self.message, "transient": self.transient}


@dataclass(frozen=True)
class Metrics:
    files_scanned: int = 0
    elapsed_ms: int = 0
    token_estimate: int = 0

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> "Metrics":
        mapping = {} if raw is None else _mapping(raw, "metrics")
        return cls(
            files_scanned=_non_negative_int(mapping.get("files_scanned", 0), "metrics.files_scanned"),
            elapsed_ms=_non_negative_int(mapping.get("elapsed_ms", 0), "metrics.elapsed_ms"),
            token_estimate=_non_negative_int(mapping.get("token_estimate", 0), "metrics.token_estimate"),
        )

    @classmethod
    def aggregate(cls, metrics: list["Metrics"]) -> "Metrics":
        return cls(
            files_scanned=sum(item.files_scanned for item in metrics),
            elapsed_ms=sum(item.elapsed_ms for item in metrics),
            token_estimate=sum(item.token_estimate for item in metrics),
        )

    def to_mapping(self) -> dict[str, int]:
        return {
            "files_scanned": self.files_scanned,
            "elapsed_ms": self.elapsed_ms,
            "token_estimate": self.token_estimate,
        }


@dataclass(frozen=True)
class ShardResult:
    schema: int
    run_id: str
    shard_id: str
    status: str
    target_paths: tuple[str, ...]
    findings: tuple[Finding, ...] = ()
    edits: tuple[Edit, ...] = ()
    verification: tuple[VerificationRecord, ...] = ()
    metrics: Metrics = field(default_factory=Metrics)
    output_schema: str = SHARD_OUTPUT_SCHEMA
    repo_root: str = ""
    errors: tuple[ResultError, ...] = ()

    def __post_init__(self) -> None:
        if self.schema != RESULT_SCHEMA_VERSION:
            raise PacketValidationError(f"result schema must be {RESULT_SCHEMA_VERSION}")
        if self.status not in RESULT_STATUSES:
            raise PacketValidationError(f"status must be one of {sorted(RESULT_STATUSES)}")
        if self.output_schema not in {SHARD_OUTPUT_SCHEMA, MERGED_OUTPUT_SCHEMA}:
            raise PacketValidationError("output_schema is not a supported hygiene result schema")

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "ShardResult":
        mapping = _mapping(raw, "result")
        repo_root = _require_str(mapping.get("repo_root", "."), "repo_root")
        target_paths = tuple(_require_str(item, "target_paths item") for item in _list(mapping.get("target_paths"), "target_paths"))
        return cls(
            schema=mapping.get("schema"),
            run_id=_require_str(mapping.get("run_id"), "run_id"),
            shard_id=_require_str(mapping.get("shard_id"), "shard_id"),
            status=_require_str(mapping.get("status"), "status"),
            target_paths=target_paths,
            findings=tuple(
                Finding.from_mapping(item, default_repo=repo_root)
                for item in _list(mapping.get("findings", []), "findings")
            ),
            edits=tuple(Edit.from_mapping(item) for item in _list(mapping.get("edits", []), "edits")),
            verification=tuple(
                VerificationRecord.from_mapping(item)
                for item in _list(mapping.get("verification", []), "verification")
            ),
            metrics=Metrics.from_mapping(mapping.get("metrics")),
            output_schema=_require_str(mapping.get("output_schema", SHARD_OUTPUT_SCHEMA), "output_schema"),
            repo_root=repo_root,
            errors=tuple(ResultError.from_mapping(item) for item in _list(mapping.get("errors", []), "errors")),
        )

    @classmethod
    def from_packet(
        cls,
        packet: HygienePacket,
        *,
        status: str = "completed",
        findings: tuple[Finding, ...] = (),
        edits: tuple[Edit, ...] = (),
        verification: tuple[VerificationRecord, ...] = (),
        metrics: Metrics | None = None,
        errors: tuple[ResultError, ...] = (),
    ) -> "ShardResult":
        return cls(
            schema=RESULT_SCHEMA_VERSION,
            run_id=packet.run_id,
            shard_id=packet.shard_id,
            status=status,
            target_paths=packet.target_paths,
            findings=findings,
            edits=edits,
            verification=verification,
            metrics=metrics or Metrics(),
            output_schema=packet.output_schema,
            repo_root=packet.repo_root,
            errors=errors,
        )

    def to_mapping(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema": self.schema,
            "run_id": self.run_id,
            "shard_id": self.shard_id,
            "repo_root": self.repo_root,
            "status": self.status,
            "target_paths": list(self.target_paths),
            "output_schema": self.output_schema,
            "findings": [finding.to_mapping() for finding in self.findings],
            "edits": [edit.to_mapping() for edit in self.edits],
            "verification": [record.to_mapping() for record in self.verification],
            "metrics": self.metrics.to_mapping(),
        }
        if self.errors:
            payload["errors"] = [error.to_mapping() for error in self.errors]
        return payload


def failed_result(packet: HygienePacket, message: str, *, kind: str = "worker", transient: bool = False) -> ShardResult:
    return ShardResult.from_packet(
        packet,
        status="failed",
        errors=(ResultError(kind=kind, message=message, transient=transient),),
    )


def blocked_result(packet: HygienePacket, message: str, *, kind: str = "write_isolation") -> ShardResult:
    return ShardResult.from_packet(
        packet,
        status="blocked",
        errors=(ResultError(kind=kind, message=message, transient=False),),
    )

