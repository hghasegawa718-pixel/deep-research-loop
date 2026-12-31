"""Keep the two `scripts/` roots in lockstep (the deep-research-loop copy is authoritative).

Both skills ship a `scripts/` directory and 200+ shared adapters live in both. A fix applied
to one copy is invisible to the other, which is exactly the failure `test_script_roots`
exists to catch -- and it caught it three times in one session because "remember to copy
the file" is not a mechanism.

    python scripts/sync_roots.py --check     # list divergent files + AWR-only scripts missing in DRL; exit 1 if any
    python scripts/sync_roots.py             # shared drift: DRL -> AWR; missing AWR-only platform scripts: AWR -> DRL
    python scripts/sync_roots.py --only research_egress_probe.py,research_fetch_shim.py

Architecture (2026-12-21): AWR is the platform-acquisition subset and DRL is the
research superset. Every AWR script must exist in DRL (the missing ones are
backfilled AWR -> DRL automatically). Shared files stay DRL-authoritative. Scripts
that are DRL-only research/writing tools stay in DRL; new platform-acquisition
scripts added only to DRL must be backfilled to AWR explicitly.

The AWR root is discovered from `AWR_SKILL_DIR`, else the sibling directory, else
`~/.codex/skills/agent-wholly-reach`.
"""
from __future__ import annotations

import sys as _sys
from pathlib import Path as _Path
_ROOT = _Path(__file__).resolve().parent
while _ROOT.name != "scripts" and _ROOT.parent != _ROOT:
    _ROOT = _ROOT.parent
_SKILL_ROOT = _ROOT.parent
for _p in [_ROOT] + [q for q in _ROOT.rglob("*") if q.is_dir()]:
    _s = str(_p)
    if _s not in _sys.path:
        _sys.path.insert(0, _s)
import _paths


import argparse
import hashlib
import os
import shutil
import sys
from pathlib import Path

DRL_SCRIPTS = Path(__file__).resolve().parent


def awr_scripts_root() -> Path | None:
    candidates: list[Path] = []
    env = os.environ.get("AWR_SKILL_DIR")
    if env:
        candidates.append(Path(env) / "scripts")
    candidates.append(DRL_SCRIPTS.parent.parent / "agent-wholly-reach" / "scripts")
    candidates.append(Path.home() / ".codex" / "skills" / "agent-wholly-reach" / "scripts")
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return None


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()




def _all_scripts(root: Path):
    """Include the portable runtime profiles, but not unrelated JSON assets."""
    import itertools
    return itertools.chain(root.rglob("*.py"), root.rglob("*.mjs"), root.rglob("*.cjs"),
                           (root / 'adapters/runtime').glob('*.json'))

def divergent(drl: Path, awr: Path) -> list[str]:
    drl_files = {p.relative_to(drl).as_posix(): p for p in _all_scripts(drl)}
    awr_files = {p.relative_to(awr).as_posix(): p for p in _all_scripts(awr)}
    shared = sorted(set(drl_files) & set(awr_files))
    return [rel for rel in shared if digest(drl_files[rel]) != digest(awr_files[rel])]


def awr_only_missing(drl: Path, awr: Path) -> list[str]:
    """AWR is the acquisition subset: any AWR-only script is missing from DRL."""
    drl_files = {p.relative_to(drl).as_posix() for p in _all_scripts(drl)}
    awr_files = {p.relative_to(awr).as_posix() for p in _all_scripts(awr)}
    return sorted(awr_files - drl_files)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="report only, exit 1 on drift")
    parser.add_argument("--only", default=None, help="comma separated file names")
    parser.add_argument("--force", action="store_true",
                        help="overwrite even when the AWR copy is newer than the DRL copy")
    args = parser.parse_args(argv)

    awr = awr_scripts_root()
    if awr is None:
        print("agent-wholly-reach/scripts not found; set AWR_SKILL_DIR")
        return 2

    names = divergent(DRL_SCRIPTS, awr)
    subset_missing = awr_only_missing(DRL_SCRIPTS, awr)
    if args.only:
        wanted = {n.strip() for n in args.only.split(",") if n.strip()}
        names = [n for n in names if n in wanted]
        subset_missing = [n for n in subset_missing if n in wanted]

    if not names and not subset_missing:
        print(f"in sync: {len(list(DRL_SCRIPTS.rglob('*.py')))} shared adapters, no drift; AWR subset satisfied")
        return 0

    if args.check:
        if names:
            print(f"DRIFT ({len(names)}):")
            for name in names:
                print(f"  {name}")
        if subset_missing:
            print(f"AWR-only scripts missing in DRL ({len(subset_missing)}):")
            for name in subset_missing:
                print(f"  {name}")
        print("\nfix: python scripts/sync_roots.py")
        return 1

    skipped: list[str] = []
    for name in names:
        source = DRL_SCRIPTS / name
        target = awr / name
        # A newer AWR-side edit is a real change, not drift. Overwriting it silently is how a
        # fix disappears: this session lost one that way. Warn and skip unless --force.
        if target.exists() and not args.force:
            try:
                if target.stat().st_mtime > source.stat().st_mtime + 60:
                    print(f"SKIP {name}: AWR copy is newer than DRL "
                          f"(use --force to overwrite)")
                    skipped.append(name)
                    continue
            except OSError:
                pass
        if target.exists():
            # One consistent backup name; the old code mixed .with_suffix(".py.bak") with
            # name + ".bak" so the guard never matched and the backup was clobbered.
            backup = target.with_name(target.name + ".bak")
            if not backup.exists():
                try:
                    shutil.copy2(target, backup)
                except OSError:
                    pass
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        print(f"synced {name}")
    print(f"\n{len(names) - len(skipped)} file(s) copied to {awr}")
    for name in subset_missing:
        source = awr / name
        target = DRL_SCRIPTS / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        print(f"backfilled AWR -> DRL: {name}")
    if subset_missing:
        print(f"{len(subset_missing)} AWR-only file(s) backfilled into DRL")
    if skipped:
        print(f"{len(skipped)} skipped (AWR newer): {', '.join(skipped)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
