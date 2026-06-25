"""Packet-driven worker run loop.

This module intentionally does not implement scanner internals. It validates the
packet, enforces write safety, and emits the machine-readable result contract.
"""

from __future__ import annotations

import time

from .packet import HygienePacket, WriteIsolationError
from .results import Metrics, ShardResult, VerificationRecord, blocked_result


def run_worker(packet: HygienePacket, *, dry_run: bool = False) -> ShardResult:
    started = time.monotonic()

    if (
        packet.write_capable
        and packet.isolation.available
        and not packet.isolation.trusted
        and not packet.write.approved_without_isolation
    ):
        return blocked_result(
            packet,
            "direct worker execution requires host-provided isolation or explicit approval",
        )

    try:
        packet.ensure_write_safety()
    except WriteIsolationError as exc:
        return blocked_result(packet, str(exc))

    elapsed_ms = max(0, int((time.monotonic() - started) * 1000))
    if dry_run:
        verification = (
            VerificationRecord(
                status="skipped",
                summary="dry-run validated packet and skipped scanning, editing, and verification",
                elapsed_ms=elapsed_ms,
            ),
        )
    else:
        verification = (
            VerificationRecord(
                status="not_run",
                summary="scanner internals are not implemented in this worker slice",
                elapsed_ms=elapsed_ms,
            ),
        )

    return ShardResult.from_packet(
        packet,
        status="completed",
        verification=verification,
        metrics=Metrics(files_scanned=0, elapsed_ms=elapsed_ms, token_estimate=0),
    )
