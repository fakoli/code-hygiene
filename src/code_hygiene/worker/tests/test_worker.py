import pytest

from code_hygiene.worker.fanout import fan_out
from code_hygiene.worker.packet import HygienePacket, SHARD_OUTPUT_SCHEMA
from code_hygiene.worker.worker import run_worker


def write_packet(**overrides):
    raw = {
        "schema": 1,
        "run_id": "run-1",
        "shard_id": "base",
        "repo_root": ".",
        "target_paths": ["packages/a"],
        "mode": "fix",
        "rule_pack": ["python"],
        "changed_only": False,
        "max_findings": 10,
        "output_schema": SHARD_OUTPUT_SCHEMA,
    }
    raw.update(overrides)
    return HygienePacket.from_mapping(raw)


@pytest.mark.parametrize("provider", ["packet", "self", "codex"])
def test_direct_worker_rejects_packet_declared_isolation(provider):
    packet = write_packet(
        isolation={
            "kind": "worktree",
            "root": "/tmp/user-claimed",
            "provided_by": provider,
        }
    )

    result = run_worker(packet, dry_run=True)

    assert result.status == "blocked"
    assert "host-provided isolation" in result.errors[0].message


def test_direct_worker_allows_explicit_write_approval():
    packet = write_packet(
        write={
            "approved_without_isolation": True,
            "approval_reason": "manual isolated run",
        }
    )

    result = run_worker(packet, dry_run=True)

    assert result.status == "completed"


def test_fanout_host_isolation_is_trusted_by_worker():
    packet = write_packet()

    summary = fan_out(
        packet,
        lambda shard: run_worker(shard, dry_run=True),
        isolation_provider=lambda shard: {
            "kind": "worktree",
            "root": f"/tmp/{shard.shard_id}",
            "provided_by": "codex",
        },
    )

    assert summary.results[0].status == "completed"
