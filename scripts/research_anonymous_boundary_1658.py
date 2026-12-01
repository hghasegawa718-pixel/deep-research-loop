"""Collect hash-bound anonymous boundary receipts for public platform endpoints.

No login, cookie, token, browser profile, captcha solve, identity rotation or
paid call. Each response body is saved verbatim with its SHA-256 in the result.
"""
from __future__ import annotations
import os

import argparse
import datetime
import hashlib
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36")
MOBILE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
             "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 "
             "Mobile/15E148 Safari/604.1")

PROBES = [
    {
        "name": "instagram_embed",
        "url": "https://www.instagram.com/p/DfajF1zvsbl/embed/captioned/",
        "headers": {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"},
        "markers": ["View all ", "comments", "login"],
    },
    {
        "name": "instagram_rest_comments",
        "url": "https://i.instagram.com/api/v1/media/4024683550010689253/comments/",
        "headers": {"User-Agent": "Instagram 219.0.0.12.117 Android",
                    "X-IG-App-ID": "936619743392459", "Accept": "*/*"},
        "markers": ["\"status\": \"fail\"", "status_code", "login_required"],
    },
    {
        "name": "facebook_plugin_comments",
        "url": ("https://www.facebook.com/plugins/comments.php?href=https%3A%2F%2F"
                "www.facebook.com%2FNASA%2Fposts%2F10160145813155587&numposts=20"),
        "headers": {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"},
        "markers": ["comment_content", "login", "feedback.php"],
    },
    {
        "name": "dianping_shop_page",
        "url": "https://www.dianping.com/shop/H9dNInbVZA9jJ5qH",
        "headers": {"User-Agent": MOBILE_UA, "Accept": "text/html,application/xhtml+xml"},
        "markers": ["verify.meituan.com", "shopuuidencrypt", "allReview", "spiderindefence"],
    },
    {
        "name": "dianping_all_review",
        "url": ("https://www.dianping.com/ajax/json/shopDynamic/allReview?shopId="
                "H9dNInbVZA9jJ5qH&pageSize=10&pageNo=1&iMean=all&isFilter=false"),
        "headers": {"User-Agent": MOBILE_UA, "Referer": "https://www.dianping.com/shop/H9dNInbVZA9jJ5qH",
                    "X-Requested-With": "XMLHttpRequest", "Accept": "application/json, text/plain, */*"},
        "markers": ["reviewList", "404", "verify", "login"],
    },
    {
        "name": "reddit_api_json",
        "url": "https://api.reddit.com/comments/1xtzyoo?limit=100",
        "headers": {"User-Agent": UA, "Accept": "application/json"},
        "markers": ["blocked", "whoa there", "login", "\"kind\""],
    },
    {
        "name": "reddit_old_json",
        "url": "https://old.reddit.com/r/technology/comments/1xtzyoo/.json?limit=100",
        "headers": {"User-Agent": UA, "Accept": "application/json"},
        "markers": ["blocked", "whoa there", "login", "\"kind\""],
    },
]


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def fetch(probe, opener, timeout):
    try:
        with opener.open(Request(probe["url"], headers=probe["headers"]), timeout=timeout) as response:
            raw = response.read(2_000_001)
            return {"http_status": response.status, "final_url": response.geturl(),
                    "content_type": response.headers.get("Content-Type"), "raw": raw[:2_000_000],
                    "error": None}
    except HTTPError as exc:
        return {"http_status": exc.code, "final_url": exc.geturl(),
                "content_type": exc.headers.get("Content-Type"), "raw": exc.read(2_000_000),
                "error": f"http_{exc.code}"}
    except (URLError, TimeoutError, OSError) as exc:
        return {"http_status": None, "final_url": probe["url"], "content_type": None,
                "raw": b"", "error": f"{type(exc).__name__}: {exc}"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--proxy", default=(os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or ""))
    parser.add_argument("--timeout", type=int, default=25)
    args = parser.parse_args()
    out = Path(args.output_dir).resolve()
    if (out / "anonymous-boundary-result.json").exists():
        raise SystemExit("output_directory_already_consumed")
    out.mkdir(parents=True, exist_ok=False)
    opener = build_opener(ProxyHandler({"http": args.proxy, "https": args.proxy})) if args.proxy else build_opener()
    probes = []
    for probe in PROBES:
        result = fetch(probe, opener, args.timeout)
        name = probe["name"]
        raw = result.pop("raw")
        (out / f"{name}.body").write_bytes(raw)
        text = raw.decode("utf-8", "replace")
        item = dict(result)
        item.update({
            "name": name,
            "request_url": probe["url"],
            "request_headers": probe["headers"],
            "bytes": len(raw),
            "body_sha256": sha256(raw),
            "markers": {marker: text.count(marker) for marker in probe["markers"]},
        })
        probes.append(item)
    result = {
        "schema": "research-anonymous-boundary-v1",
        "retrieved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "ok",
        "proxy": args.proxy,
        "authentication": "none",
        "cookies_read": False,
        "login_state_read": False,
        "browser_profile_read": False,
        "challenge_solved": False,
        "identity_rotated": False,
        "paid_calls": 0,
        "complete": False,
        "probes": probes,
    }
    (out / "anonymous-boundary-result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    digest = sha256((out / "anonymous-boundary-result.json").read_bytes())
    print(json.dumps({"schema": result["schema"], "status": "ok",
                      "result_sha256": digest, "probe_count": len(probes)}, ensure_ascii=True))


if __name__ == "__main__":
    main()
