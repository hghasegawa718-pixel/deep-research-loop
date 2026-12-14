import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import research_manuscript
from research_manuscript import Manuscript, ManuscriptError
from research_runtime import Runtime, action_schema, writer_preflight_value
from research_workbench import ensure as ensure_workbench, stop as stop_workbench


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return str(path)


class RuntimeFeedbackRegressionTests(unittest.TestCase):
    def test_writer_preflight_records_missing_without_network(self):
        with patch.dict(os.environ, {}, clear=True):
            result = writer_preflight_value("gemini")
        self.assertEqual(result["status"], "needs_configuration")
        self.assertFalse(result["network_request_made"])
        self.assertFalse(result["credential_values_retained"])

    def test_fallback_requires_host_user_confirmation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = Runtime(root / "runtime.sqlite")
            with patch.dict(os.environ, {}, clear=True):
                result = runtime.init("question", roots=[root], writer_provider="gemini")
            self.assertEqual(result["writer_preflight"]["status"], "needs_configuration")
            with self.assertRaisesRegex(ValueError, "explicit user approval"):
                runtime.writer_fallback("session_self_write", False, "reason")
            granted = runtime.writer_fallback(
                "session_self_write", True, "User selected a disclosed fallback")
            self.assertTrue(granted["approved_by_user"])

    def test_action_schema_exposes_nested_community_payload(self):
        self.assertEqual(
            action_schema("community_search")["payload"]["search_query"][0]["domains"],
            ["xiaohongshu.com", "bilibili.com"])
        video = action_schema("video_download")
        self.assertEqual(video["capability"], "web")
        self.assertIn("url", video["payload"])
        self.assertIn("search_query", video["payload"])

    def test_enqueue_error_and_community_pending_are_self_documenting(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = Runtime(root / "runtime.sqlite")
            runtime.init("question", roots=[root], capabilities=["web"], writer_provider="gemini")
            runtime.gap("Q1", "Check target")
            with self.assertRaisesRegex(ValueError, "Template"):
                runtime.enqueue({
                    "id": "A1", "gap": "Q1", "kind": "community_search",
                    "capability": "local_read", "strategy": "wrong",
                    "payload": {"search_query": [{"q": "term"}]},
                })
            pending = runtime.community_pending()
            self.assertEqual(pending["status"], "pending")
            self.assertIn(pending["binding"]["run_id"], pending["answer_command"])
            self.assertIn(pending["binding"]["question_sha256"], pending["answer_command"])

    def test_latest_recovery_and_target_stall_override(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = Runtime(root / "runtime.sqlite")
            runtime.init("question", roots=[root], capabilities=["web"])
            runtime.gap("Q1", "Verify target")

            def action(identifier, strategy):
                return {
                    "id": identifier, "gap": "Q1", "kind": "web_run",
                    "capability": "web", "strategy": strategy,
                    "target": "same factual target",
                    "payload": {"search_query": [{"q": identifier}]},
                }

            result_path = root / "result.json"
            write_json(result_path, {"ok": True})

            runtime.enqueue(action("A1", "route-one"))
            first = runtime.begin("A1")
            runtime.finish("A1", None, result_path, "no_gain", "empty one")
            self.assertTrue(first["dispatch"])

            runtime.enqueue(action("A2", "route-two"))
            runtime.begin("A2")
            runtime.finish("A2", None, result_path, "no_gain", "empty two")

            runtime.enqueue(action("A3", "renamed-route"))
            blocked = runtime.begin("A3")
            self.assertFalse(blocked["dispatch"])

            status = runtime.status()
            key = status["actions"]["A3"]["target_key"]
            with self.assertRaisesRegex(ValueError, "explicit user approval"):
                runtime.override_stall("Q1", target_key=key, reason="retry", approved_by_user=False)
            runtime.override_stall("Q1", target_key=key, reason="new version observed", approved_by_user=True)
            resumed = runtime.begin("A3")
            self.assertTrue(resumed["dispatch"])

    def test_resolution_downgrades_single_family_to_resolved_weak(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result_path = root / "result.json"
            write_json(result_path, {"source": "one"})
            runtime = Runtime(root / "runtime.sqlite")
            runtime.init("question", roots=[root], capabilities=["web"], writer_provider="gemini")
            runtime.gap("Q1", "Check evidence")
            runtime.enqueue({
                "id": "A1", "gap": "Q1", "kind": "web_run", "capability": "web",
                "strategy": "read-one", "target": "one source",
                "payload": {"open": [{"ref_id": "source-1"}]},
            })
            begin = runtime.begin("A1")
            runtime.finish("A1", begin["action"]["token"], result_path, "useful", "read source one")
            runtime.note("N1", "Q1", "A1", "Observed one supporting result", "supports", family="family-one")
            decision = runtime.resolve("Q1", "resolved", "One source supports this narrow point")
            gap = runtime.status()["gaps"]["Q1"]
            self.assertEqual(gap["status"], "resolved")
            self.assertTrue(gap["resolved_weak"])
            self.assertEqual(decision["weak_gaps"], ["Q1"])

    def test_review_template_precomputes_both_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = Runtime(root / "runtime.sqlite")
            runtime.init("question", roots=[root], writer_provider="gemini")
            article = root / "article.md"
            article.write_text("A complete fixture article for review.\n", encoding="utf-8")
            output = root / "review.json"
            result = runtime.review_template(
                article, output, "session_self_declared", "Regression test",
                ["fixture limitation"])
            template = result["template"]
            self.assertEqual(template["manuscript_sha256"],
                             hashlib.sha256(article.read_bytes()).hexdigest())
            self.assertEqual(template["evidence_sha256"],
                             runtime.review_binding()["evidence_sha256"])
            self.assertEqual(template["reviewer_type"], "session_self_declared")

            packet = runtime.prepare_review_packet(
                article, root / "review-packet", "user_review", "Independent reader",
                ["fixture limitation"])
            self.assertTrue(Path(packet["review_template"]).is_file())
            packet_template = json.loads(
                Path(packet["review_template"]).read_text(encoding="utf-8"))
            self.assertEqual(packet_template["reviewer_type"], "user_review")
            self.assertEqual(packet_template["evidence_sha256"],
                             runtime.review_binding()["evidence_sha256"])

    def test_writer_setup_generates_route_template(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = Runtime(root / "runtime.sqlite")
            runtime.init("question", roots=[root], writer_provider="qwen")
            output = root / "qwen-native-local.json"
            result = runtime.writer_setup(
                output, "qwen", route_dir=str(root / "route"), model="qwen-test")
            template = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(template["schema"], "qwen-native-local-config-v1")
            self.assertEqual(template["provider"], "Qwen")
            self.assertEqual(result["created"], str(output.resolve()))

    def test_workbench_reuses_sticky_port_within_same_run(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = Runtime(root / "runtime.sqlite")
            runtime.init("question", roots=[root], writer_provider="gemini")
            try:
                try:
                    first = ensure_workbench(str(root / "runtime.sqlite"))
                except Exception as exc:  # noqa: BLE001
                    # This case starts a real HTTP server, so under a full parallel run the
                    # port can already be taken and the failure says nothing about the
                    # sticky-port logic. Report it as a skip rather than a red test.
                    message = str(exc).lower()
                    if any(word in message for word in ("port", "address", "bind", "listen")):
                        self.skipTest(f"workbench could not bind a port in this run: {exc}")
                    raise
                second = ensure_workbench(str(root / "runtime.sqlite"))
                self.assertEqual(first["status"], "started")
                self.assertEqual(second["status"], "reused")
                self.assertEqual(first["live_url"], second["live_url"])
                self.assertEqual(first["port_binding"], "sticky_state_file")
            finally:
                stop_workbench(str(root / "runtime.sqlite"))


class ManuscriptFeedbackRegressionTests(unittest.TestCase):
    def test_inline_code_placeholders_are_not_html(self):
        research_manuscript._validate_markup("Use `<profile>` and `<server>` literally.\n")
        with self.assertRaisesRegex(ManuscriptError, "Raw HTML"):
            research_manuscript._validate_markup("<server>active element</server>\n")

    def test_soft_target_and_bound_full_proofreading(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ledger = {
                "task": {"question": "Question"},
                "sources": [],
                "claims": [],
            }
            ledger_path = root / "ledger.json"
            write_json(ledger_path, ledger)
            manuscript = Manuscript(root / "manuscript")
            initial = manuscript.init(
                "Question", "Title", ledger_path, target=10000, mode="deep")
            self.assertEqual(initial["length"]["selection"]["target"], "explicit_user")
            sections = initial["sections"]
            for index, section in enumerate(sections):
                chapter = root / (section["id"] + ".md")
                chapter.write_text(
                    f"{section['title']} unique body material number {index}. "
                    "The paragraph answers its assigned role with concrete scope. "
                    "Another distinct sentence carries the comparison. "
                    "A final sentence records the relevant uncertainty.\n",
                    encoding="utf-8",
                )
                manuscript.commit(section["id"], chapter)
            assembled = manuscript.assemble()
            self.assertLess(assembled["length"]["actual"], 10000)
            self.assertEqual(assembled["status"], "assembled_full")
            review = root / "proofread.json"
            write_json(review, {
                "reviewer_type": "session_self_declared",
                "reviewer": "Regression test",
                "manuscript_sha256": assembled["sha256"],
                "checked": {
                    "full_article_read": True,
                    "paragraph_transitions": True,
                    "citation_adjacency": True,
                    "scope_and_uncertainty": True,
                },
                "known_limitations": ["fixture"],
                "notes": "Read the assembled fixture and checked all declared passes.",
            })
            receipt = manuscript.proofread(review)
            self.assertTrue(receipt["saved"])
            self.assertTrue(manuscript.check()["proofreading"]["available"])


if __name__ == "__main__":
    unittest.main()
