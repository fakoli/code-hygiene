from code_hygiene.worker.packet import HygienePacket, SHARD_OUTPUT_SCHEMA
from code_hygiene.worker.results import (
    Finding,
    Metrics,
    ShardResult,
    VerificationRecord,
    stable_finding_id,
    stable_span_hash,
)


def packet():
    return HygienePacket.from_mapping(
        {
            "schema": 1,
            "run_id": "run-1",
            "shard_id": "pkg-a",
            "repo_root": "/repo",
            "target_paths": ["packages/a"],
            "mode": "report",
            "rule_pack": ["python"],
            "changed_only": False,
            "max_findings": 10,
            "output_schema": SHARD_OUTPUT_SCHEMA,
        }
    )


def test_finding_ids_are_stable_from_repo_file_span_and_rule():
    first = Finding(
        repo="/repo",
        file="packages/a/service.py",
        line=7,
        rule_id="python.repeated-guard",
        severity="medium",
        confidence=0.8,
        summary="Repeated guard can be collapsed.",
        suggested_action="Use a single guard.",
    )
    second = Finding.from_mapping(first.to_mapping())

    assert first.finding_id == second.finding_id
    assert first.finding_id == stable_finding_id(
        "/repo",
        "packages/a/service.py",
        stable_span_hash("packages/a/service.py", 7),
        "python.repeated-guard",
    )


def test_worker_supplied_finding_ids_and_span_hashes_are_canonicalized():
    finding = Finding.from_mapping(
        {
            "repo": "/repo",
            "file": "packages/a/service.py",
            "line": 7,
            "span_hash": "hostile-span",
            "finding_id": "hostile-id",
            "rule_id": "python.repeated-guard",
            "severity": "medium",
            "confidence": 0.8,
            "summary": "Repeated guard can be collapsed.",
            "suggested_action": "Use a single guard.",
        }
    )

    assert finding.span_hash == stable_span_hash("packages/a/service.py", 7)
    assert finding.finding_id == stable_finding_id(
        "/repo",
        "packages/a/service.py",
        stable_span_hash("packages/a/service.py", 7),
        "python.repeated-guard",
    )


def test_shard_result_round_trips_machine_readable_schema():
    result = ShardResult.from_packet(
        packet(),
        findings=(
            Finding(
                repo="/repo",
                file="packages/a/service.py",
                line=7,
                rule_id="python.repeated-guard",
                severity="medium",
                confidence=0.8,
                summary="Repeated guard can be collapsed.",
                suggested_action="Use a single guard.",
            ),
        ),
        verification=(
            VerificationRecord(
                status="skipped",
                summary="dry run",
            ),
        ),
        metrics=Metrics(files_scanned=3, elapsed_ms=12, token_estimate=0),
    )

    payload = result.to_mapping()
    parsed = ShardResult.from_mapping(payload)

    assert payload["status"] == "completed"
    assert payload["findings"][0]["finding_id"]
    assert payload["edits"] == []
    assert payload["verification"][0]["status"] == "skipped"
    assert payload["metrics"]["files_scanned"] == 3
    assert parsed.to_mapping() == payload
