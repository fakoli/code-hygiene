#!/usr/bin/env python3
"""Validate the Code Hygiene Codex plugin prototype."""

from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    raise SystemExit(f"validate_plugin.py: {message}")


def validate_manifest() -> None:
    manifest_path = ROOT / ".codex-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for key in ("name", "version", "description", "skills", "interface"):
        if key not in manifest:
            fail(f"plugin.json missing {key}")
    skills_path = (ROOT / manifest["skills"]).resolve()
    if not skills_path.is_dir():
        fail(f"skills path missing: {skills_path}")
    for skill in ("code-hygiene", "hygiene-worker", "smell-report"):
        skill_file = skills_path / skill / "SKILL.md"
        if not skill_file.exists():
            fail(f"missing skill: {skill_file.relative_to(ROOT)}")


def validate_hooks() -> None:
    hooks_path = ROOT / "hooks" / "hooks.json"
    if not hooks_path.exists():
        fail("missing hooks/hooks.json")
    hooks = json.loads(hooks_path.read_text(encoding="utf-8"))
    if set(hooks) != {"hooks"}:
        fail("hooks/hooks.json root object must contain only 'hooks'")
    if not isinstance(hooks["hooks"], dict):
        fail("hooks/hooks.json hooks must be an event map")
    if not hooks["hooks"]:
        fail("hooks/hooks.json hooks must not be empty")


def main() -> int:
    validate_manifest()
    validate_hooks()
    print("plugin validation ok")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except json.JSONDecodeError as exc:
        print(f"validate_plugin.py: invalid JSON: {exc}", file=sys.stderr)
        raise SystemExit(1)
