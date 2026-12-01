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

import research_video_ytdlp as video
import research_community as community


FAKE_YTDLP = r'''
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
log = os.environ.get("FAKE_YTDLP_LOG")
if log:
    Path(log).write_text(json.dumps(args), encoding="utf-8")
if Path(os.environ["FAKE_YTDLP_FAIL"]).exists():
    print("ERROR: Sign in to confirm your age", file=sys.stderr)
    raise SystemExit(1)
if "--flat-playlist" in args:
    selector = next(row for row in reversed(args) if row.startswith(("ytsearch", "bilisearch")))
    platform_prefix = selector.split("search", 1)[1].split(":", 1)[1]
    prefix = "yt" if selector.startswith("ytsearch") else ""
    print(json.dumps({
        "entries": [{
            "id": "fixture-id",
            "title": "Fixture " + platform_prefix,
            "uploader": "Fixture channel",
            "duration": 12,
            "webpage_url": "https://www.youtube.com/watch?v=fixture-id" if prefix else "http://www.bilibili.com/video/BVfixtureid0",
        }]
    }))
    raise SystemExit(0)
paths = args[args.index("--paths") + 1]
out = Path(paths)
out.mkdir(parents=True, exist_ok=True)
if "--write-comments" in args:
    (out / "fixture.info.json").write_text(json.dumps({
        "id": "fixture",
        "title": "Downloaded fixture",
        "webpage_url": "https://www.youtube.com/watch?v=fixture",
        "comment_count": 1,
        "comments": [{
            "id": "comment-1",
            "parent": "root",
            "text": "Fixture comment",
            "author": "@fixture",
            "like_count": 7,
            "timestamp": 0,
        }],
    }), encoding="utf-8")
    print("comments complete")
    raise SystemExit(0)
(out / "fixture.info.json").write_text(json.dumps({
    "id": "fixture",
    "title": "Downloaded fixture",
    "description": "Fixture description",
    "uploader": "Fixture channel",
    "duration": 12,
    "webpage_url": "https://www.youtube.com/watch?v=fixture",
    "url": "https://media.example/video?expire=1&sig=secret",
    "http_headers": {"Cookie": "secret-cookie"},
}), encoding="utf-8")
(out / "fixture.mp4").write_bytes(b"fixture-video")
(out / "fixture.zh.vtt").write_text("WEBVTT\n\n00:00.000 --> 00:01.000\n测试字幕\n", encoding="utf-8")
print("download complete")
'''

FAKE_FFPROBE = r'''
import json
print(json.dumps({
    "streams": [{"index": 0, "codec_type": "video", "codec_name": "h264", "width": 640, "height": 360}],
    "format": {"duration": "12.0", "size": "13", "format_name": "mov,mp4"}
}))
'''


def write_command(path, script):
    body = (
        "@echo off\r\n"
        f"\"{sys.executable}\" \"{script}\" %*\r\n"
    )
    path.write_text(body, encoding="utf-8")
    return path


class VideoFallbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.py_script = self.root / "fake_ytdlp.py"
        self.py_script.write_text(FAKE_YTDLP, encoding="utf-8")
        self.ytdlp = write_command(self.root / "yt-dlp.cmd", self.py_script)
        self.probe_script = self.root / "fake_ffprobe.py"
        self.probe_script.write_text(FAKE_FFPROBE, encoding="utf-8")
        self.ffprobe = write_command(self.root / "ffprobe.cmd", self.probe_script)
        self.fail_marker = self.root / "fail"
        self.log = self.root / "args.json"
        self.env = mock.patch.dict(os.environ, {
            "FAKE_YTDLP_FAIL": str(self.fail_marker),
            "FAKE_YTDLP_LOG": str(self.log),
        })
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def test_url_boundary_and_canonicalization(self):
        self.assertEqual(
            video.canonical_video_url("https://youtu.be/jNQXAC9IVRw?t=2"),
            "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        )
        self.assertEqual(
            video.canonical_video_url("BV1xx411c7mD"),
            "https://www.bilibili.com/video/BV1xx411c7mD",
        )
        with self.assertRaisesRegex(video.VideoFallbackError, "supported_video"):
            video.canonical_video_url("https://example.com/watch?v=abc")
        with self.assertRaisesRegex(video.VideoFallbackError, "credential_free"):
            video.canonical_video_url("https://user:key@youtube.com/watch?v=abc")
        self.assertEqual(
            video.canonical_video_url(
                "https://www.tiktok.com/@fixture/video/7660312287953161502?is_from_webapp=1"
            ),
            "https://www.tiktok.com/@fixture/video/7660312287953161502",
        )
        self.assertEqual(
            video.canonical_video_url(
                "https://www.douyin.com/video/7387714210857372940?previous_page=web_code_link"
            ),
            "https://www.douyin.com/video/7387714210857372940",
        )
        self.assertEqual(
            video.platform_for_video_url(
                "https://www.tiktok.com/@fixture/video/7660312287953161502"
            ),
            "tiktok",
        )
        self.assertEqual(
            video.platform_for_video_url(
                "https://www.douyin.com/video/7387714210857372940"
            ),
            "douyin",
        )
        self.assertEqual(
            video.canonical_proxy_url("http://127.0.0.1:7890/"),
            "http://127.0.0.1:7890",
        )
        self.assertEqual(
            video.canonical_search_candidate_url(
                "http://www.bilibili.com/video/BV1xx411c7mD"
            ),
            "https://www.bilibili.com/video/BV1xx411c7mD",
        )
        self.assertEqual(
            video.canonical_search_candidate_url("https://example.com/result"),
            "https://example.com/result",
        )
        with self.assertRaisesRegex(video.VideoFallbackError, "credential_free"):
            video.canonical_proxy_url("http://user:secret@127.0.0.1:7890")
        with self.assertRaisesRegex(video.VideoFallbackError, "path_query"):
            video.canonical_proxy_url("http://127.0.0.1:7890/proxy")

    def test_runtime_video_action_contract_requires_exactly_one_target_source(self):
        valid = {
            "capability": "web", "kind": "video_download",
            "payload": {
                "url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
                "output_dir": "task/video-01",
            },
        }
        search = {
            "capability": "web", "kind": "video_download",
            "payload": {
                "search_query": "充电宝 飞机", "platform": "bilibili",
                "output_dir": "task/video-search",
            },
        }
        self.assertTrue(community.valid_video_fallback(valid))
        self.assertTrue(community.valid_video_fallback(search))
        comments = {
            "capability": "web", "kind": "video_download",
            "community_platforms": ["youtube"],
            "payload": {
                "url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
                "output_dir": "task/youtube-comments",
                "mode": "comments",
                "comment_limit": 100,
            },
        }
        self.assertTrue(community.valid_video_fallback(comments))
        invalid = json.loads(json.dumps(valid))
        invalid["payload"]["search_query"] = "duplicate source"
        invalid["payload"]["platform"] = "youtube"
        self.assertFalse(community.valid_video_fallback(invalid))

    def test_comments_mode_requests_and_retains_bounded_comments(self):
        output = self.root / "comments"
        result = video.main([
            "--url", "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "--mode", "comments",
            "--comment-limit", "25",
            "--output-dir", str(output),
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 0)
        report = json.loads((output / "ytdlp-result.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "comments")
        self.assertEqual(report["info"][0]["summary"]["comments"][0]["text"],
                         "Fixture comment")
        args = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertIn("--write-comments", args)
        self.assertIn(
            "youtube:comment_sort=top;max_comments=25",
            args,
        )

    def test_comment_reply_limits_build_ytdlp_tuple_and_depth(self):
        output = self.root / "comments-replies"
        result = video.main([
            "--url", "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "--mode", "comments",
            "--comment-limit", "30",
            "--comment-parent-limit", "5",
            "--comment-reply-limit", "10",
            "--comment-replies-per-thread", "3",
            "--comment-reply-depth", "2",
            "--output-dir", str(output),
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 0)
        report = json.loads((output / "ytdlp-result.json").read_text(encoding="utf-8"))
        self.assertTrue(report["comment_plan"]["bounded_tree"])
        self.assertEqual(report["comment_plan"]["replies_per_thread"], 3)
        args = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertIn(
            "youtube:comment_sort=top;max_comments=30,5,10,3;max_comment_depth=2",
            args,
        )

    def test_search_uses_platform_selector_without_disabling_results(self):
        output = self.root / "search"
        result = video.main([
            "--search-query", "充电宝 飞机",
            "--platform", "bilibili",
            "--limit", "3",
            "--output-dir", str(output),
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 0)
        report = json.loads((output / "ytdlp-result.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "searched")
        self.assertEqual(report["candidates"][0]["title"], "Fixture 充电宝 飞机")
        args = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertIn("bilisearch3:充电宝 飞机", args)
        self.assertNotIn("--no-playlist", args)

    def test_download_preserves_media_metadata_subtitles_and_hashes(self):
        output = self.root / "download"
        result = video.main([
            "--url", "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "--output-dir", str(output),
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 0)
        report = json.loads((output / "ytdlp-result.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "downloaded")
        self.assertEqual(report["info"][0]["summary"]["title"], "Downloaded fixture")
        kinds = {row["relative_path"]: row["kind"] for row in report["files"]}
        self.assertEqual(kinds["fixture.mp4"], "media")
        self.assertEqual(kinds["fixture.zh.vtt"], "subtitle")
        self.assertRegex(next(row["sha256"] for row in report["files"]
                              if row["relative_path"] == "fixture.mp4"), r"^[0-9a-f]{64}$")
        self.assertTrue(report["media_probes"]["fixture.mp4"]["available"])
        self.assertTrue(report["info_json_sanitized"])
        info_text = (output / "fixture.info.json").read_text(encoding="utf-8")
        self.assertNotIn("secret", info_text)
        self.assertIn("[redacted]", info_text)
        self.assertNotIn("sig=secret", json.dumps(report, ensure_ascii=False))
        args = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertIn("--write-info-json", args)
        self.assertIn("--write-auto-subs", args)
        self.assertIn("--no-playlist", args)
        self.assertNotIn("--cookies-from-browser", args)

    def test_explicit_proxy_is_forwarded_and_recorded(self):
        output = self.root / "proxy"
        result = video.main([
            "--url", "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "--output-dir", str(output),
            "--proxy", "http://127.0.0.1:7890",
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 0)
        args = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertEqual(args[args.index("--proxy") + 1], "http://127.0.0.1:7890")
        report = json.loads((output / "ytdlp-result.json").read_text(encoding="utf-8"))
        self.assertEqual(report["proxy"], "http://127.0.0.1:7890")

    def test_metadata_mode_does_not_block_on_subtitle_requests(self):
        output = self.root / "metadata"
        result = video.main([
            "--url", "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "--output-dir", str(output),
            "--mode", "metadata",
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 0)
        args = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertIn("--skip-download", args)
        self.assertIn("--ignore-errors", args)
        self.assertNotIn("--write-subs", args)
        self.assertNotIn("--write-auto-subs", args)

    def test_quality_selector_supports_portrait_video_and_merge_fallback(self):
        selector = video.video_format_selector("360", has_ffmpeg=True)
        self.assertIn("bv*[width<=360]+ba", selector)
        self.assertIn("b[height<=360][width<=360]", selector)
        self.assertEqual(video.video_format_selector("best", True), "bv*+ba/b")
        self.assertEqual(video.video_format_selector("360", False),
                         "b[height<=360][width<=360]/b[width<=360]/b[height<=360]/b")

    def test_network_timeout_is_not_reported_as_generic_ytdlp_failure(self):
        category = video.failure_category({
            "returncode": 1,
            "stdout": "",
            "stderr": "ERROR: Connection to www.youtube.com timed out",
        })
        self.assertEqual(category, "network_unreachable_or_timeout")
        self.assertEqual(video.failure_category({
            "returncode": 1,
            "stdout": "",
            "stderr": "ERROR: HTTP Error 429: Too Many Requests",
        }), "rate_limited")
        self.assertEqual(video.failure_category({
            "returncode": 1,
            "stdout": "",
            "stderr": "ERROR: HTTP Error 412: Precondition Failed",
        }), "access_challenge_or_anti_bot")
        self.assertEqual(video.failure_category({
            "returncode": 1,
            "stdout": "",
            "stderr": "ERROR: Fresh cookies (not necessarily logged in) are needed",
        }), "login_or_access_required")
        self.assertEqual(video.failure_category({
            "returncode": 1,
            "stdout": "",
            "stderr": "ERROR: Unexpected response from webpage request",
        }), "access_challenge_or_anti_bot")
        self.assertEqual(
            video.sanitize_url_text(
                "fetch https://media.example/video?expire=1&sig=secret&token=abc."
            ),
            "fetch https://media.example/video?[redacted].",
        )
        self.assertEqual(
            video.sanitize_url_text(
                "https://www.youtube.com/watch?v=jNQXAC9IVRw&t=2"
            ),
            "https://www.youtube.com/watch?v=jNQXAC9IVRw&t=2",
        )

    def test_explicit_login_failure_is_classified_without_retry(self):
        self.fail_marker.write_text("1", encoding="utf-8")
        output = self.root / "blocked"
        result = video.main([
            "--url", "https://www.bilibili.com/video/BV1xx411c7mD",
            "--output-dir", str(output),
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 2)
        report = json.loads((output / "ytdlp-result.json").read_text(encoding="utf-8"))
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["failure_category"], "login_or_access_required")
        self.assertEqual(len(report["commands"]), 2)

    def test_consumed_output_requires_explicit_reuse(self):
        output = self.root / "consumed"
        output.mkdir()
        (output / "ytdlp-result.json").write_text("{}", encoding="utf-8")
        result = video.main([
            "--url", "https://youtu.be/jNQXAC9IVRw",
            "--output-dir", str(output),
            "--yt-dlp", str(self.py_script),
            "--ffprobe", str(self.probe_script),
        ])
        self.assertEqual(result, 2)


if __name__ == "__main__":
    unittest.main()
