#!/usr/bin/env python3
"""Fetch a URL and record it as a ledger source in one step (stdlib only).

Why this exists: the fetch/record split let a source's `quote` be a 600-character slice
while the numbers a later audit needed sat past that cutoff. Two consequences showed up in
real runs -- `--strict-citations` reported true figures as drift, and one study cited a
report's volume while ignoring the average price printed in the same article. Recording in
one step keeps `quote` (for reading) and `text` (for verification) from diverging.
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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import research_fetch_fallback as ff  # noqa: E402
import research_state as rs  # noqa: E402

QUOTE_CHARS = 600
BODY_CAP = 200_000


def configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass


def record(args: argparse.Namespace) -> dict:
    fetched = ff.fetch(args.url, timeout=float(args.timeout),
                       want="text", prefer=args.prefer or "text",
                       use_browser=True if args.browser else "auto")
    text = str(fetched.get("text") or "")
    walls = fetched.get("walls") or []
    if not fetched.get("ok") or not text:
        return {"ok": False, "error": "FETCH_FAILED", "url": args.url,
                "attempts": fetched.get("attempts"), "walls": walls}
    if walls and not args.allow_walled:
        return {"ok": False, "error": "WALLED", "url": args.url, "walls": walls,
                "hint": "the body looks like an anti-bot interstitial; pass --allow-walled to record anyway"}

    source = {
        "key": args.key,
        "title": args.title or args.url,
        "url": args.url,
        "access": args.access,
        "content": "valid",
        "locator": f"{fetched.get('via')} 取得的正文（{len(text)} 字符）",
        "quote": text[:QUOTE_CHARS],
        "text": text[:BODY_CAP],
        "text_chars": len(text),
        "about": args.about or "",
        "origin_family": args.family or (fetched.get("via") or "unknown"),
        "measurement_family": args.measurement or "unspecified",
    }
    if args.fact_key:
        source["fact_key"] = args.fact_key

    payload = {"sources": [source]}
    payload_path = Path(args.state).with_suffix(".record-payload.json")
    payload_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    try:
        appended = rs.append_records(args.state, payload, skip_conflicts=True)
    finally:
        payload_path.unlink(missing_ok=True)

    return {
        "ok": bool(appended.get("saved")),
        "url": args.url,
        "via": fetched.get("via"),
        "chars": len(text),
        "stored_body_chars": min(len(text), BODY_CAP),
        "assigned_ids": appended.get("assigned_ids"),
        "skipped_conflicts": appended.get("skipped_conflicts"),
        "attempts": fetched.get("attempts"),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="research-state.json to append to")
    parser.add_argument("--url", required=True)
    parser.add_argument("--key", required=True, help="stable ledger key for this source")
    parser.add_argument("--title", default=None)
    parser.add_argument("--about", default=None, help="what claim this source backs")
    parser.add_argument("--family", default=None, help="origin family, e.g. nvidia_ir")
    parser.add_argument("--measurement", default=None, help="measurement family")
    parser.add_argument("--fact-key", default=None,
                        help="same fact_key on several sources marks syndication")
    parser.add_argument("--access", default="opened",
                        choices=["opened", "snippet_only", "metadata"])
    parser.add_argument("--prefer", default=None, choices=["price"])
    parser.add_argument("--timeout", default="30")
    parser.add_argument("--browser", action="store_true",
                        help="allow the headless-browser rung")
    parser.add_argument("--allow-walled", action="store_true",
                        help="record even when the body looks like an interstitial")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    args = build_parser().parse_args(argv)
    result = record(args)
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
