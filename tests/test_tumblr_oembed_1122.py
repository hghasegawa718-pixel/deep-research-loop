import argparse
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_tumblr_oembed as m

FIXTURE = (Path(__file__).resolve().parent.parent / "assets"
           / "tumblr-oembed-1.6.122" / "oembed.json")


def test_classify_blog_host_and_bare_link():
    kind, canonical = m.classify_url("https://nostalgebraist.tumblr.com/post/682571098666205184")
    assert kind == "canonical"
    assert canonical == "https://www.tumblr.com/nostalgebraist/682571098666205184"
    kind, canonical = m.classify_url("https://www.tumblr.com/post/832577330595643392")
    assert kind == "bare"
    assert canonical == "https://www.tumblr.com/post/832577330595643392"
    with pytest.raises(ValueError):
        m.classify_url("http://nostalgebraist.tumblr.com/post/682571098666205184")


def test_parse_real_oembed_payload():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    item = m.parse_oembed(payload, "https://www.tumblr.com/nostalgebraist/682571098666205184")
    assert item["resolved_url"].endswith("/682571098666205184/dalle2-comments")
    assert item["author_name"] == "trees are harlequins, words are harlequins"
    assert item["embed_href"].startswith("https://embed.tumblr.com/embed/post/")
    assert len(item["embed_did"]) == 40


class FakeResponse:
    status = 200

    def __init__(self, raw):
        self._raw = raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, limit):
        return self._raw[:limit]

    def geturl(self):
        return "https://www.tumblr.com/oembed/1.0?url=fixture"


def test_run_parses_live_receipt_without_network(monkeypatch, tmp_path):
    raw = FIXTURE.read_bytes()
    monkeypatch.setattr(m, "build_opener", lambda *a, **k: type("Opener", (), {"open": lambda self, req, timeout: FakeResponse(raw)})())
    args = argparse.Namespace(url="https://nostalgebraist.tumblr.com/post/682571098666205184",
                              output_dir=str(tmp_path), proxy=None, timeout=30)
    assert m.run(args) == 0
    result = json.loads((tmp_path / "tumblr-oembed-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "ok" and result["complete"] is False
    assert result["response"]["raw_sha256"] == m.sha256(raw)
    assert result["cookies_read"] is False and result["credentials_used"] is False
    assert (tmp_path / "oembed-response.raw").read_bytes() == raw


def test_output_directory_consumed(tmp_path):
    (tmp_path / "tumblr-oembed-result.json").write_text("{}", encoding="utf-8")
    args = argparse.Namespace(url="https://nostalgebraist.tumblr.com/post/682571098666205184",
                              output_dir=str(tmp_path), proxy=None, timeout=30)
    assert m.run(args) == 2
