import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_agent_reach as reach
import research_agent_reach_setup as setup
import research_community as community
import research_runtime as runtime


FAKE_REACH = r'''
import json
import os
import sys

mode = os.environ.get("FAKE_REACH_MODE", "success")
args = sys.argv[1:]
log = os.environ.get("FAKE_REACH_LOG")
if log:
    from pathlib import Path
    Path(log).write_text(json.dumps(args), encoding="utf-8")
if mode == "success":
    print(json.dumps({
        "schema_version": 1,
        "ok": True,
        "items": [{
            "title": "Fixture post",
            "url": "https://www.reddit.com/r/test/comments/abc/fixture/",
            "author": "fixture",
            "text": "Fixture body",
        }],
        "meta": {"attempts": [{"backend": "public-web", "result": "ok"}]},
        "error": None,
    }))
elif mode == "login":
    print(json.dumps({
        "schema_version": 1,
        "ok": False,
        "items": [],
        "meta": {"attempts": [{"backend": "opencli", "result": "NEED_LOGIN"}]},
        "error": {
            "code": "NEED_LOGIN",
            "message": "Not logged into x.com (no ct0 cookie)",
            "hint": "Run the normal login handoff.",
        },
    }))
    raise SystemExit(1)
elif mode == "instagram_login_hint":
    print(json.dumps({
        "schema_version": 1,
        "ok": False,
        "items": [],
        "meta": {"attempts": [{"backend": "opencli", "result": "UPSTREAM_BROKEN"}]},
        "error": {
            "code": "UPSTREAM_BROKEN",
            "message": "HTTP 404 - make sure you are logged in to Instagram",
            "hint": None,
        },
    }))
    raise SystemExit(1)
'''


class AgentReachTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.fake = self.root / "fake_reach.py"
        self.fake.write_text(FAKE_REACH, encoding="utf-8")
        self.log = self.root / "args.json"
        self.env = mock.patch.dict(os.environ, {
            "FAKE_REACH_LOG": str(self.log),
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.addCleanup(self.temp.cleanup)

    def run_main(self, mode, extra=None):
        os.environ["FAKE_REACH_MODE"] = mode
        base = [
            "--platform", "reddit",
            "--action", "search",
            "--input", "offline fixture",
            "--output-dir", str(self.root / mode),
        ]
        with mock.patch.object(
            reach,
            "build_command",
            return_value=[sys.executable, str(self.fake), *(extra or [])],
        ), mock.patch.object(
            reach,
            "resolve_agent_reach",
            return_value=(sys.executable, "test fixture"),
        ):
            return reach.main(base + (extra or []))

    def test_success_preserves_raw_envelope_and_receipt(self):
        code = self.run_main("success")
        self.assertEqual(code, 0)
        report = json.loads(
            (self.root / "success/agent-reach-result.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["schema"], reach.SCHEMA)
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["items"][0]["title"], "Fixture post")
        self.assertEqual(report["files"][0]["relative_path"], "agent-reach-envelope.json")
        self.assertTrue(
            (self.root / "success/agent-reach-envelope.json").is_file()
        )

    def test_login_required_is_stable_and_not_retried(self):
        code = self.run_main("login")
        self.assertEqual(code, 3)
        report = json.loads(
            (self.root / "login/agent-reach-result.json").read_text(encoding="utf-8")
        )
        self.assertEqual(report["status"], "login_required")
        self.assertEqual(report["error"]["code"], "NEED_LOGIN")
        self.assertTrue(report["error"]["requires_user_login"])
        self.assertFalse(report["automatic_retries"])

    def test_instagram_404_login_hint_is_normalized(self):
        self.assertEqual(
            reach.normalize_error({
                "error": {
                    "code": "UPSTREAM_BROKEN",
                    "message": "HTTP 404 - make sure you are logged in to Instagram",
                }
            })["code"],
            "NEED_LOGIN",
        )

    def test_url_sanitization_preserves_only_public_identifiers(self):
        self.assertEqual(
            reach.sanitize_url_text(
                "https://www.xiaohongshu.com/explore/abc?xsec_token=public&trace=secret"
            ),
            "https://www.xiaohongshu.com/explore/abc?[redacted]",
        )
        self.assertEqual(
            reach.sanitize_url_text(
                "https://www.xiaohongshu.com/explore/abc?xsec_token=public"
            ),
            "https://www.xiaohongshu.com/explore/abc?xsec_token=public",
        )
        self.assertEqual(
            reach.sanitize_url_text(
                "https://x.com/user/status/123?s=20&t=token"
            ),
            "https://x.com/user/status/123?s=20&t=token",
        )

    def test_runtime_and_community_schema_are_narrow(self):
        schema = runtime.action_schema("agent_reach")
        self.assertEqual(schema["capability"], "web")
        self.assertIn("platform", schema["payload"])
        valid = {
            "capability": "web",
            "kind": "agent_reach",
            "community_platforms": ["reddit"],
            "payload": {
                "platform": "reddit",
                "action": "search",
                "input": "public fixture",
                "output_dir": "task/reach-01",
                "backend": "public-web",
                "limit": 5,
                "timeout": 90,
            },
        }
        self.assertTrue(community.valid_agent_reach(valid))
        invalid = {
            **valid,
            "payload": {
                **valid["payload"],
                "platform": "instagram",
                "action": "search",
            },
        }
        self.assertFalse(community.valid_agent_reach(invalid))
        web = {
            **valid,
            "community_platforms": ["tiktok"],
            "payload": {
                **valid["payload"],
                "platform": "web",
                "action": "search",
                "backend": "exa",
            },
        }
        self.assertTrue(community.valid_agent_reach(web))

    def test_bundled_assets_include_agent_reach_and_facebook(self):
        if not setup.BROWSER_BUNDLE.is_file():
            self.skipTest("bundled agent-reach runtime archives are not shipped in this checkout")
        report = setup.verify_assets()
        self.assertEqual(report["status"], "ok", report["errors"])
        names = {path.name for path in setup.WHEEL_ROOT.glob("*.whl")}
        self.assertTrue(any(name.startswith(f"agent_reach-{setup.AGENT_REACH_VERSION}-") for name in names))
        self.assertTrue(any(name.startswith("aiotieba-4.8.4-") for name in names))
        self.assertTrue(setup.BROWSER_BUNDLE.is_file())
        self.assertTrue(setup.NODE_ARCHIVE.is_file())
        self.assertTrue(setup.PLAYWRIGHT_ARCHIVE.is_file())
        self.assertTrue(setup.FFMPEG_ARCHIVE.is_file())
        catalog = json.loads(
            (setup.SKILL_ROOT / "assets/social-routes.json").read_text(encoding="utf-8")
        )
        self.assertIn("facebook", {row["id"] for row in catalog["platforms"]})

    def test_bundled_runtime_precedes_global_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "runtime"
            command = root / ("venv/Scripts/agent-reach.exe" if os.name == "nt"
                              else "venv/bin/agent-reach")
            command.parent.mkdir(parents=True)
            command.write_bytes(b"fixture")
            with mock.patch.dict(
                os.environ, {"DEEP_RESEARCH_AGENT_REACH_HOME": str(root)}
            ):
                selected, source = reach.resolve_agent_reach()
            self.assertEqual(Path(selected), command.resolve())
            self.assertEqual(source, "bundled_private_runtime")

    def test_tieba_aiotieba_schema_is_bounded(self):
        valid = {
            "capability": "web",
            "kind": "tieba_aiotieba",
            "community_platforms": ["tieba"],
            "payload": {
                "action": "search",
                "input": "public fixture",
                "output_dir": "task/tieba-01",
                "page": 1,
                "limit": 10,
                "comment_limit": 4,
            },
        }
        self.assertTrue(community.valid_tieba_aiotieba(valid))
        invalid = {
            **valid,
            "payload": {**valid["payload"], "limit": 51},
        }
        self.assertFalse(community.valid_tieba_aiotieba(invalid))

    def test_runtime_enqueue_requires_matching_platform_schema(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime_db = runtime.Runtime(root / "runtime.sqlite")
            runtime_db.init(
                "Agent Reach runtime fixture",
                capabilities=["web"],
                roots=[root],
            )
            runtime_db.gap("Q1", "A selected social platform")
            status = runtime_db.community_status()
            runtime_db.community_answer(
                status["run_id"],
                status["question_sha256"],
                status["prompt_id"],
                "accepted",
                platforms=["reddit"],
                answer_source="host_prompt",
            )
            runtime_db.enqueue({
                "id": "A1",
                "gap": "Q1",
                "kind": "agent_reach",
                "capability": "web",
                "strategy": "public search",
                "target": "public fixture",
                "community_platforms": ["reddit"],
                "payload": {
                    "platform": "reddit",
                    "action": "search",
                    "input": "fixture",
                    "output_dir": "task/reddit",
                    "backend": "public-web",
                    "limit": 5,
                    "timeout": 90,
                },
            })
            with self.assertRaises(ValueError):
                runtime_db.enqueue({
                    "id": "A2",
                    "gap": "Q1",
                    "kind": "agent_reach",
                    "capability": "web",
                    "strategy": "wrong platform",
                    "target": "unselected platform",
                    "community_platforms": ["reddit"],
                    "payload": {
                        "platform": "facebook",
                        "action": "search",
                        "input": "fixture",
                        "output_dir": "task/facebook",
                        "backend": "public-web",
                        "limit": 5,
                        "timeout": 90,
                    },
                })
            unselected = {
                "id": "A3",
                "gap": "Q1",
                "kind": "agent_reach",
                "capability": "web",
                "strategy": "unselected platform",
                "target": "unselected platform",
                "community_platforms": ["facebook"],
                "payload": {
                    "platform": "facebook",
                    "action": "search",
                    "input": "fixture",
                    "output_dir": "task/facebook",
                    "backend": "public-web",
                    "limit": 5,
                    "timeout": 90,
                },
            }
            decision = community.admission(runtime_db.status(), unselected)
            self.assertFalse(decision["allowed"])
            self.assertEqual(decision["reason"], "community_platform_not_selected")


if __name__ == "__main__":
    unittest.main()
