from code_hygiene.worker.merge import merge_results
from code_hygiene.worker.results import (
    MERGED_OUTPUT_SCHEMA,
    Finding,
    Metrics,
    ShardResult,
    stable_span_hash,
)


def result(shard_id, findings, files_scanned=1):
    return ShardResult(
        schema=1,
        run_id="run-1",
        shard_id=shard_id,
        repo_root="/repo",
        status="completed",
        target_paths=(f"packages/{shard_id}",),
        findings=tuple(findings),
        metrics=Metrics(files_scanned=files_scanned, elapsed_ms=10, token_estimate=2),
    )


def finding(file, line, rule_id, *, summary="summary"):
    return Finding(
        repo="/repo",
        file=file,
        line=line,
        span_hash=stable_span_hash(file, line),
        rule_id=rule_id,
        severity="medium",
        confidence=0.9,
        summary=summary,
        suggested_action="simplify",
    )


def test_merge_deduplicates_by_repo_file_span_hash_and_rule_id():
    duplicate_a = finding("packages/a/service.py", 12, "python.guard")
    duplicate_b = finding("packages/a/service.py", 12, "python.guard", summary="other wording")
    distinct_rule = finding("packages/a/service.py", 12, "python.naming")
    distinct_span = finding("packages/a/service.py", 13, "python.guard")

    merged = merge_results(
        [
            result("a", [duplicate_a, distinct_rule], files_scanned=2),
            result("b", [duplicate_b, distinct_span], files_scanned=3),
        ]
    )

    assert merged.output_schema == MERGED_OUTPUT_SCHEMA
    assert [item.finding_id for item in merged.findings] == [
        duplicate_a.finding_id,
        distinct_rule.finding_id,
        distinct_span.finding_id,
    ]
    assert merged.metrics.files_scanned == 5
    assert merged.metrics.elapsed_ms == 20
    assert merged.metrics.token_estimate == 4


def test_merge_rejects_mixed_runs_and_repositories():
    first = result("a", [], files_scanned=1)
    other_run = ShardResult(
        schema=1,
        run_id="run-2",
        shard_id="b",
        repo_root="/repo",
        status="completed",
        target_paths=("packages/b",),
    )
    other_repo = ShardResult(
        schema=1,
        run_id="run-1",
        shard_id="c",
        repo_root="/other",
        status="completed",
        target_paths=("packages/c",),
    )

    for incompatible in (other_run, other_repo):
        try:
            merge_results([first, incompatible])
        except ValueError:
            pass
        else:  # pragma: no cover
            raise AssertionError("expected incompatible shard results to be rejected")


def test_merge_rejects_finding_from_different_repository():
    bad_finding = Finding(
        repo="/other",
        file="packages/a/service.py",
        line=1,
        rule_id="python.guard",
        severity="medium",
        confidence=0.9,
        summary="summary",
        suggested_action="simplify",
    )

    try:
        merge_results([result("a", [bad_finding])])
    except ValueError as exc:
        assert "different repository" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected mixed-repository finding to be rejected")
