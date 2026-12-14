#!/usr/bin/env python3
"""Re-audit every finished research run in a workspace (stdlib only).

Why this exists: audit exemptions (inference markers, self-reference words, table rows,
quote-aware sentence splitting) are shared logic. Tightening one of them can silently turn
a previously-passing manuscript into a failing one -- and nothing in the single-run test
suite would notice. That is exactly what happened after the self-reference word list was
narrowed: one finished run went from hard_pass=True to False and stayed that way for three
rounds, because nobody re-ran the older manuscripts.

    python research_audit_regress.py --root <workspace> [--pattern research-run-*] [--strict]

Exit code is 1 if any run regressed relative to the expectations recorded in
`--expect` (a JSON file of {run_name: {"hard": bool, "strict": bool}}), 0 otherwise.
Without `--expect` it is a report-only sweep.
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
import json
import subprocess
import sys
from pathlib import Path

MANUSCRIPT_NAMES = ("manuscript-v2.md", "manuscript.md")
BASE_DIR = Path(__file__).resolve().parent


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass


def audit_one(run_dir: Path, *, strict_citations: bool, timeout: float) -> dict | None:
    state = run_dir / "research-state.json"
    manuscript = next((run_dir / n for n in MANUSCRIPT_NAMES if (run_dir / n).is_file()), None)
    if not state.is_file() or manuscript is None:
        return None
    args = [sys.executable, str(BASE_DIR / "drl.py"), "audit",
            "--manuscript", str(manuscript), "--state", str(state),
            "--out-json", str(run_dir / "audit-regress.json")]
    if strict_citations:
        args.append("--strict-citations")
    # The sweep keeps the exemptions on: it compares finished runs against the standard
    # they were written to, not against the stricter default the CLI now ships with.
    args.append("--apply-exemptions")
    calc = run_dir / "calc" / "calc-receipt.json"
    if calc.is_file():
        args += ["--calc-receipt", str(calc)]
    proc = subprocess.run(args, cwd=str(BASE_DIR), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"run": run_dir.name, "ok": False, "error": "audit_output_not_json",
                "head": proc.stdout[:160]}
    summary = data.get("summary") or {}
    return {
        "run": run_dir.name,
        "ok": True,
        "manuscript": manuscript.name,
        "hard_pass": bool(summary.get("hard_pass")),
        "strict_pass": bool(summary.get("strict_pass")),
        "uncited": summary.get("uncited_high_risk_count"),
        "drift": summary.get("numeric_drift_candidate_count"),
        "snippet": summary.get("snippet_level_citation_count"),
        "full_text_ratio": summary.get("full_text_ratio"),
        "cited": summary.get("cited_source_count"),
    }


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", required=True, help="workspace containing research-run-* dirs")
    parser.add_argument("--pattern", default="research-run-*")
    parser.add_argument("--strict", action="store_true", help="pass --strict-citations")
    parser.add_argument("--expect", default=None,
                        help="JSON {run: {hard, strict}} to check against; mismatches exit 1")
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = Path(args.root)
    runs = sorted(p for p in root.glob(args.pattern) if p.is_dir())
    results = [r for r in (audit_one(p, strict_citations=args.strict, timeout=args.timeout)
                           for p in runs) if r]
    expectations = {}
    if args.expect:
        expectations = json.loads(Path(args.expect).read_text(encoding="utf-8-sig"))

    regressed = []
    for row in results:
        if not row.get("ok"):
            print(f"  {row['run']:28s} AUDIT FAILED ({row.get('error')})")
            regressed.append(row["run"])
            continue
        want = expectations.get(row["run"])
        marker = ""
        if want:
            bad = (bool(want.get("hard")) != row["hard_pass"]
                   or bool(want.get("strict")) != row["strict_pass"])
            marker = "  <-- REGRESSED" if bad else ""
            if bad:
                regressed.append(row["run"])
        print(f"  {row['run']:28s} {row['manuscript']:16s} hard={str(row['hard_pass']):5s} "
              f"strict={str(row['strict_pass']):5s} uncited={row['uncited']} "
              f"drift={row['drift']} snippet={row['snippet']} ft={row['full_text_ratio']}{marker}")

    if args.json:
        print(json.dumps({"results": results, "regressed": regressed}, ensure_ascii=False))
    if regressed:
        print(f"\n{len(regressed)} run(s) regressed or failed: {regressed}")
        return 1
    print(f"\n{len(results)} run(s) audited, no regression")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
