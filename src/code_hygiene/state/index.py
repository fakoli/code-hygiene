"""Explicit cache index refresh for cached observations."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping

from code_hygiene.state.paths import resolve_state_dir
from code_hygiene.state.writer import OBSERVATIONS_FILE

INDEX_FILE = "index.json"


def index_key(
    repo: str | None,
    file: str | None,
    rule_id: str | None,
    span_hash: str | None,
) -> str | None:
    if not repo or not file or not rule_id or not span_hash:
        return None
    return f"{repo}\0{file}\0{rule_id}\0{span_hash}"


def build_index(state_dir: str | Path) -> dict[str, Any]:
    """Build an index from append-only observations without mutating events."""

    root = Path(state_dir)
    observations_path = root / OBSERVATIONS_FILE
    by_key: dict[str, list[dict[str, Any]]] = {}
    by_repo: dict[str, dict[str, list[str]]] = {}
    if not observations_path.exists():
        return {"schema": 1, "by_key": by_key, "by_repo": by_repo, "records": 0}

    records = 0
    for line in observations_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        records += 1
        key = index_key(
            _str(record.get("repo")),
            _str(record.get("file")),
            _str(record.get("rule_id")),
            _str(record.get("span_hash")),
        )
        if key is None:
            continue
        by_key.setdefault(key, []).append(record)
        repo = str(record["repo"])
        file = str(record["file"])
        by_repo.setdefault(repo, {}).setdefault(file, []).append(str(record["span_hash"]))
    return {"schema": 1, "by_key": by_key, "by_repo": by_repo, "records": records}


def write_index(state_dir: str | Path) -> Path:
    root = Path(state_dir)
    root.mkdir(parents=True, exist_ok=True)
    path = root / INDEX_FILE
    path.write_text(json.dumps(build_index(root), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def resolve_observations(
    state_dir: str | Path,
    *,
    repo: str,
    file: str,
    rule_id: str,
    span_hash: str,
) -> list[Mapping[str, Any]]:
    index_path = Path(state_dir) / INDEX_FILE
    if not index_path.exists():
        return []
    index = json.loads(index_path.read_text(encoding="utf-8"))
    return list(index.get("by_key", {}).get(index_key(repo, file, rule_id, span_hash), []))


def _str(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Code Hygiene observation index")
    parser.add_argument("--state-dir")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args(argv)
    if not args.rebuild:
        parser.error("--rebuild is required for explicit index refresh")
    path = write_index(args.state_dir or resolve_state_dir())
    print(f"rebuilt {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
