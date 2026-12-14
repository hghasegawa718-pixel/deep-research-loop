"""Plugin structural hygiene & entry-hub regression guard (DRL 3.1)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ROOT = SKILL_ROOT.parents[1] if (SKILL_ROOT.parents[1] / "agents" / "red-team-auditor.md").is_file() else SKILL_ROOT


def test_no_stray_junk_at_skill_root():
    for rel in ("x", "_create_douyin_api.py", "tests/_probe-1197.txt"):
        assert not (SKILL_ROOT / rel).exists(), f"stray cruft returned: {rel}"


def test_no_hardcoded_dev_tree_paths():
    bad = []
    for folder in ("scripts", "tests"):
        for f in (SKILL_ROOT / folder).glob("*.py"):
            if f.name == Path(__file__).name:
                continue
            txt = f.read_text(encoding="utf-8", errors="ignore")
            if "work/social-v130/skill/" in txt:
                bad.append(f"{folder}/{f.name}")
    assert not bad, f"hardcoded dev-tree paths found: {bad}"


def test_no_flat_health_history_pollution_in_assets():
    flat_health = list((SKILL_ROOT / "assets").glob("social-platform-health-*.json"))
    assert len(flat_health) == 0, f"expected health history archived, found {len(flat_health)} flat files"


def test_references_dir_stays_clean_and_indexed():
    assert (SKILL_ROOT / "references" / "INDEX.md").is_file()
    assert (SKILL_ROOT / "scripts" / "INDEX.md").is_file()
    flat_md = list((SKILL_ROOT / "references").glob("*.md"))
    assert len(flat_md) < 120, f"references/ bloated again: {len(flat_md)} flat .md files"


def test_drl_hub_lists_all_commands_and_scripts_exist():
    proc = subprocess.run([sys.executable, str(SKILL_ROOT / "scripts" / "drl.py"), "list"],
                          capture_output=True, text=True, encoding="utf-8", check=True)
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert len(data["commands"]) >= 18
    for name, meta in data["commands"].items():
        assert _paths.find_script(SKILL_ROOT / "scripts", meta["script"]).is_file(), f"missing script for drl {name}: {meta['script']}"


def test_native_red_team_agent_and_plugin_manifest():
    manifest = json.loads((PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "deep-research-loop"
    assert re.match(r"^3\.\d+\.\d+$", manifest["version"])
    agent = PLUGIN_ROOT / "agents" / "red-team-auditor.md"
    assert agent.is_file() and "name: red-team-auditor" in agent.read_text(encoding="utf-8")
