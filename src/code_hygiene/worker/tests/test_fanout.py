from code_hygiene.worker.fanout import TransientWorkerError, fan_out, resolve_concurrency
from code_hygiene.worker.packet import HygienePacket, SHARD_OUTPUT_SCHEMA
from code_hygiene.worker.results import ShardResult


def packet(**overrides):
    raw = {
        "schema": 1,
        "run_id": "run-1",
        "shard_id": "base",
        "repo_root": ".",
        "target_paths": ["packages/a", "packages/b"],
        "mode": "report",
        "rule_pack": ["python"],
        "changed_only": False,
        "max_findings": 10,
        "output_schema": SHARD_OUTPUT_SCHEMA,
    }
    raw.update(overrides)
    return HygienePacket.from_mapping(raw)


def successful_runner(shard):
    return ShardResult.from_packet(shard)


def test_concurrency_uses_host_limit_or_default():
    assert resolve_concurrency() == 6
    assert resolve_concurrency(3) == 3


def test_fanout_runs_one_worker_per_target_path():
    seen = []

    def runner(shard):
        seen.append(shard.target_paths)
        return ShardResult.from_packet(shard)

    summary = fan_out(packet(), runner, host_concurrency=1)

    assert summary.concurrency == 1
    assert seen == [("packages/a",), ("packages/b",)]
    assert len(summary.results) == 2


def test_transient_report_failure_retries_once():
    attempts = {"count": 0}

    def runner(shard):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise TransientWorkerError("temporary read failure")
        return ShardResult.from_packet(shard)

    summary = fan_out(packet(target_paths=["packages/a"]), runner)

    assert attempts["count"] == 2
    assert list(summary.attempts_by_shard.values()) == [2]
    assert summary.results[0].status == "completed"


def test_permanent_failure_does_not_retry():
    attempts = {"count": 0}

    def runner(shard):
        attempts["count"] += 1
        raise RuntimeError("bad packet")

    summary = fan_out(packet(target_paths=["packages/a"]), runner)

    assert attempts["count"] == 1
    assert summary.results[0].status == "failed"

