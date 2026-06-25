"""Merge and de-duplicate shard worker results."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Mapping

from .results import (
    MERGED_OUTPUT_SCHEMA,
    RESULT_SCHEMA_VERSION,
    Metrics,
    ShardResult,
)


def _normalize_result(result: ShardResult | Mapping[str, object]) -> ShardResult:
    if isinstance(result, ShardResult):
        return result
    return ShardResult.from_mapping(result)


def merge_results(
    results: Iterable[ShardResult | Mapping[str, object]],
    *,
    run_id: str | None = None,
    shard_id: str = "merged",
) -> ShardResult:
    normalized = [_normalize_result(result) for result in results]
    if not normalized:
        raise ValueError("at least one result is required")
    expected_run_id = normalized[0].run_id
    expected_repo_root = normalized[0].repo_root
    for result in normalized:
        if result.run_id != expected_run_id:
            raise ValueError("cannot merge shard results from different runs")
        if result.repo_root != expected_repo_root:
            raise ValueError("cannot merge shard results from different repositories")
        for finding in result.findings:
            if finding.repo != result.repo_root:
                raise ValueError("cannot merge finding from different repository")

    target_paths: list[str] = []
    findings = []
    seen_findings: set[tuple[str, str, str, str]] = set()
    edits = []
    verification = []
    errors = []

    for result in normalized:
        for path in result.target_paths:
            if path not in target_paths:
                target_paths.append(path)
        for finding in result.findings:
            key = finding.dedupe_key
            if key in seen_findings:
                continue
            seen_findings.add(key)
            findings.append(finding)
        edits.extend(result.edits)
        verification.extend(result.verification)
        errors.extend(result.errors)

    if any(result.status == "failed" for result in normalized):
        status = "failed"
    elif any(result.status == "blocked" for result in normalized):
        status = "blocked"
    else:
        status = "completed"

    return ShardResult(
        schema=RESULT_SCHEMA_VERSION,
        run_id=run_id or expected_run_id,
        shard_id=shard_id,
        status=status,
        target_paths=tuple(target_paths),
        findings=tuple(findings),
        edits=tuple(edits),
        verification=tuple(verification),
        metrics=Metrics.aggregate([result.metrics for result in normalized]),
        output_schema=MERGED_OUTPUT_SCHEMA,
        repo_root=expected_repo_root,
        errors=tuple(errors),
    )


def load_result(path: str | Path) -> ShardResult:
    with Path(path).open("r", encoding="utf-8") as handle:
        return ShardResult.from_mapping(json.load(handle))


def merge_result_files(paths: Iterable[str | Path], *, output: str | Path | None = None) -> ShardResult:
    merged = merge_results(load_result(path) for path in paths)
    if output is not None:
        Path(output).write_text(
            json.dumps(merged.to_mapping(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return merged
