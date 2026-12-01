"""Record the anonymous boundary for Zhihu question comments.

Earlier probes used the legacy endpoints without the normal page Referer or
with offset=0. This adapter probes the current comment_v5 question route with
the same Referer and offset shape that works for article comments, plus the
legacy alternatives. Site-issued redirect values in 403 JSON are never
persisted; only status, byte count and SHA-256 are written. No login, Cookie,
token, browser profile, CAPTCHA bypass or identity/IP rotation is used.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import ProxyHandler, Request, build_opener

SCHEMA = "research-zhihu-question-comment-boundary-v1"
DEFAULT_URL = "https://www.zhihu.com/question/543841577"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/140.0.0.0 Safari/537.36"


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def parse_proxy(value: str | None) -> str | None:
    if not value:
        return None
    parsed = urlparse(value if "://" in value else "http://" + value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or not parsed.port:
        raise ValueError("proxy_must_be_credential_free_host_colon_port")
    if parsed.username or parsed.password:
        raise ValueError("proxy_must_not_contain_credentials")
    return f"{parsed.scheme}://{parsed.hostname}:{parsed.port}"


def question_id(value: str) -> str:
    match = re.search(r"(?:question/|question_)(\d+)", value)
    candidate = match.group(1) if match else value.strip()
    if not candidate.isdigit():
        raise ValueError("question_id_or_url_required")
    return candidate


def endpoints(qid: str) -> list[str]:
    return [
        f"https://www.zhihu.com/api/v4/comment_v5/questions/{qid}/root_comment?limit=20&order_by=score",
        f"https://www.zhihu.com/api/v4/comment_v5/questions/{qid}/root_comment?limit=20&order_by=ts",
        f"https://www.zhihu.com/api/v4/comment_v5/questions/{qid}/root_comment?limit=20&order_by=created",
        f"https://www.zhihu.com/api/v4/questions/{qid}/comments?limit=20&order=normal&status=open",
        f"https://www.zhihu.com/api/v4/comment_v5/answers/{qid}/root_comment?limit=20&order_by=score",
    ]


def fetch(url: str, referer: str, timeout: int, proxy: str | None) -> dict:
    handlers = []
    if proxy:
        handlers.append(ProxyHandler({"http": proxy, "https": proxy}))
    opener = build_opener(*handlers)
    request = Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Referer": referer,
        "x-requested-with": "XMLHttpRequest",
    })
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read()
            status = response.status
    except HTTPError as exc:
        raw = exc.read() or b""
        status = exc.code
    except (URLError, TimeoutError, OSError):
        raw = b""
        status = None
    row = {
        "url": url,
        "retrieved_at": utc_now(),
        "http_status": status,
        "raw_bytes": len(raw),
        "raw_sha256": sha256(raw),
        "error": None if status == 200 else f"HTTP {status}" if status else "transport_error",
    }
    # The body is intentionally discarded: 403 payloads can carry site-issued
    # session values. Only a coarse JSON classification is retained.
    if status == 200:
        try:
            payload = json.loads(raw.decode("utf-8"))
            data = payload.get("data") if isinstance(payload, dict) else None
            row["read"] = len(data) if isinstance(data, list) else 0
        except (ValueError, UnicodeDecodeError):
            row["read"] = 0
            row["error"] = "invalid_json"
    else:
        row["read"] = 0
    return row


def collect(qid: str, output_dir: Path, timeout: int, proxy: str | None) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("output_dir_must_be_absent_or_empty")
    output_dir.mkdir(parents=True, exist_ok=True)
    referer = f"https://www.zhihu.com/question/{qid}"
    rows = [fetch(url, referer, timeout, proxy) for url in endpoints(qid)]
    available = any(row.get("read", 0) > 0 for row in rows)
    result = {
        "schema": SCHEMA,
        "ok": True,
        "generated_at": utc_now(),
        "question_url": referer,
        "proxy": proxy,
        "available": available,
        "complete": False,
        "requests": len(rows),
        "classification": "anonymous_question_comment_window_unreadable" if not available else "readable_sample",
        "rows": rows,
        "limitations": [
            "403 payloads and any site-issued session values are discarded; only status, byte count and SHA-256 are retained.",
            "The routes use the normal page Referer and omit offset, matching the working article-comment request shape.",
            "No login, Cookie, token, browser profile, CAPTCHA bypass or identity/IP rotation is used.",
        ],
    }
    (output_dir / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--timeout", type=int, default=25)
    parser.add_argument("--proxy", help="optional credential-free http(s) host:port")
    args = parser.parse_args(argv)
    try:
        proxy = parse_proxy(args.proxy)
        qid = question_id(args.url)
        result = collect(qid, Path(args.output_dir), args.timeout, proxy)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": {"code": "INVALID_ARGUMENT", "detail": str(exc)}}))
        return 2
    print(json.dumps({
        "ok": True, "schema": SCHEMA, "available": result["available"],
        "complete": result["complete"], "classification": result["classification"],
        "requests": result["requests"], "output_dir": args.output_dir,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
