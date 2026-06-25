from code_hygiene.worker.fanout import TransientWorkerError, fan_out
from code_hygiene.worker.isolation import attach_host_isolation
from code_hygiene.worker.packet import HygienePacket, SHARD_OUTPUT_SCHEMA, WriteIsolationError
from code_hygiene.worker.results import ShardResult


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


def test_attach_host_isolation_updates_write_packet_repo_root():
    packet = write_packet()

    isolated = attach_host_isolation(
        packet,
        lambda shard: {
            "kind": "worktree",
            "root": f"/tmp/{shard.shard_id}",
            "provided_by": "codex",
        },
    )

    assert isolated.repo_root == "/tmp/base"
    assert isolated.isolation.kind == "worktree"


def test_write_packet_without_isolation_or_approval_is_blocked():
    summary = fan_out(write_packet(), lambda shard: ShardResult.from_packet(shard))

    assert summary.results[0].status == "blocked"


def test_write_packet_with_no_provider_raises_in_isolation_helper():
    try:
        attach_host_isolation(write_packet())
    except WriteIsolationError as exc:
        assert "no host isolation provider" in str(exc)
    else:
        raise AssertionError("expected write isolation error")


def test_write_packet_self_declared_isolation_is_not_trusted():
    packet = write_packet(
        isolation={
            "kind": "worktree",
            "root": "/tmp/user-claimed",
            "provided_by": "packet",
        }
    )

    try:
        attach_host_isolation(packet)
    except WriteIsolationError:
        pass
    else:  # pragma: no cover
        raise AssertionError("expected host provider to be required")


def test_write_retry_gets_fresh_isolation_each_attempt():
    attempts = {"count": 0}
    provided = []

    def runner(shard):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise TransientWorkerError("temporary write failure")
        return ShardResult.from_packet(shard)

    summary = fan_out(
        write_packet(),
        runner,
        isolation_provider=lambda shard: provided.append(f"/tmp/{shard.shard_id}-{len(provided)}") or {
            "kind": "worktree",
            "root": provided[-1],
            "provided_by": "codex",
        },
    )

    assert attempts["count"] == 2
    assert provided == ["/tmp/base-0", "/tmp/base-1"]
    assert summary.results[0].status == "completed"
