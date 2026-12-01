import argparse
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import research_apify_actor as m

ASSET = (Path(__file__).resolve().parent.parent / "assets"
         / "apify-amap-contract-1.6.123" / "contract.json")


def test_contract_is_verified_and_bounded():
    c = json.loads(ASSET.read_text(encoding="utf-8"))
    assert c["actor"] == "zen-studio/amap-places-scraper"
    assert c["actor_id"] == "3rGXyh4kWAdtrE9vG"
    assert {"query", "city", "coordinates", "placeUrls", "maxResults"} <= set(c["input_keys"])
    assert c["pricing_model"] == "PAY_PER_EVENT"
    assert any(row["name"] == "place-scraped" and row["price_usd"] for row in c["pricing_events"])
    assert c["anonymous_route_available"] is False
    assert c["full_review_tree"] is False
    assert c["complete"] is False and c["automatic_retries"] == 0
    assert c["cookies_read"] is False


def test_official_input_schema_matches_contract():
    c = json.loads(ASSET.read_text(encoding="utf-8"))
    schema_path = ASSET.parent / "input-schema.json"
    raw = schema_path.read_bytes()
    assert len(raw) > 7000
    assert hashlib.sha256(raw).hexdigest() == c["input_schema_sha256"]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert sorted(schema["properties"].keys()) == c["input_keys"]


def test_planner_uses_actor_without_network_or_token(monkeypatch, tmp_path, capsys):
    c = json.loads(ASSET.read_text(encoding="utf-8"))
    def forbidden(*args, **kwargs):
        raise AssertionError("planning must not call the network")
    monkeypatch.setattr(m, "post", forbidden)
    monkeypatch.delenv("APIFY_TOKEN", raising=False)
    args = argparse.Namespace(actor=c["actor"],
                              payload_json=json.dumps(c["example_payload"], ensure_ascii=False),
                              output_dir=str(tmp_path), token_env="APIFY_TOKEN",
                              send=False, timeout=300)
    assert m.run(args) == 0
    result = json.loads((tmp_path / "apify-actor-result.json").read_text(encoding="utf-8"))
    assert result["status"] == "planned" and result["mode"] == "plan"
    assert result["actor"] == c["actor"] and result["token_present"] is False
    assert result["response"] is None and result["automatic_retries"] == 0
