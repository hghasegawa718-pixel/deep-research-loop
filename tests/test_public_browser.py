import json
from pathlib import Path
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_community as community
import research_public_browser as browser
import research_runtime as runtime


FAKE_BROWSER = r'''
let raw = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", chunk => raw += chunk);
process.stdin.on("end", () => {
  const task = JSON.parse(raw);
  const url = task.url;
  if (url.includes("captcha")) {
    console.log(JSON.stringify({
      ok: true, title: "百度安全验证", url, text: "百度安全验证"
    }));
  } else if (url.includes("partial")) {
    console.log(JSON.stringify({
      ok: true,
      title: "公开帖子",
      url,
      text: "楼主正文已经可见。\n全部回复。\n登录后查看全部评论内容"
    }));
  } else if (url.includes("redirected")) {
    console.log(JSON.stringify({
      ok: true,
      title: "Region notice",
      url: "https://www.tiktok.com/in/about",
      text: "The service is not available in your region"
    }));
  } else {
    console.log(JSON.stringify({
      ok: true, title: "公开微博", url, text: "公开正文内容"
    }));
  }
});
'''


class PublicBrowserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.fake = self.root / "fake-browser.mjs"
        self.fake.write_text(FAKE_BROWSER, encoding="utf-8")
        self.addCleanup(self.temp.cleanup)

    def run_page(self, url, name):
        return browser.main([
            "--platform", "weibo" if "weibo" in url else "tieba",
            "--url", url,
            "--output-dir", str(self.root / name),
            "--browser-script", str(self.fake),
            "--wait-ms", "0",
        ])

    def test_public_text_is_saved_without_browser_state(self):
        code = self.run_page(
            "https://weibo.com/2/detail/5365249417150893", "ok"
        )
        self.assertEqual(code, 0)
        report = json.loads(
            (self.root / "ok/public-browser-result.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["status"], "ok")
        self.assertIn("公开正文内容", report["text"])
        self.assertFalse(report["security_challenge_visible"])
        self.assertEqual(report["files"][0]["relative_path"], "page.txt")

    def test_visible_login_gate_marks_partial_not_full_failure(self):
        code = self.run_page("https://tieba.baidu.com/p/partial?pn=1", "partial")
        self.assertEqual(code, 0)
        report = json.loads(
            (self.root / "partial/public-browser-result.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["status"], "visible_public_partial")
        self.assertTrue(report["login_gate_visible"])

    def test_security_challenge_is_explicit(self):
        code = self.run_page("https://tieba.baidu.com/p/captcha", "captcha")
        self.assertEqual(code, 2)
        report = json.loads(
            (self.root / "captcha/public-browser-result.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["status"], "access_challenge")
        self.assertTrue(report["security_challenge_visible"])
        self.assertIn(
            "confirm you are human",
            " ".join(browser.SECURITY_MARKERS),
        )

    def test_redirect_to_region_notice_is_not_accepted_as_video(self):
        code = browser.main([
            "--platform", "tiktok",
            "--url", "https://www.tiktok.com/@redirected/video/7660312287953161502",
            "--output-dir", str(self.root / "redirected"),
            "--browser-script", str(self.fake),
            "--wait-ms", "0",
        ])
        self.assertEqual(code, 2)
        report = json.loads(
            (self.root / "redirected/public-browser-result.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["status"], "redirected_or_region_limited")
        self.assertTrue(report["redirected_or_region_limited"])

    def test_host_and_runtime_action_are_narrow(self):
        with self.assertRaisesRegex(ValueError, "host_does_not_match"):
            browser.canonical_url("tieba", "https://example.com/p/1")
        schema = runtime.action_schema("public_browser")
        self.assertEqual(schema["capability"], "web")
        valid = {
            "capability": "web",
            "kind": "public_browser",
            "community_platforms": ["weibo"],
            "payload": {
                "platform": "weibo",
                "url": "https://weibo.com/2/detail/5365249417150893",
                "output_dir": "task/weibo",
                "wait_ms": 9000,
                "scrolls": 0,
                "text_limit": 120000,
                "timeout": 45000,
            },
        }
        self.assertTrue(community.valid_public_browser_read(valid))
        facebook = {
            **valid,
            "community_platforms": ["facebook"],
            "payload": {
                **valid["payload"],
                "platform": "facebook",
                "url": "https://www.facebook.com/openai/posts/example/123/",
            },
        }
        self.assertTrue(community.valid_public_browser_read(facebook))
        invalid = {
            **valid,
            "payload": {**valid["payload"], "platform": "facebook"},
        }
        self.assertFalse(community.valid_public_browser_read(invalid))

    def test_facebook_public_post_preserves_visible_partial_text(self):
        code = browser.main([
            "--platform", "facebook",
            "--url", "https://www.facebook.com/openai/posts/example/123/",
            "--output-dir", str(self.root / "facebook"),
            "--browser-script", str(self.fake),
            "--wait-ms", "0",
        ])
        self.assertEqual(code, 0)
        report = json.loads(
            (self.root / "facebook/public-browser-result.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["platform"], "facebook")


if __name__ == "__main__":
    unittest.main()
