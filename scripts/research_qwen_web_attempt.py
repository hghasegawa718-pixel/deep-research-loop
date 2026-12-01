"""Keep a Qwen web attempt resumable across chats without operating a browser."""

import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


PREFLIGHT = {
    "binding_lost",
    "browser_unavailable",
    "page_unavailable",
    "site_gate",
    "input_unverified",
    "input_verified",
}


def fingerprint(path):
    raw = Path(path).read_bytes()
    if not raw.decode("utf-8").strip():
        raise ValueError("Input must contain nonempty UTF-8 text.")
    return hashlib.sha256(raw).hexdigest(), len(raw)


def record(args):
    path = Path(args.state)
    if args.action != "init" and not path.is_file():
        raise ValueError("Attempt record is missing. Locate the existing record before resuming.")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, "
            "recorded_at TEXT DEFAULT CURRENT_TIMESTAMP, event TEXT, detail TEXT)"
        )
        rows = db.execute("SELECT recorded_at, event, detail FROM events ORDER BY seq").fetchall()
        event, detail = args.action, {}
        if event == "init":
            if rows:
                raise ValueError("This attempt already exists. Use status to resume it.")
            sha, size = fingerprint(args.prompt)
            detail = {"prompt_sha256": sha, "prompt_utf8_bytes": size}
        elif not rows:
            raise ValueError("Attempt was never initialized.")
        else:
            original = json.loads(rows[0][2])
            stage = rows[-1][1]
            if event in PREFLIGHT and stage not in (PREFLIGHT | {"init"}):
                raise ValueError("A send may already have happened. Observe the original attempt.")
            if event in {"input_verified", "reserve"}:
                if args.observed_sha256 != original["prompt_sha256"]:
                    raise ValueError("The observed editor text does not match the frozen prompt.")
                if event == "reserve" and stage != "input_verified":
                    raise ValueError("Verify the complete editor text before reserving a send.")
                detail = {"editor_sha256": args.observed_sha256}
            if event == "submitted" and stage not in {"reserve", "uncertain"}:
                raise ValueError("Submission belongs to a reserved attempt.")
            if event == "uncertain" and stage != "reserve":
                raise ValueError("Uncertainty applies to a reserved send without confirmation.")
            if event == "reply_saved":
                if stage != "submitted":
                    raise ValueError("Confirm the original user message before recording its reply.")
                sha, size = fingerprint(args.reply)
                detail = {"reply_sha256": sha, "reply_utf8_bytes": size}
        if event != "status":
            db.execute("INSERT INTO events(event, detail) VALUES (?, ?)", (event, json.dumps(detail)))
            rows = db.execute("SELECT recorded_at, event, detail FROM events ORDER BY seq").fetchall()

    stage = rows[-1][1]
    if stage in {"reserve", "uncertain"}:
        submission = "unknown"
    elif stage in {"submitted", "reply_saved"}:
        submission = "observed"
    else:
        submission = "not_sent"
    return {
        "service": "Qwen",
        "route": "official_web_ui",
        "stage": stage,
        "submission": submission,
        "same_attempt_may_send": submission == "not_sent",
        "events": [
            {"time_utc": time, "event": name, **json.loads(data)} for time, name, data in rows
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", required=True, help="Writing attempt SQLite file")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("init").add_argument("--prompt", required=True)
    for event in sorted(PREFLIGHT | {"status", "reserve", "submitted", "uncertain", "reply_saved"}):
        command = sub.add_parser(event)
        if event in {"input_verified", "reserve"}:
            command.add_argument("--observed-sha256", required=True)
        if event == "reply_saved":
            command.add_argument("--reply", required=True)
    try:
        print(json.dumps(record(parser.parse_args()), indent=2))
    except (ValueError, OSError, sqlite3.Error) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
