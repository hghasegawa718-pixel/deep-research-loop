from pathlib import Path
import hashlib, json

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "assets" / "live-receipts-1.6.261"

def sha(raw): return hashlib.sha256(raw).hexdigest()

def test_wechat_index_body_1661_receipt():
    raw = (B / "wechat-index-body-1661" / "wechat-index-body-result.json").read_bytes()
    assert sha(raw) == "21205a55f347bdca4b864ba4b8a232874726ab2524887bd6babd60b240a9ce5f"
    d = json.loads(raw)
    assert d["status"] == "ok" and d["sogou_results"] == 10
    assert d["resolved_articles"] == 10 and d["articles_with_body"] == 8
    assert d["complete"] is False and d["cookies_read"] is False
    assert d["captcha_solved"] is False and d["paid_calls"] == 0
    assert any(p["blocked"] for p in d["baidu_pages"]) is False

def test_wechat_sogou_link_kh_1661_receipt():
    raw = (B / "wechat-sogou-link-kh-1661" / "sogou-link-kh-result.json").read_bytes()
    assert sha(raw) == "b6a55e0c300d91ab86f98783729fe139440ec5a6428482170bd7264779068a38"
    d = json.loads(raw)
    assert d["revealed_mp_weixin"] is True
    assert d["article_final_captcha"] is True and d["article_body_chars"] == 0
    assert d["token_values_persisted"] is False and d["complete"] is False
    html = (B / "wechat-sogou-link-kh-1661" / "interstitial-redacted.html").read_text(encoding="utf-8")
    assert "<redacted>" in html and "signature=" not in html

def test_wechat_comment_boundary_1661_receipt():
    raw = (B / "wechat-comment-boundary-1661" / "comment-variants-result.json").read_bytes()
    assert sha(raw) == "7a14a9929e921a36db48d2183bb0667999661d1cd4327c483448507587711995"
    d = json.loads(raw)
    assert d["all_no_session"] is True and d["all_same_digest"] is True
    assert d["authentication"] == "none" and d["cookies_read"] is False
    assert d["browser_profile_read"] is False and d["captcha_solved"] is False
    assert d["paid_calls"] == 0 and d["complete"] is False
    body = (B / "wechat-comment-boundary-1661" / "no-session.json").read_bytes()
    assert sha(body) == "fd43e8b35d199bc7a4435a9a05fdbde0e399fcafbe89405c3fc09952973158f3"

def test_wechat_comment_jina_1661_receipt():
    raw = (B / "wechat-comment-jina-1661" / "wechat-comment-jina-result.json").read_bytes()
    assert sha(raw) == "04565c7e8672cab229c6b5a0bf6fe4c3bb7abd52937a56ccbfd1482c528d5df9"
    d = json.loads(raw)
    assert d["parsed"]["status"] == "unparseable" and d["complete"] is False
    assert d["authentication"] == "none" and d["cookies_read"] is False
