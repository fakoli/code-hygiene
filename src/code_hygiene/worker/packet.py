"""Shard packet schema and write-isolation validation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import Any, Mapping

PACKET_SCHEMA_VERSION = 1
SHARD_OUTPUT_SCHEMA = "hygiene-shard-result-v1"
PACKET_MODES = frozenset({"report", "fix", "shrink", "verify"})
WRITE_CAPABLE_MODES = frozenset({"fix", "shrink"})
ISOLATION_KINDS = frozenset({"none", "worktree", "temp_checkout", "cloud_task", "host"})

_IDENTIFIER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")


class PacketValidationError(ValueError):
    """Raised when a shard packet does not match the worker contract."""


class WriteIsolationError(PacketValidationError):
    """Raised when a write-capable packet is missing isolation or approval."""


def _require_mapping(raw: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(raw, Mapping):
        raise PacketValidationError(f"{name} must be an object")
    return raw


def _require_str(raw: Any, name: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise PacketValidationError(f"{name} must be a non-empty string")
    return raw.strip()


def _require_bool(raw: Any, name: str) -> bool:
    if not isinstance(raw, bool):
        raise PacketValidationError(f"{name} must be a boolean")
    return raw


def _require_positive_int(raw: Any, name: str) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool) or raw <= 0:
        raise PacketValidationError(f"{name} must be a positive integer")
    return raw


def _validate_identifier(raw: str, name: str) -> str:
    value = _require_str(raw, name)
    if not _IDENTIFIER_RE.match(value):
        raise PacketValidationError(f"{name} contains unsupported characters: {value!r}")
    return value


def _validate_target_path(raw: Any) -> str:
    value = _require_str(raw, "target_paths item").replace("\\", "/")
    if "\0" in value:
        raise PacketValidationError("target_paths cannot contain NUL bytes")
    if value != ".":
        path = PurePosixPath(value)
        if path.is_absolute() or ".." in path.parts:
            raise PacketValidationError(
                f"target_paths must be repo-relative and cannot traverse parents: {value!r}"
            )
    return value.rstrip("/") or "."


def _str_list(raw: Any, name: str, *, path_items: bool = False) -> tuple[str, ...]:
    if not isinstance(raw, list) or not raw:
        raise PacketValidationError(f"{name} must be a non-empty list")
    values = tuple(_validate_target_path(item) if path_items else _require_str(item, name) for item in raw)
    if len(set(values)) != len(values):
        raise PacketValidationError(f"{name} cannot contain duplicates")
    return values


@dataclass(frozen=True)
class Isolation:
    """Host-provided isolation for a write-capable shard run."""

    kind: str = "none"
    root: str | None = None
    id: str | None = None
    provided_by: str | None = None
    writable: bool = True
    metadata: Mapping[str, Any] = field(default_factory=dict)
    trusted: bool = field(default=False, repr=False, compare=False)

    @property
    def available(self) -> bool:
        return self.kind != "none"

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> "Isolation":
        if raw is None:
            return cls()
        mapping = _require_mapping(raw, "isolation")
        kind = _require_str(mapping.get("kind", "none"), "isolation.kind")
        if kind not in ISOLATION_KINDS:
            raise PacketValidationError(
                f"isolation.kind must be one of {sorted(ISOLATION_KINDS)}"
            )
        root = mapping.get("root")
        if root is not None:
            root = _require_str(root, "isolation.root")
        isolation_id = mapping.get("id")
        if isolation_id is not None:
            isolation_id = _require_str(isolation_id, "isolation.id")
        provided_by = mapping.get("provided_by")
        if provided_by is not None:
            provided_by = _require_str(provided_by, "isolation.provided_by")
        writable = _require_bool(mapping.get("writable", True), "isolation.writable")
        metadata = mapping.get("metadata", {})
        if not isinstance(metadata, Mapping):
            raise PacketValidationError("isolation.metadata must be an object")

        isolation = cls(
            kind=kind,
            root=root,
            id=isolation_id,
            provided_by=provided_by,
            writable=writable,
            metadata=dict(metadata),
        )
        isolation.validate_shape()
        return isolation

    def validate_shape(self) -> None:
        if self.kind == "none":
            if self.root or self.id or self.provided_by:
                raise PacketValidationError("isolation.kind 'none' cannot include root, id, or provider")
            return
        if not self.provided_by:
            raise PacketValidationError("host-provided isolation must include isolation.provided_by")
        if self.kind in {"worktree", "temp_checkout"} and not self.root:
            raise PacketValidationError(f"isolation.kind {self.kind!r} requires isolation.root")
        if self.kind == "cloud_task" and not (self.id or self.root):
            raise PacketValidationError("isolation.kind 'cloud_task' requires isolation.id or root")
        if self.kind == "host" and not (self.root or self.id):
            raise PacketValidationError("isolation.kind 'host' requires isolation.root or isolation.id")

    def validate_for_write(self) -> None:
        self.validate_shape()
        if not self.available:
            raise WriteIsolationError("write-capable run requires host isolation or explicit approval")
        if not self.writable:
            raise WriteIsolationError("write-capable run requires writable isolation")

    def to_mapping(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"kind": self.kind, "writable": self.writable}
        if self.root is not None:
            payload["root"] = self.root
        if self.id is not None:
            payload["id"] = self.id
        if self.provided_by is not None:
            payload["provided_by"] = self.provided_by
        if self.metadata:
            payload["metadata"] = dict(self.metadata)
        return payload


@dataclass(frozen=True)
class WritePolicy:
    """Write intent and explicit approval state for a shard packet."""

    enabled: bool = False
    approved_without_isolation: bool = False
    approval_reason: str | None = None

    @classmethod
    def from_value(cls, raw: Any, *, mode: str) -> "WritePolicy":
        default_enabled = mode in WRITE_CAPABLE_MODES
        if raw is None:
            return cls(enabled=default_enabled)
        if isinstance(raw, bool):
            return cls(enabled=raw or default_enabled)
        mapping = _require_mapping(raw, "write")
        enabled = _require_bool(mapping.get("enabled", default_enabled), "write.enabled")
        approved = _require_bool(
            mapping.get("approved_without_isolation", False),
            "write.approved_without_isolation",
        )
        reason = mapping.get("approval_reason")
        if reason is not None:
            reason = _require_str(reason, "write.approval_reason")
        if approved and not reason:
            raise PacketValidationError("write.approval_reason is required when approval is set")
        return cls(
            enabled=enabled or default_enabled,
            approved_without_isolation=approved,
            approval_reason=reason,
        )

    def to_mapping(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "enabled": self.enabled,
            "approved_without_isolation": self.approved_without_isolation,
        }
        if self.approval_reason:
            payload["approval_reason"] = self.approval_reason
        return payload


@dataclass(frozen=True)
class HygienePacket:
    """Validated input contract for one Code Hygiene shard worker."""

    schema: int
    run_id: str
    shard_id: str
    repo_root: str
    target_paths: tuple[str, ...]
    mode: str
    rule_pack: tuple[str, ...]
    changed_only: bool
    max_findings: int
    output_schema: str
    write: WritePolicy = field(default_factory=WritePolicy)
    isolation: Isolation = field(default_factory=Isolation)

    @property
    def write_capable(self) -> bool:
        return self.write.enabled or self.mode in WRITE_CAPABLE_MODES

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any]) -> "HygienePacket":
        mapping = _require_mapping(raw, "packet")
        schema = mapping.get("schema")
        if schema != PACKET_SCHEMA_VERSION:
            raise PacketValidationError(f"schema must be {PACKET_SCHEMA_VERSION}")

        run_id = _validate_identifier(mapping.get("run_id"), "run_id")
        shard_id = _require_str(mapping.get("shard_id"), "shard_id")
        repo_root = _require_str(mapping.get("repo_root", "."), "repo_root")
        target_paths = _str_list(mapping.get("target_paths"), "target_paths", path_items=True)

        mode = _require_str(mapping.get("mode"), "mode")
        if mode not in PACKET_MODES:
            raise PacketValidationError(f"mode must be one of {sorted(PACKET_MODES)}")

        rule_pack = tuple(_validate_identifier(item, "rule_pack item") for item in _str_list(mapping.get("rule_pack"), "rule_pack"))
        changed_only = _require_bool(mapping.get("changed_only"), "changed_only")
        max_findings = _require_positive_int(mapping.get("max_findings"), "max_findings")
        output_schema = _require_str(
            mapping.get("output_schema", mapping.get("output_format")),
            "output_schema",
        )
        if output_schema != SHARD_OUTPUT_SCHEMA:
            raise PacketValidationError(f"output_schema must be {SHARD_OUTPUT_SCHEMA!r}")

        packet = cls(
            schema=schema,
            run_id=run_id,
            shard_id=shard_id,
            repo_root=repo_root,
            target_paths=target_paths,
            mode=mode,
            rule_pack=rule_pack,
            changed_only=changed_only,
            max_findings=max_findings,
            output_schema=output_schema,
            write=WritePolicy.from_value(mapping.get("write"), mode=mode),
            isolation=Isolation.from_mapping(mapping.get("isolation")),
        )
        packet.isolation.validate_shape()
        return packet

    def ensure_write_safety(self) -> None:
        if not self.write_capable:
            return
        if self.isolation.available:
            self.isolation.validate_for_write()
            return
        if self.write.approved_without_isolation:
            return
        raise WriteIsolationError("write-capable run is blocked without isolation or explicit approval")

    def with_target_path(self, target_path: str, shard_id: str | None = None) -> "HygienePacket":
        target = _validate_target_path(target_path)
        return replace(self, shard_id=shard_id or target, target_paths=(target,))

    def with_isolation(
        self,
        isolation: Isolation | Mapping[str, Any],
        *,
        trusted: bool = False,
    ) -> "HygienePacket":
        parsed = isolation if isinstance(isolation, Isolation) else Isolation.from_mapping(isolation)
        parsed = replace(parsed, trusted=trusted)
        repo_root = parsed.root if self.write_capable and parsed.root else self.repo_root
        return replace(self, repo_root=repo_root, isolation=parsed)

    def to_mapping(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "run_id": self.run_id,
            "shard_id": self.shard_id,
            "repo_root": self.repo_root,
            "target_paths": list(self.target_paths),
            "mode": self.mode,
            "rule_pack": list(self.rule_pack),
            "changed_only": self.changed_only,
            "max_findings": self.max_findings,
            "output_schema": self.output_schema,
            "write": self.write.to_mapping(),
            "isolation": self.isolation.to_mapping(),
        }


def load_packet(path: str | Path) -> HygienePacket:
    with Path(path).open("r", encoding="utf-8") as handle:
        return HygienePacket.from_mapping(json.load(handle))
