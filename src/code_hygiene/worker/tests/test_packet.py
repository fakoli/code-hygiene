import pytest

from code_hygiene.worker.packet import (
    HygienePacket,
    PacketValidationError,
    SHARD_OUTPUT_SCHEMA,
    WriteIsolationError,
)


def valid_packet(**overrides):
    packet = {
        "schema": 1,
        "run_id": "run-1",
        "shard_id": "pkg-a",
        "repo_root": ".",
        "target_paths": ["packages/a"],
        "mode": "report",
        "rule_pack": ["python", "minimality"],
        "changed_only": False,
        "max_findings": 10,
        "output_schema": SHARD_OUTPUT_SCHEMA,
    }
    packet.update(overrides)
    return packet


def test_packet_accepts_required_contract():
    packet = HygienePacket.from_mapping(valid_packet())

    assert packet.run_id == "run-1"
    assert packet.shard_id == "pkg-a"
    assert packet.target_paths == ("packages/a",)
    assert packet.mode == "report"
    assert packet.rule_pack == ("python", "minimality")
    assert packet.changed_only is False
    assert packet.max_findings == 10
    assert packet.output_schema == SHARD_OUTPUT_SCHEMA
    assert not packet.write_capable


def test_packet_accepts_legacy_output_format_alias():
    raw = valid_packet()
    raw["output_format"] = raw.pop("output_schema")

    assert HygienePacket.from_mapping(raw).output_schema == SHARD_OUTPUT_SCHEMA


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("run_id", ""),
        ("target_paths", []),
        ("target_paths", ["../outside"]),
        ("mode", "cleanup"),
        ("rule_pack", []),
        ("changed_only", "false"),
        ("max_findings", 0),
        ("output_schema", "other"),
    ],
)
def test_packet_rejects_invalid_required_fields(field, value):
    with pytest.raises(PacketValidationError):
        HygienePacket.from_mapping(valid_packet(**{field: value}))


def test_write_capable_packet_requires_isolation_or_approval():
    packet = HygienePacket.from_mapping(valid_packet(mode="fix"))

    with pytest.raises(WriteIsolationError):
        packet.ensure_write_safety()


def test_write_capable_packet_accepts_host_isolation():
    packet = HygienePacket.from_mapping(
        valid_packet(
            mode="fix",
            isolation={
                "kind": "worktree",
                "root": "/tmp/hygiene-worktree",
                "provided_by": "host",
            },
        )
    )

    packet.ensure_write_safety()
    assert packet.write_capable


def test_write_capable_packet_accepts_explicit_approval():
    packet = HygienePacket.from_mapping(
        valid_packet(
            mode="shrink",
            write={
                "approved_without_isolation": True,
                "approval_reason": "single-shard maintenance run",
            },
        )
    )

    packet.ensure_write_safety()

