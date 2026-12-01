"""Record the anonymous boundary for WeChat official-account article comments.

Earlier work recorded `no session` without confirming the article's real
comment_id. This adapter first reads the public article HTML, extracts the
public article identifiers (`biz`, `appmsgid`, `idx`, `comment_id`) and then
probes the first-party `appmsg_comment` endpoint with several ordinary
parameter shapes. Article HTML and response bodies are hashed but never
persisted, because they can carry site-issued values. No login, Cookie, token,
browser profile, CAPTCHA bypass or identity/IP rotation is used.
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

SCHEMA = "research-wechat-comment-boundary-v1"
DEFAULT_URL = "https://mp.weixin.qq.com/s/hz9JXtJeUPRfUGzfD-pZuA"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
BIZ_RE = re.compile(r'var\s+biz\s*=\s*["\']([^"\']+)["\']')
APPMSGID_RE = re.compile(r'var\s+appmsgid\s*=\s*["\'](\d+)["\']')
IDX_RE = re.compile(r'var\s+idx\s*=\s*["\'](\d+)["\']')
CID_RE = re.compile(r'comment_id:\s*["\'](\d+)["\']')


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


def fetch(url: str, referer: str, timeout: int, proxy: str | None) -> dict:
    handlers = []
    if proxy:
        handlers.append(ProxyHandler({"http": proxy, "https": proxy}))
    opener = build_opener(*handlers)
    request = Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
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
    return {"url": url, "http_status": status, "raw": raw,
            "retrieved_at": utc_now(), "raw_bytes": len(raw),
            "raw_sha256": sha256(raw)}


def identifiers(raw: bytes) -> dict:
    text = raw.decode("utf-8", "replace")
    def first(pattern: re.Pattern) -> str | None:
        match = pattern.search(text)
        return match.group(1) if match else None
    return {
        "biz": first(BIZ_RE),
        "appmsgid": first(APPMSGID_RE),
        "idx": first(IDX_RE),
        "comment_id": first(CID_RE),
        "preload_comment_list_present": "preload_comment_list" in text,
    }


def endpoint_rows(ids: dict) -> list[dict]:
    biz = ids.get("biz") or ""
    mid = ids.get("appmsgid") or ""
    idx = ids.get("idx") or "1"
    cid = ids.get("comment_id") or ""
    base = "https://mp.weixin.qq.com/mp/appmsg_comment?action=getcomment"
    queries = [
        f"__biz={biz}&appmsgid={mid}&idx={idx}&comment_id={cid}&offset=0&limit=30&f=json",
        f"__biz={biz}&appmsgid={mid}&idx={idx}&offset=0&limit=30&f=json",
        f"scene=1&__biz={biz}&appmsgid={mid}&idx={idx}&comment_id={cid}&offset=0&limit=30&f=json",
        f"__biz={biz}&mid={mid}&idx={idx}&comment_id={cid}&offset=0&limit=30&f=json",
        f"__biz={biz}&appmsgid={mid}&idx={idx}&comment_id={cid}&limit=30&f=json",
    ]
    return [{"url": base + "&" + q, "query": q} for q in queries]


def collect(url: str, output_dir: Path, timeout: int, proxy: str | None) -> dict:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("output_dir_must_be_absent_or_empty")
    output_dir.mkdir(parents=True, exist_ok=True)
    article = fetch(url, "https://mp.weixin.qq.com/", timeout, proxy)
    ids = identifiers(article["raw"])
    rows = []
    readable = 0
    for item in endpoint_rows(ids):
        got = fetch(item["url"], url, timeout, proxy)
        body = got["raw"]
        try:
            payload = json.loads(body.decode("utf-8"))
            errmsg = payload.get("errmsg") or (payload.get("base_resp") or {}).get("errmsg")
            comments = payload.get("comment") or {}
            count = len(comments.get("comment_list") or []) if isinstance(comments, dict) else 0
        except (ValueError, UnicodeDecodeError):
            errmsg = None
            count = 0
        readable += count
        rows.append({
            "url": item["url"], "http_status": got["http_status"],
            "retrieved_at": got["retrieved_at"], "raw_bytes": got["raw_bytes"],
            "raw_sha256": got["raw_sha256"], "errmsg": errmsg, "comments_read": count,
        })
    result = {
        "schema": SCHEMA,
        "ok": True,
        "generated_at": utc_now(),
        "article_url": url,
        "proxy": proxy,
        "article_status": article["http_status"],
        "article_bytes": article["raw_bytes"],
        "article_sha256": article["raw_sha256"],
        "identifiers": ids,
        "available": readable > 0,
        "complete": False,
        "comments_read": readable,
        "requests": 1 + len(rows),
        "classification": "wechat_article_comments_need_session" if readable == 0 else "readable_sample",
        "rows": rows,
        "limitations": [
            "Article HTML and all response bodies are hashed but never written; site-issued values stay out of the deliverable.",
            "comment_id is taken from the public article page, so `no session` is not explained by a missing identifier.",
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
        result = collect(args.url, Path(args.output_dir), args.timeout, parse_proxy(args.proxy))
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": {"code": "INVALID_ARGUMENT", "detail": str(exc)}}))
        return 2
    print(json.dumps({
        "ok": True, "schema": SCHEMA, "available": result["available"],
        "complete": result["complete"], "classification": result["classification"],
        "comments_read": result["comments_read"], "requests": result["requests"],
        "output_dir": args.output_dir,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
