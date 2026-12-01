from pathlib import Path
import hashlib,json
B=Path(__file__).resolve().parents[1]/'assets'/'live-receipts-1.6.262'
def sha(raw): return hashlib.sha256(raw).hexdigest()
def test_js_audit():
 raw=(B/'wechat-js-audit-1661'/'js-audit-result.json').read_bytes()
 assert sha(raw)=='ca090b3ba55916435cf10cf425d1f58138a060e6ca76a6b550e2085e0c3ad1e6'
 d=json.loads(raw)
 assert d['assets_discovered']==137 and d['assets_fetched']==137
 assert d['assets_with_comment_or_token_markers']==25
 assert d['cookies_read'] is False and d['complete'] is False
def test_getcommentreply_boundary():
 raw=(B/'getcommentreply-1661'/'getcommentreply-result.json').read_bytes()
 assert sha(raw)=='653b50a85377864eeaf4487a03aae713e8b3fef0cb677dd54b43973b5d5fbdc8'
 d=json.loads(raw)
 assert d['json_variant_no_session'] is True and d['verification_variant_seen'] is True
 assert d['token_read'] is False and d['paid_calls']==0 and d['complete'] is False
def test_getappmsgext_boundary():
 raw=(B/'getappmsgext-1661'/'getappmsgext-result.json').read_bytes()
 assert sha(raw)=='614519adb56ee6f5eeffbe5444b8ca868719737c6970a8a20cb3a314c4cf50d9'
 d=json.loads(raw)
 assert d['base_resp_ret']==0 and d['base_resp_has_appmsg_token'] is False
 assert d['response_has_comments'] is False and d['set_cookie_present'] is False
def test_preload_comment_boundary():
 raw=(B/'preload-comment-1661'/'preload-comment-result.json').read_bytes()
 assert sha(raw)=='f7199e312928c99acc94ab19241fde53e1327facdebb44248bd9f9b0d58fd8dd'
 d=json.loads(raw)
 assert d['real_articles']==9 and d['preload_nonempty']==0 and d['captcha_shells']==1
 assert d['captcha_solved'] is False and d['complete'] is False
