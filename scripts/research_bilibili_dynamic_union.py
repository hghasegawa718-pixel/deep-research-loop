"""Union anonymous B站 dynamic comment tree results from multiple sort windows.

Each input is a result produced by research_bilibili_dynamic_reply_tree.py.
The adapter merges comments by id, keeps every source, preserves real parent
edges, and records input and raw-receipt SHA-256 values. It never reads login,
cookie, token or browser profile state. Platform totals are hints only and the
output is always complete=false.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

SCHEMA = "research-bilibili-dynamic-union-v1"
SOURCE_SCHEMA = "research-bilibili-dynamic-reply-tree-v1"


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_input(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SOURCE_SCHEMA:
        raise ValueError("unexpected_input_schema:" + str(path))
    rows = data.get("comments")
    if not isinstance(rows, list):
        raise ValueError("comments_missing:" + str(path))
    return {"path": str(path), "sha256": hashlib.sha256(raw).hexdigest(),
            "data": data, "rows": rows}


def merge(inputs: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    nodes: dict[str, dict[str, Any]] = {}
    hints: list[int | None] = []
    for index, item in enumerate(inputs):
        hint = item["data"].get("comment_count_hint")
        if isinstance(hint, int):
            hints.append(hint)
        for row in item["rows"]:
            if not isinstance(row, dict):
                continue
            key = str(row.get("id") or "")
            if not key:
                continue
            current = nodes.setdefault(key, {"id": key, "sources": []})
            for field, value in row.items():
                if field == "sources":
                    continue
                if current.get(field) in (None, "", []) and value not in (None, "", []):
                    current[field] = value
            if index not in current["sources"]:
                current["sources"].append(index)
    return nodes, hints


def topology(nodes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    roots: list[str] = []
    orphans: list[str] = []
    children: dict[str, list[str]] = {key: [] for key in nodes}
    for key, row in nodes.items():
        parent = row.get("parent_id")
        if not parent:
            roots.append(key)
        elif str(parent) in nodes:
            if str(parent) == key:
                orphans.append(key)
            else:
                children[str(parent)].append(key)
        else:
            orphans.append(key)
    return {
        "root_count": len(roots), "parent_edges": sum(len(v) for v in children.values()),
        "orphan_count": len(orphans), "orphans": sorted(orphans),
        "children_counts": {k: len(v) for k, v in children.items() if v},
    }


def copy_receipts(inputs: list[dict[str, Any]], out: Path) -> list[dict[str, Any]]:
    copied: list[dict[str, Any]] = []
    for index, item in enumerate(inputs):
        source_dir = Path(item["path"]).resolve().parent
        target_dir = out / "raw_inputs" / str(index)
        target_dir.mkdir(parents=True, exist_ok=True)
        files: list[dict[str, Any]] = []
        for receipt in item["data"].get("receipts") or []:
            name = receipt.get("raw_file") if isinstance(receipt, dict) else None
            if not isinstance(name, str) or not name:
                continue
            source = source_dir / name
            if not source.is_file():
                continue
            target = target_dir / name
            if not target.exists():
                shutil.copyfile(source, target)
            if target.read_bytes() != source.read_bytes():
                raise ValueError("receipt_copy_mismatch:" + name)
            files.append({"name": name, "sha256": sha256(source),
                          "bytes": source.stat().st_size})
            if receipt.get("http_sha256") and receipt["http_sha256"] != sha256(source):
                raise ValueError("receipt_sha256_mismatch:" + name)
        copied.append({"input": index, "path": item["path"], "files": files})
    return copied


def run(args: argparse.Namespace) -> int:
    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    marker = out / "bilibili-dynamic-union-result.json"
    if marker.exists():
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": "output_directory_already_consumed"}))
        return 2
    paths = [Path(p).resolve() for p in args.input]
    if len(paths) < 2:
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": "at_least_two_inputs_required"}))
        return 2
    for path in paths:
        if not path.is_file():
            print(json.dumps({"schema": SCHEMA, "status": "failed",
                              "error": "input_missing:" + str(path)}))
            return 2
    try:
        inputs = [load_input(path) for path in paths]
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": str(exc)[:200]}, ensure_ascii=True))
        return 2
    nodes, hints = merge(inputs)
    baseline_ids: set[str] = set()
    if args.baseline:
        baseline = load_input(Path(args.baseline).resolve())
        baseline_ids = {str(row.get("id")) for row in baseline["rows"]
                        if isinstance(row, dict) and row.get("id")}
    new_ids = sorted(set(nodes) - baseline_ids) if args.baseline else []
    receipts = copy_receipts(inputs, out)
    result = {
        "schema": SCHEMA, "created_at": utc_now(), "status": "ok",
        "inputs": [{"path": item["path"], "sha256": item["sha256"],
                    "rows": len(item["rows"]),
                    "dynamic_id": item["data"].get("dynamic_id"),
                    "resolved_oid": item["data"].get("resolved_oid"),
                    "root_modes": item["data"].get("root_modes")} for item in inputs],
        "input_count": len(inputs),
        "comment_count_hints": hints,
        "unique_nodes": len(nodes),
        "baseline_nodes": len(baseline_ids) if args.baseline else None,
        "new_nodes_vs_baseline": len(new_ids),
        "new_node_ids": new_ids,
        "topology": topology(nodes),
        "comments": [nodes[key] for key in sorted(nodes)],
        "raw_receipts": receipts,
        "authentication": "none", "cookies_read": False,
        "complete": False,
        "limitations": [
            "Only comments already present in the supplied anonymous results are merged.",
            "Platform totals are hints; hidden, deleted and rate-limited nodes are not proven.",
            "No login, cookie, token or browser profile is read; verification pages are not bypassed.",
        ],
    }
    marker.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("schema", "status", "input_count",
                                             "unique_nodes", "new_nodes_vs_baseline",
                                             "comment_count_hints", "complete")},
                     ensure_ascii=True))
    return 0 if nodes else 2


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", action="append", required=True,
                   help="result JSON from research_bilibili_dynamic_reply_tree.py")
    p.add_argument("--baseline", help="optional earlier result JSON for delta reporting")
    p.add_argument("--output-dir", required=True)
    args = p.parse_args(argv)
    try:
        return run(args)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(json.dumps({"schema": SCHEMA, "status": "failed",
                          "error": str(exc)[:200]}, ensure_ascii=True))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
