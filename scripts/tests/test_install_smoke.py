import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_hook_discovery_file_has_strict_codex_shape():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))

    assert set(hooks) == {"hooks"}
    assert isinstance(hooks["hooks"], list)
    assert hooks["hooks"]
    assert hooks["hooks"][0]["event"] == "PostToolUse"


def test_plugin_manifest_discovers_all_visible_skills():
    manifest = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
    skills_root = (ROOT / manifest["skills"]).resolve()

    assert (skills_root / "code-hygiene" / "SKILL.md").exists()
    assert (skills_root / "hygiene-worker" / "SKILL.md").exists()
    assert (skills_root / "smell-report" / "SKILL.md").exists()

