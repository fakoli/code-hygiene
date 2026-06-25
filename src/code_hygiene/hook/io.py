"""Quiet hook input helpers."""

from __future__ import annotations

import json
from typing import Any, TextIO


def read_json_stdin(stdin: TextIO) -> dict[str, Any]:
    """Read a JSON object from stdin; invalid or empty input becomes empty."""

    raw = stdin.read()
    if not raw.strip():
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}
