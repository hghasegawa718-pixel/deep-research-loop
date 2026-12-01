"""Deterministically union bounded anonymous Douyin comment windows by cid."""
from __future__ import annotations
import argparse, datetime, hashlib, json
from pathlib import Path
from typing import Any


SCHEMA = "research-douyin-comment-union-v1"


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), digest(raw)


def build_union(receipts: list[tuple[dict[str, Any], str, str]]) -> dict[str, Any]:
    video_ids = {str(row.get("video_id")) for row, _, _ in receipts if row.get("video_id")}
    if len(video_ids) > 1:
        raise ValueError("video_id_mismatch")
    by_id: dict[str, dict[str, Any]] = {}
    sources: list[dict[str, Any]] = []
    for receipt, raw_digest, path in receipts:
        rows = [row for row in (receipt.get("comments") or []) if isinstance(row, dict)]
        ids: set[str] = set()
        for row in rows:
            identifier = str(row.get("cid") or "").strip()
            if not identifier:
                continue
            ids.add(identifier)
            current = by_id.get(identifier)
            if current is None:
                clone = dict(row)
                clone["cid"] = identifier
                clone["sources"] = [path]
                by_id[identifier] = clone
            elif path not in current["sources"]:
                current["sources"].append(path)
        pagination = receipt.get("pagination") or {}
        sources.append({
            "path": path,
            "receipt_sha256": raw_digest,
            "comments": len(rows),
            "unique_comments": len(ids),
            "cursor": (receipt.get("requested_window") or {}).get("cursor"),
            "total_hint": pagination.get("total_hint"),
            "has_more": pagination.get("has_more"),
        })
    nodes = [by_id[key] for key in sorted(by_id)]
    hints = [int(s["total_hint"]) for s in sources if s.get("total_hint") is not None]
    return {
        "schema": SCHEMA,
        "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "ok" if nodes else "failed",
        "video_id": next(iter(video_ids)) if video_ids else None,
        "sources": sources,
        "unique_comments": len(nodes),
        "total_hint": max(hints) if hints else None,
        "embedded_replies": sum(len(row.get("embedded_replies") or []) for row in nodes),
        "comments": nodes,
        "complete": False,
        "cookies_read": False,
        "credential_values_persisted": False,
        "limitations": [
            "This is a deterministic union of bounded anonymous public comment windows.",
            "A platform total hint is not proof that the same number of comments was read.",
            "The separate Douyin reply endpoint remains bounded/unread; embedded replies are samples only.",
        ],
    }


def run(args: argparse.Namespace) -> int:
    receipts = []
    for value in args.receipts:
        path = Path(value).resolve()
        row, raw_digest = load(path)
        receipts.append((row, raw_digest, str(path)))
    result = build_union(receipts)
    output = Path(args.output_dir).resolve()
    marker = output / "douyin-window-union-result.json"
    if marker.exists():
        print(json.dumps({"schema": SCHEMA, "status": "failed", "error": "output_directory_already_consumed"}))
        return 2
    output.mkdir(parents=True, exist_ok=True)
    marker.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in
                      ("schema", "status", "video_id", "unique_comments", "total_hint", "complete")},
                     ensure_ascii=False))
    return 0 if result["status"] == "ok" else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipts", nargs="+", required=True)
    parser.add_argument("--output-dir", required=True)
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
