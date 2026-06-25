from code_hygiene.worker.packet import HygienePacket, WriteIsolationError
from code_hygiene.workflow.isolation import attach_host_isolation


def test_write_run_without_isolation_is_blocked_unless_approved():
    packet = HygienePacket.from_mapping(
        {
            "schema": 1,
            "run_id": "run-1",
            "shard_id": "shard-1",
            "repo_root": ".",
            "target_paths": ["src"],
            "mode": "fix",
            "rule_pack": ["python"],
            "changed_only": False,
            "max_findings": 5,
            "output_schema": "hygiene-shard-result-v1",
            "write": {"enabled": True},
        }
    )

    try:
        attach_host_isolation(packet, None)
    except WriteIsolationError:
        pass
    else:  # pragma: no cover
        raise AssertionError("write-capable packet should require isolation or approval")

