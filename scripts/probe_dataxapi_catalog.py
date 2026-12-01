"""Fetch DataXAPI's free, key-less catalog and save byte-exact receipts.

No API key is read, no paid endpoint is called. The catalog is public metadata.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os
from pathlib import Path
import requests

BASE = "https://api.dataxapi.com"
QUERIES = [
    "wechat article comments", "wechat channels comments",
    "kuaishou comment replies", "douyin comment replies",
    "zhihu comments replies", "xiaohongshu comments replies",
    "weibo comments replies", "tiktok comments replies",
    "instagram comments replies", "facebook post comments",
    "reddit post comments", "youtube comment replies",
    "bilibili video comments", "x user posts search",
    "dianping reviews", "amap poi reviews", "jd product reviews",
    "taobao product reviews", "douban group", "qq channel", "fliggy reviews",
]


def utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def fetch(url: str, proxy: str | None, timeout: int) -> tuple[int, bytes, dict]:
    proxies = {"http": proxy, "https": proxy} if proxy else None
    response = requests.get(url, proxies=proxies, timeout=timeout,
                            headers={"Accept": "application/json", "User-Agent": "deep-research-loop-catalog-probe/1"})
    return response.status_code, response.content, dict(response.headers)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--proxy", default=None)
    parser.add_argument("--timeout", type=int, default=30)
    args = parser.parse_args()
    out = Path(args.output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    report = {"schema": "research-dataxapi-catalog-probe-v1", "retrieved_at": utc_now(),
              "base": BASE, "key_used": False, "paid_calls": 0, "requests": []}
    for name, path in [("capabilities", "/v1/catalog/capabilities"),
                       ("status", "/v1/catalog/status")]:
        status, body, _ = fetch(BASE + path, args.proxy, args.timeout)
        target = out / (name + ".json")
        target.write_bytes(body)
        row = {"name": name, "path": path, "http_status": status,
               "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
               "file": target.name}
        report["requests"].append(row)
        if status != 200:
            report["error"] = f"{name} returned HTTP {status}"
            break
    if not report.get("error"):
        catalog = json.loads((out / "capabilities.json").read_text(encoding="utf-8"))
        report["revision"] = catalog.get("data", {}).get("revision")
        report["capability_count"] = len(catalog.get("data", {}).get("capabilities", []))
        contracts: dict[str, dict] = {}
        for query in QUERIES:
            status, body, _ = fetch(BASE + "/v1/catalog/search?query=" +
                                    requests.utils.quote(query), args.proxy, args.timeout)
            slug = query.replace(" ", "-")
            target = out / ("search-" + slug + ".json")
            target.write_bytes(body)
            report["requests"].append({"name": "search", "query": query,
                "http_status": status, "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(), "file": target.name})
            if status == 200:
                for match in json.loads(body.decode("utf-8")).get("data", {}).get("matches", []):
                    if match.get("id"):
                        contracts[match["id"]] = match
        contract_path = out / "contracts.json"
        contract_raw = (json.dumps(contracts, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        contract_path.write_bytes(contract_raw)
        report["contracts"] = {"count": len(contracts), "sha256": hashlib.sha256(contract_raw).hexdigest(),
                               "file": contract_path.name}
    (out / "probe-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("schema", "revision", "capability_count", "error")}, ensure_ascii=True))
    return 0 if not report.get("error") else 2


if __name__ == "__main__":
    raise SystemExit(main())
