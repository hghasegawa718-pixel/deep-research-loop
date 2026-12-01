"""Union two anonymous YouTube comment samples by comment ID.

yt-dlp and the site Innertube continuation API expose different public windows.
This adapter merges their saved receipts without re-running either collector.
Both sources remain bounded; the union never claims a complete tree.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json
from pathlib import Path
from typing import Any, Iterator

SCHEMA = "research-youtube-comment-union-v1"


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ytdlp_rows(payload: Any) -> Iterator[dict[str, Any]]:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key == "comments" and isinstance(value, list):
                for row in value:
                    if isinstance(row, dict):
                        yield row
            else:
                yield from ytdlp_rows(value)
    elif isinstance(payload, list):
        for row in payload:
            yield from ytdlp_rows(row)


def normalize(row: dict[str, Any], source: str) -> dict[str, Any] | None:
    identifier = row.get("id") or row.get("comment_id")
    if not identifier:
        return None
    return {
        "id": str(identifier), "source": source,
        "parent_id": row.get("parent") or row.get("parent_id"),
        "text": row.get("text") or row.get("content") or "",
        "author": row.get("author") or row.get("author_name"),
        "like_count": row.get("like_count") or row.get("likes"),
        "permalink": row.get("permalink"),
    }


def video_id_of(payload: Any) -> str | None:
    """Best-effort video identity from a receipt; None means not declared."""
    if not isinstance(payload, dict):
        return None
    for key in ("video_id", "videoId"):
        if payload.get(key):
            return str(payload[key])
    url = payload.get("video_url")
    if isinstance(url, str) and "v=" in url:
        return url.split("v=", 1)[1].split("&", 1)[0]
    return None


def invidious_rows(payload: Any) -> Iterator[dict[str, Any]]:
    """Read comment nodes from an Invidious parent/child tree receipt."""
    if isinstance(payload, dict):
        rows = payload.get("nodes") or payload.get("comments") or []
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict):
                    yield row


def run(args: argparse.Namespace) -> int:
    ypath = Path(args.ytdlp_result).resolve()
    ipath = Path(args.innertube_result).resolve()
    out = Path(args.output_dir).resolve()
    marker = out / "youtube-comment-union-result.json"
    if marker.exists():
        print(json.dumps({"schema": SCHEMA, "status": "failed", "error": "output_directory_already_consumed"}))
        return 2
    ydata = json.loads(ypath.read_text(encoding="utf-8"))
    ids = [video_id_of(ydata)]
    extra_paths = [Path(value).resolve() for value in (getattr(args, "extra_innertube_result", None) or [])]
    adlicio_paths = [Path(value).resolve() for value in (getattr(args, "adlicio_result", None) or [])]
    invidious_paths = [Path(value).resolve() for value in (getattr(args, "invidious_tree", None) or [])]
    direct_paths = [Path(value).resolve() for value in (getattr(args, "direct_tree", None) or [])]
    yrows = [row for row in (normalize(row, "yt_dlp") for row in ytdlp_rows(ydata)) if row]
    irows: list[dict[str, Any]] = []
    arows: list[dict[str, Any]] = []
    vrows: list[dict[str, Any]] = []
    drows: list[dict[str, Any]] = []
    input_rows = [{"path": str(ypath), "sha256": sha256(ypath), "rows": len(yrows)}]
    for path in [ipath, *extra_paths]:
        data = json.loads(path.read_text(encoding="utf-8"))
        ids.append(video_id_of(data))
        rows = [row for row in (normalize(row, "innertube") for row in (data.get("comments") or [])) if row]
        irows.extend(rows)
        input_rows.append({"path": str(path), "sha256": sha256(path), "rows": len(rows)})
    for path in adlicio_paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = []
        for raw in data.get("comments") or []:
            row = dict(raw or {})
            key = hashlib.sha256(
                (str(row.get("body") or "") + "|" + str(row.get("author") or "")).encode("utf-8")
            ).hexdigest()[:24]
            row["id"] = "adlicio:" + key
            normalized = normalize(row, "adlicio")
            if normalized:
                rows.append(normalized)
        arows.extend(rows)
        input_rows.append({"path": str(path), "sha256": sha256(path), "rows": len(rows)})
    for path in invidious_paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        ids.append(video_id_of(data))
        rows = [row for row in (normalize(row, "invidious_tree")
                                for row in invidious_rows(data)) if row]
        vrows.extend(rows)
        input_rows.append({"path": str(path), "sha256": sha256(path), "rows": len(rows)})
    for path in direct_paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        ids.append(video_id_of(data))
        rows = [row for row in (normalize(row, "invidious_direct_tree")
                                for row in invidious_rows(data)) if row]
        drows.extend(rows)
        input_rows.append({"path": str(path), "sha256": sha256(path), "rows": len(rows)})
    merged: dict[str, dict[str, Any]] = {}
    for row in yrows + irows + arows + vrows + drows:
        previous = merged.get(row["id"])
        if previous is None or (row.get("parent_id") and not previous.get("parent_id")):
            merged[row["id"]] = row
    idata = json.loads(ipath.read_text(encoding="utf-8"))
    hint = idata.get("comment_count_hint")
    declared = {value for value in ids if value}
    if len(declared) > 1:
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": "video_id_mismatch", "declared": sorted(declared)}))
        return 2
    result = {
        "schema": SCHEMA, "retrieved_at": utc_now(), "status": "ok" if merged else "failed",
        "inputs": input_rows,
        "ytdlp_rows": len(yrows), "innertube_rows": len(irows),
        "adlicio_rows": len(arows), "invidious_tree_rows": len(vrows),
        "direct_tree_rows": len(drows),
        "parent_edges_in_union": sum(1 for row in merged.values() if row.get("parent_id")),
        "union_unique": len(merged), "comment_count_hint": hint,
        "video_id": sorted(declared)[0] if declared else None,
        "coverage_hint": (None if vrows else
                          round(len(merged) / hint, 4) if isinstance(hint, int) and hint else None),
        "direct_tree_only": len({row["id"] for row in drows} - {row["id"] for row in yrows + irows + arows + vrows}),
        "hint_note": ("distinct collector hints are not comparable as one coverage ratio"
                      if vrows else None),
        "ytdlp_only": len({row["id"] for row in yrows} - {row["id"] for row in irows}),
        "innertube_only": len({row["id"] for row in irows} - {row["id"] for row in yrows}),
        "complete": False, "cookies_read": False,
        "comments": list(merged.values()),
        "limitations": [
            "Both collectors expose bounded anonymous windows; their union is not a complete tree.",
            "Platform comment counts are hints, not proof that the same number of comments was read.",
            "No login, cookie, browser profile, paid key or challenge-solving is performed.",
        ],
    }
    out.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in (
        "schema", "status", "ytdlp_rows", "innertube_rows", "adlicio_rows",
        "invidious_tree_rows", "parent_edges_in_union", "union_unique",
        "comment_count_hint", "coverage_hint", "innertube_only")}, ensure_ascii=True))
    return 0 if merged else 2


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ytdlp-result", required=True)
    parser.add_argument("--innertube-result", required=True)
    parser.add_argument("--extra-innertube-result", action="append", default=[])
    parser.add_argument("--adlicio-result", action="append", default=[])
    parser.add_argument("--invidious-tree", action="append", default=[],
                        help="Invidious parent/child tree receipt to merge by comment id")
    parser.add_argument("--direct-tree", action="append", default=[],
                        help="Direct Invidious JSON tree receipt to merge with its own source label")
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(argv)
    try:
        return run(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({"schema": SCHEMA, "status": "failed", "error": type(exc).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
