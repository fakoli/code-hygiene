"""CLI for packet-driven worker runs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .packet import PacketValidationError, load_packet
from .results import ShardResult
from .worker import run_worker


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a Code Hygiene shard worker")
    parser.add_argument("--packet", required=True, help="Path to a shard packet JSON file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate the packet and emit a no-op result without scanning or editing",
    )
    parser.add_argument(
        "--output",
        help="Optional path to write the machine-readable shard result JSON",
    )
    return parser


def _write_result(result: ShardResult, output: str | None) -> None:
    payload = json.dumps(result.to_mapping(), indent=2, sort_keys=True) + "\n"
    if output:
        Path(output).write_text(payload, encoding="utf-8")
    else:
        sys.stdout.write(payload)


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        packet = load_packet(args.packet)
    except (OSError, json.JSONDecodeError, PacketValidationError) as exc:
        sys.stderr.write(f"invalid packet: {exc}\n")
        return 2

    result = run_worker(packet, dry_run=args.dry_run)
    _write_result(result, args.output)
    return 0 if result.status in {"completed", "blocked"} else 1

