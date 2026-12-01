"""Merge two credential-free public Reddit comment archives.

The Arctic Shift tree and PullPush search are independent public snapshots.
Neither is a live Reddit tree, but their union can exceed either single
snapshot. This adapter reads both with bounded limits, de-duplicates by
comment id, and preserves raw responses and per-source receipts.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

SCHEMA = "research-reddit-archive-union-v1"
ARCTIC = "https://arctic-shift.photon-reddit.com/api/comments/tree"
ARCTIC_SEARCH = "https://arctic-shift.photon-reddit.com/api/comments/search"
ARCTIC_POST = "https://arctic-shift.photon-reddit.com/api/posts/ids"
PULLPUSH = "https://api.pullpush.io/reddit/search/comment/"
HEADERS = {
    "User-Agent": "deep-research-loop-reddit-archive-union/1.0 (public read-only research)",
    "Accept": "application/json",
}


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def post_id(value: str) -> str:
    from research_reddit_archive import post_id as single_post_id
    return single_post_id(value)


def fetch(url: str, timeout: int) -> dict[str, Any]:
    try:
        with urlopen(Request(url, headers=HEADERS), timeout=timeout) as response:
            raw = response.read(30_000_001)
            return {"http_status": response.status, "raw": raw[:30_000_000], "error": None}
    except HTTPError as exc:
        return {"http_status": exc.code, "raw": exc.read(4096), "error": f"http_{exc.code}"}
    except (URLError, TimeoutError, OSError) as exc:
        return {"http_status": None, "raw": b"", "error": type(exc).__name__}


def arctic_rows(payload: Any) -> list[dict[str, Any]]:
    from research_reddit_archive import flatten
    rows = payload.get("data") if isinstance(payload, dict) else None
    return flatten(rows) if isinstance(rows, list) else []


def arctic_search_rows(payload: Any) -> list[dict[str, Any]]:
    """Flatten Arctic Shift search rows, which are a flat archive projection."""
    from research_reddit_archive import flatten
    rows = payload.get("data") if isinstance(payload, dict) else None
    return flatten(rows) if isinstance(rows, list) else []


def pullpush_rows(payload: Any) -> list[dict[str, Any]]:
    rows = payload.get("data") if isinstance(payload, dict) else None
    if not isinstance(rows, list):
        return []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        out.append({
            "id": row.get("id"),
            "name": row.get("name"),
            "parent_id": row.get("parent_id"),
            "link_id": row.get("link_id"),
            "author": row.get("author"),
            "body": (row.get("body") or "")[:12000],
            "created_utc": row.get("created_utc"),
            "score": row.get("score"),
            "permalink": row.get("permalink"),
            "subreddit": row.get("subreddit"),
            "depth": None,
            "source": "pullpush",
        })
    return out


def tree_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Reconstruct parent/child links from archived parent_id hints."""
    by_id = {str(row.get("id") or row.get("name") or ""): row for row in rows
             if row.get("id") or row.get("name")}
    roots = []
    nested = []
    missing_parent = []
    for key, row in by_id.items():
        parent = str(row.get("parent_id") or "").replace("t1_", "")
        if not parent or parent.startswith("t3_") or parent == "":
            roots.append(key)
        elif parent in by_id:
            nested.append(key)
        else:
            missing_parent.append(key)
    return {"nodes": len(by_id), "roots": len(roots), "nested": len(nested),
            "missing_parent_hint": len(missing_parent)}


def post_metadata(identifier: str, timeout: int) -> dict[str, Any]:
    """Read the archive's post record for an independent num_comments hint."""
    url = ARCTIC_POST + "?" + urlencode({"ids": identifier})
    response = fetch(url, timeout)
    entry = {"url": url, "http_status": response["http_status"],
             "error": response["error"], "raw_sha256": sha256(response["raw"]),
             "raw_bytes": len(response["raw"]), "num_comments": None, "title": None}
    if response["error"] is None:
        try:
            payload = json.loads(response["raw"].decode("utf-8"))
            data = payload.get("data") if isinstance(payload, dict) else None
            if isinstance(data, list) and data and isinstance(data[0], dict):
                entry["num_comments"] = data[0].get("num_comments")
                entry["title"] = data[0].get("title")
        except (ValueError, UnicodeDecodeError):
            entry["error"] = "invalid_json"
    return entry


def merge_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for row in rows:
        key = str(row.get("id") or row.get("name") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(row)
    return merged


def run(args: argparse.Namespace) -> int:
    if not 1 <= args.limit <= 25000 or not 10 <= args.timeout <= 300:
        raise ValueError("limit_1_25000_timeout_10_300_required")
    identifier = post_id(args.url)
    out = Path(args.output_dir).resolve()
    marker = out / "reddit-archive-union-result.json"
    if marker.exists():
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": "output_directory_already_consumed"}, ensure_ascii=True))
        return 2
    out.mkdir(parents=True, exist_ok=True)
    sources: list[dict[str, Any]] = []
    all_rows: list[dict[str, Any]] = []
    specs = [
        ("arctic_shift_tree", ARCTIC + "?" + urlencode({
            "link_id": "t3_" + identifier, "limit": min(args.limit, 100),
            "start_breadth": 25000, "start_depth": 25000}), arctic_rows),
        ("arctic_shift_search", ARCTIC_SEARCH + "?" + urlencode({
            "link_id": "t3_" + identifier, "limit": min(args.limit, 100),
            "sort": "asc"}), arctic_search_rows),
        ("pullpush_search", PULLPUSH + "?" + urlencode({
            "link_id": identifier, "size": min(args.limit, 1000)}), pullpush_rows),
    ]
    for name, url, parser in specs:
        response = fetch(url, args.timeout)
        raw_path = out / f"reddit-{name}-raw.json"
        raw_path.write_bytes(response["raw"])
        rows: list[dict[str, Any]] = []
        if response["error"] is None:
            try:
                payload = json.loads(response["raw"].decode("utf-8"))
                rows = parser(payload)
            except (ValueError, UnicodeDecodeError):
                response["error"] = "invalid_json"
        for row in rows:
            row.setdefault("source", name)
        all_rows.extend(rows)
        sources.append({
            "name": name, "url": url, "http_status": response["http_status"],
            "error": response["error"], "rows": len(rows),
            "raw_sha256": sha256(response["raw"]), "raw_bytes": len(response["raw"]),
        })
    merged = merge_rows(all_rows)
    by_name = {row["name"]: row for row in sources}
    metadata = post_metadata(identifier, args.timeout)
    shape = tree_summary(merged)
    hint = metadata.get("num_comments")
    coverage = {
        "comments_returned": len(merged),
        "num_comments_hint": hint,
        "meets_platform_hint": isinstance(hint, int) and len(merged) >= hint,
        "tree": shape,
        "complete": False,
    }
    result = {
        "schema": SCHEMA,
        "retrieved_at": utc_now(),
        "status": "ok" if any(row["rows"] for row in sources) else "failed",
        "post_id": identifier,
        "sources": sources,
        "comments_returned": len(merged),
        "arctic_rows": by_name["arctic_shift_tree"]["rows"],
        "arctic_search_rows": by_name["arctic_shift_search"]["rows"],
        "pullpush_rows": by_name["pullpush_search"]["rows"],
        "union_unique": len(merged),
        "union_gain_over_arctic": len(merged) - by_name["arctic_shift_tree"]["rows"],
        "union_gain_over_arctic_combined": len(merged) - (
            by_name["arctic_shift_tree"]["rows"] + by_name["arctic_shift_search"]["rows"]),
        "post_metadata": metadata,
        "tree_summary": shape,
        "coverage": coverage,
        "comments": merged,
        "complete": False,
        "cookies_read": False,
        "automatic_retries": 0,
        "tool": {"name": "public_archive_union", "read_only": True},
        "limitations": [
            "All three sources are public archives that may lag or omit live Reddit comments.",
            "Arctic Shift caps limit at 100 per request; the adapter clamps its request and does not retry timeouts automatically.",
            "The union of two archives is not a complete live comment tree; meeting num_comments only means the archive snapshot covers the platform hint.",
            "Arctic Shift tree breadth and depth are widened to reduce artificial 'more' collapsing; a post metadata request supplies an independent num_comments hint.",
            "No login, cookie, token, browser profile or challenge-solving is performed.",
        ],
    }
    marker.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in (
        "schema", "status", "arctic_rows", "arctic_search_rows", "pullpush_rows",
        "union_unique", "union_gain_over_arctic")}, ensure_ascii=True))
    return 0 if result["status"] == "ok" else 2


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args(argv)
    try:
        return run(args)
    except ValueError as exc:
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": str(exc)}, ensure_ascii=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())


