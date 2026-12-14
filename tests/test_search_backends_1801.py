# -*- coding: utf-8 -*-
"""Multi-backend search scheduler: 402 / captcha / irrelevance fallback (3.2.0).

Everything runs against a local ThreadingHTTPServer.  Every provider base is redirected
through `PROVIDER_BASE_OVERRIDE` to `http://127.0.0.1:<port>/<provider>`, so no test in
this file can reach the real Internet.
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import research_search_backends as rsb  # noqa: E402

QUERY = "量子纠缠实验"
GOOD_QUERY = "量子纠缠"

# namespace -> {"status": int, "body": str, "ctype": str}
ROUTES: dict[str, dict] = {}


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _serve(self) -> None:  # noqa: C901 - tiny dispatcher
        if self.command == "POST":
            length = int(self.headers.get("Content-Length") or 0)
            if length:
                self.rfile.read(length)
        path = urllib.parse.urlparse(self.path).path
        namespace = path.strip("/").split("/")[0] if path.strip("/") else ""
        spec = ROUTES.get(namespace) or {
            "status": 404, "body": "unknown namespace", "ctype": "text/plain; charset=utf-8",
        }
        body = spec["body"].encode("utf-8") if isinstance(spec["body"], str) else spec["body"]
        self.send_response(int(spec.get("status", 200)))
        self.send_header("Content-Type", spec.get("ctype", "text/html; charset=utf-8"))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = _serve
    do_POST = _serve

    def log_message(self, *args, **kwargs) -> None:  # silence
        return


def _bing_html(*rows) -> str:
    body = "".join(
        f'<li class="b_algo"><h2><a href="{href}">{title}</a></h2>'
        f'<div class="b_caption"><p class="b_lineclamp4">{snippet}</p></div></li>'
        for href, title, snippet in rows
    )
    return f"<html><body><ol>{body}</ol></body></html>"


def _ddg_html(*rows) -> str:
    body = "".join(
        f'<div class="result"><h2 class="result__title">'
        f'<a rel="nofollow" class="result__a" href="{href}">{title}</a></h2>'
        f'<a class="result__snippet">{snippet}</a></div>'
        for href, title, snippet in rows
    )
    return f"<html><body><div id=\"links\">{body}</div></body></html>"


def _baidu_html(*rows) -> str:
    body = "".join(
        f'<div class="result c-container"><h3 class="t"><a href="{href}">{title}</a></h3>'
        f'<div class="c-abstract">{snippet}</div></div>'
        for href, title, snippet in rows
    )
    return f"<html><body><div id=\"content_left\">{body}</div></body></html>"


GOOD_BING = _bing_html(
    ("https://example.org/quantum", "量子纠缠实验首次实现远距离验证", "研究团队在实验室中完成了量子纠缠实验。"),
    ("https://example.org/quantum2", "量子纠缠实验的三种新范式", "第二段摘要说明量子纠缠实验的工程细节。"),
)
GOOD_BAIDU = _baidu_html(
    ("http://www.baidu.com/link?url=AAA", "量子纠缠实验取得进展", "百度百科摘要：量子纠缠实验相关描述。"),
)
IRRELEVANT_BING = _bing_html(
    ("https://openai.com/what-is-ai", "OpenAI — what is AI", "Artificial intelligence explained in plain words."),
    ("https://openai.com/blog", "Introducing new models", "A blog post about model releases and benchmarks."),
)
DUCK_CHALLENGE = (
    "<html><body><h1>很抱歉，暂时无法完成您的请求。</h1>"
    "<p>请选所有含鸭子的方块</p><form><div class='captcha'></div></form></body></html>"
)
BALANCE_402 = "Insufficient Balance: your account balance is not enough for this call."


class SearchBackendTests(unittest.TestCase):
    server: ThreadingHTTPServer
    thread: threading.Thread
    base: str
    client: rsb.HttpClient

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        # Redirect every provider at the fake server: nothing may escape to the Internet.
        for name in rsb.PROVIDERS:
            rsb.PROVIDER_BASE_OVERRIDE[name] = f"{cls.base}/{name}"
        rsb.set_warmup(False)  # no homepage GET, keep the request count deterministic
        cls.client = rsb.HttpClient(timeout=3.0, retries=0, warmup=False)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)
        for name in list(rsb.PROVIDERS):
            rsb.PROVIDER_BASE_OVERRIDE.pop(name, None)
        rsb.set_warmup(True)
        rsb.set_relevance_check(True)

    def setUp(self) -> None:
        ROUTES.clear()
        rsb._HEALTH.clear()
        rsb._RUNTIME_LAST_GOOD = None

    # -- 1. 402 wall -------------------------------------------------------------
    def test_402_insufficient_balance_falls_through(self) -> None:
        ROUTES["ddg_lite"] = {"status": 402, "body": BALANCE_402}
        ROUTES["ddg_html"] = {"status": 200, "body": GOOD_BING}

        payload = rsb.search(QUERY, order=["ddg_lite", "ddg_html"], client=self.client)

        self.assertTrue(payload["ok"], payload)
        self.assertEqual(payload["provider"], "ddg_html")
        self.assertGreaterEqual(payload["count"], 1)
        first = payload["attempts"][0]
        self.assertEqual(first["provider"], "ddg_lite")
        self.assertEqual(first["status"], "fail")
        self.assertEqual(first["reason"], rsb.HTTP_402_BALANCE)
        self.assertIn("ms", first)
        self.assertEqual(payload["attempts"][1]["status"], "ok")
        self.assertTrue(payload["degraded"])  # primary failed

    def test_402_detected_from_body_with_200_status(self) -> None:
        ROUTES["mojeek"] = {"status": 200, "body": "error: insufficient_quota for this key"}
        with self.assertRaises(rsb.ProviderFailure) as ctx:
            rsb.fetch("mojeek", QUERY, 5, 3.0, self.client)
        self.assertEqual(ctx.exception.reason, rsb.HTTP_402_BALANCE)

    # -- 2. captcha wall ---------------------------------------------------------
    def test_202_duck_challenge_is_captcha_and_falls_through(self) -> None:
        ROUTES["ddg_lite"] = {"status": 202, "body": DUCK_CHALLENGE}
        ROUTES["ddg_html"] = {"status": 200, "body": GOOD_BING}

        payload = rsb.search(QUERY, order=["ddg_lite", "ddg_html"], client=self.client)

        self.assertTrue(payload["ok"], payload)
        self.assertEqual(payload["provider"], "ddg_html")
        self.assertEqual(payload["attempts"][0]["reason"], rsb.CAPTCHA)

    def test_200_captcha_page_is_captcha(self) -> None:
        ROUTES["sogou"] = {
            "status": 200,
            "body": "<html><body><div class='tip'>SourceVerifyCode</div>"
                    "<p>访问时间 2026-12-10</p></body></html>",
        }
        with self.assertRaises(rsb.ProviderFailure) as ctx:
            rsb.fetch("sogou", QUERY, 5, 3.0, self.client)
        self.assertEqual(ctx.exception.reason, rsb.CAPTCHA)

    def test_searxng_instance_wall_drops_only_that_instance(self) -> None:
        # searx.be style interstitial: 200 + "Verifying your browser"
        rsb.PROVIDER_BASE_OVERRIDE["searxng"] = ""
        rsb.set_searx_instances(
            [f"{self.base}/searx_walled", f"{self.base}/searx"]
        )
        try:
            ROUTES["searx_walled"] = {
                "status": 200,
                "body": "<html><body>Verifying your browser… Checking your browser</body></html>",
            }
            ROUTES["searx"] = {
                "status": 200,
                "ctype": "application/json; charset=utf-8",
                "body": json.dumps({"results": [
                    {"title": "量子纠缠实验综述", "url": "https://example.org/q",
                     "content": "关于量子纠缠实验的综述文章。"}]}),
            }
            items = rsb.fetch("searxng", QUERY, 5, 3.0, self.client)
        finally:
            rsb.set_searx_instances([])
            rsb.PROVIDER_BASE_OVERRIDE["searxng"] = f"{self.base}/searxng"
            ROUTES.pop("searx_walled", None)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["provider"], "searxng")
        self.assertIn("量子纠缠实验", items[0]["title"])

    # -- 3. irrelevant (rewritten query) -----------------------------------------
    def test_off_topic_results_are_no_longer_rejected_by_the_tool(self) -> None:
        """The tool must not judge topical relevance.

        It used to score results by query-token overlap and raise IRRELEVANT, which sent
        the router to another provider. That judgement belongs to the calling agent: a
        token gate scored "The Chokepoint Economy: How Lithography Equipment Became
        Strategic" at 0 hits and would have thrown it away. Now the first provider's rows
        are returned as-is and the caller decides.
        """
        ROUTES["bing_cn"] = {"status": 200, "body": IRRELEVANT_BING}
        ROUTES["baidu"] = {"status": 200, "body": GOOD_BAIDU}

        payload = rsb.search(QUERY, order=["bing_cn", "baidu"], client=self.client)

        self.assertTrue(payload["ok"], payload)
        self.assertEqual(payload["provider"], "bing_cn", "no relevance-driven fallback")
        self.assertNotEqual(payload["attempts"][0].get("reason"), "IRRELEVANT")
        self.assertTrue(payload["items"], "the rows are handed back for the caller to judge")

    def test_relevance_predicates_are_inert(self) -> None:
        """The old helpers stay importable but never suppress anything."""
        self.assertTrue(rsb.is_relevant("any query", [{"title": "unrelated"}]))
        self.assertEqual(rsb.relevance_hits("any query", [{"title": "unrelated"}]), -1)
        self.assertEqual(rsb.item_hits(["tokens"], {"title": "x"}), -1)
        self.assertEqual(rsb.query_tokens("AI chip export controls"), [])
        # And the gate flag no longer changes behaviour in either direction.
        ROUTES["bing_cn"] = {"status": 200, "body": IRRELEVANT_BING}
        items = rsb.fetch("bing_cn", QUERY, 5, 3.0, self.client)
        self.assertEqual(len(items), 2)

    # -- 4. everything dead ------------------------------------------------------
    def test_all_providers_fail_reports_full_attempts(self) -> None:
        ROUTES["ddg_lite"] = {"status": 402, "body": BALANCE_402}
        ROUTES["ddg_html"] = {"status": 202, "body": DUCK_CHALLENGE}
        ROUTES["baidu"] = {"status": 200, "body": ""}
        order = ["ddg_lite", "ddg_html", "baidu"]

        payload = rsb.search(QUERY, order=order, client=self.client)

        self.assertFalse(payload["ok"])
        self.assertIsNone(payload["provider"])
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["items"], [])
        self.assertTrue(payload["degraded"])
        self.assertEqual(payload["error"], "ALL_PROVIDERS_FAILED")
        self.assertEqual([a["provider"] for a in payload["attempts"]], order)
        reasons = [a["reason"] for a in payload["attempts"]]
        self.assertEqual(reasons, [rsb.HTTP_402_BALANCE, rsb.CAPTCHA, rsb.EMPTY])
        for attempt in payload["attempts"]:
            self.assertEqual(attempt["status"], "fail")
            self.assertIsInstance(attempt["ms"], int)

    # -- 5. normal parsing -------------------------------------------------------
    def test_html_results_have_title_url_snippet(self) -> None:
        ROUTES["baidu"] = {"status": 200, "body": GOOD_BAIDU}
        items = rsb.fetch("baidu", GOOD_QUERY, 10, 3.0, self.client)

        self.assertEqual(len(items), 1)
        item = items[0]
        self.assertEqual(set(item), {"title", "url", "snippet", "provider", "rank"})
        self.assertEqual(item["title"], "量子纠缠实验取得进展")
        self.assertTrue(item["url"].startswith("http"))
        self.assertIn("摘要", item["snippet"])
        self.assertEqual(item["provider"], "baidu")
        self.assertEqual(item["rank"], 1)

    def test_ddg_uddg_redirect_is_unwrapped(self) -> None:
        ROUTES["ddg_lite"] = {
            "status": 200,
            "body": '<html><body><table><tr><td>'
                    "<a rel='nofollow' class='result-link' "
                    "href='//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.org%2Fq%3Fa%3D1&rut=x'>"
                    "量子纠缠实验的完整报告</a></td></tr>"
                    "<tr><td class='result-snippet'>这是一段足够长的摘要文本内容。</td></tr>"
                    "</table></body></html>",
        }
        items = rsb.fetch("ddg_lite", GOOD_QUERY, 5, 3.0, self.client)
        self.assertEqual(items[0]["url"], "https://example.org/q?a=1")
        self.assertIn("摘要", items[0]["snippet"])

    # -- 6. probe matrix ---------------------------------------------------------
    def test_probe_matrix_reports_every_provider(self) -> None:
        ROUTES["ddg_lite"] = {"status": 200, "body": GOOD_BING}
        ROUTES["ddg_html"] = {"status": 402, "body": BALANCE_402}
        ROUTES["bing_cn"] = {"status": 200, "body": DUCK_CHALLENGE}
        ROUTES["baidu"] = {"status": 200, "body": GOOD_BAIDU}
        names = ["ddg_lite", "ddg_html", "bing_cn", "baidu"]

        payload = rsb.probe(names, query=QUERY, limit=3, timeout=3.0,
                            client=self.client, max_workers=4)

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["mode"], "probe")
        self.assertEqual(payload["count_total"], 4)
        self.assertEqual(payload["count_alive"], 2)
        self.assertEqual(payload["alive"], ["ddg_lite", "baidu"])
        self.assertEqual(payload["dead"], ["ddg_html", "bing_cn"])
        rows = {row["provider"]: row for row in payload["rows"]}
        self.assertTrue(rows["ddg_lite"]["ok"])
        self.assertEqual(rows["ddg_html"]["reason"], rsb.HTTP_402_BALANCE)
        self.assertEqual(rows["bing_cn"]["reason"], rsb.CAPTCHA)
        self.assertEqual(rows["baidu"]["count"], 1)
        self.assertIn("量子纠缠实验", rows["ddg_lite"]["sample"])
        for row in payload["rows"]:
            self.assertEqual(set(row) >= {"provider", "ok", "reason", "ms", "count", "sample"}, True)

    def test_probe_cli_runs_and_emits_json(self) -> None:
        ROUTES["ddg_lite"] = {"status": 200, "body": GOOD_BING}
        ROUTES["baidu"] = {"status": 402, "body": BALANCE_402}
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = rsb.main(["probe", "--only", "ddg_lite,baidu", "--query", QUERY,
                             "--limit", "2", "--timeout", "3", "--no-warmup", "--no-cache"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["count_total"], 2)
        self.assertTrue(payload["usable"])

    # -- 7. last_good + provider_health ------------------------------------------
    def test_last_good_is_persisted_and_promoted(self) -> None:
        ROUTES["ddg_lite"] = {"status": 402, "body": BALANCE_402}
        ROUTES["ddg_html"] = {"status": 200, "body": GOOD_BING}
        with tempfile.TemporaryDirectory() as tmp:
            cache = rsb.Cache(Path(tmp))
            first = rsb.search(QUERY, order=["ddg_lite", "ddg_html"],
                               client=self.client, cache=cache)
            self.assertEqual(first["provider"], "ddg_html")
            saved = json.loads((Path(tmp) / rsb.LAST_GOOD_FILE).read_text(encoding="utf-8"))
            self.assertEqual(saved["provider"], "ddg_html")
            self.assertEqual(cache.last_good(), "ddg_html")

            # `auto` with no explicit list must start from the previous winner.
            second = rsb.search(QUERY, client=self.client, cache=cache)
            self.assertEqual(second["provider"], "ddg_html")
            self.assertEqual(second["attempts"][0]["provider"], "ddg_html")
            self.assertFalse(second["degraded"])

    def test_provider_health_is_reported(self) -> None:
        ROUTES["ddg_lite"] = {"status": 402, "body": BALANCE_402}
        ROUTES["ddg_html"] = {"status": 200, "body": GOOD_BING}
        payload = rsb.search(QUERY, order=["ddg_lite", "ddg_html"], client=self.client)

        health = payload["provider_health"]
        self.assertEqual(health["ddg_lite"]["ok"], False)
        self.assertEqual(health["ddg_lite"]["last_reason"], rsb.HTTP_402_BALANCE)
        self.assertIsNone(health["ddg_lite"]["last_ok_at"])
        self.assertEqual(health["ddg_html"]["ok"], True)
        self.assertIsNone(health["ddg_html"]["last_reason"])
        self.assertTrue(health["ddg_html"]["last_ok_at"])
        self.assertNotIn("baidu", health)  # never touched in this run


if __name__ == "__main__":
    unittest.main(verbosity=2)
