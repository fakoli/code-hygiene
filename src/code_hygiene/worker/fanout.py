"""Harness-native fan-out helpers for shard worker packets."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

from .isolation import IsolationProvider, attach_host_isolation, write_retry_allowed
from .merge import merge_results
from .packet import HygienePacket, WriteIsolationError
from .results import ShardResult, blocked_result, failed_result

DEFAULT_CONCURRENCY = 6


class TransientWorkerError(RuntimeError):
    """A retryable read/report worker failure."""


Runner = Callable[[HygienePacket], ShardResult | Mapping[str, object]]


@dataclass(frozen=True)
class FanoutSummary:
    results: tuple[ShardResult, ...]
    concurrency: int
    attempts_by_shard: Mapping[str, int]

    def merged_result(self) -> ShardResult:
        return merge_results(self.results)


def resolve_concurrency(host_concurrency: int | None = None) -> int:
    if host_concurrency is None:
        return DEFAULT_CONCURRENCY
    if not isinstance(host_concurrency, int) or isinstance(host_concurrency, bool) or host_concurrency <= 0:
        raise ValueError("host_concurrency must be a positive integer")
    return host_concurrency


def build_shard_packets(
    packet: HygienePacket,
    target_paths: Sequence[str] | None = None,
) -> tuple[HygienePacket, ...]:
    paths = tuple(target_paths) if target_paths is not None else packet.target_paths
    if not paths:
        raise ValueError("at least one target path is required")
    if len(paths) == 1:
        return (packet.with_target_path(paths[0], shard_id=packet.shard_id),)
    return tuple(
        packet.with_target_path(path, shard_id=f"{packet.shard_id}:{index + 1}:{path}")
        for index, path in enumerate(paths)
    )


def _is_transient_failure(result: ShardResult) -> bool:
    return result.status == "failed" and any(error.transient for error in result.errors)


def _can_retry(packet: HygienePacket, result: ShardResult, attempts: int) -> bool:
    if attempts >= 2 or not _is_transient_failure(result):
        return False
    if packet.write_capable:
        return write_retry_allowed(packet)
    return packet.mode in {"report", "verify"}


def _run_one(
    packet: HygienePacket,
    runner: Runner,
    isolation_provider: IsolationProvider | None,
) -> tuple[ShardResult, int]:
    attempts = 0
    while True:
        attempts += 1
        try:
            prepared = attach_host_isolation(packet, isolation_provider)
        except WriteIsolationError as exc:
            return blocked_result(packet, str(exc)), attempts - 1
        try:
            raw_result = runner(prepared)
            result = raw_result if isinstance(raw_result, ShardResult) else ShardResult.from_mapping(raw_result)
        except TransientWorkerError as exc:
            result = failed_result(prepared, str(exc), kind="transient", transient=True)
        except Exception as exc:  # noqa: BLE001 - runner boundary converts failures into result schema
            result = failed_result(prepared, str(exc), kind="runner", transient=False)

        if _can_retry(prepared, result, attempts):
            continue
        return result, attempts


def fan_out(
    packet: HygienePacket,
    runner: Runner,
    *,
    host_concurrency: int | None = None,
    isolation_provider: IsolationProvider | None = None,
    target_paths: Sequence[str] | None = None,
) -> FanoutSummary:
    shards = build_shard_packets(packet, target_paths)
    concurrency = resolve_concurrency(host_concurrency)
    max_workers = min(concurrency, len(shards))

    results_by_index: dict[int, ShardResult] = {}
    attempts_by_shard: dict[str, int] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_run_one, shard, runner, isolation_provider): (index, shard)
            for index, shard in enumerate(shards)
        }
        for future in as_completed(futures):
            index, shard = futures[future]
            result, attempts = future.result()
            results_by_index[index] = result
            attempts_by_shard[shard.shard_id] = attempts

    return FanoutSummary(
        results=tuple(results_by_index[index] for index in sorted(results_by_index)),
        concurrency=concurrency,
        attempts_by_shard=attempts_by_shard,
    )
