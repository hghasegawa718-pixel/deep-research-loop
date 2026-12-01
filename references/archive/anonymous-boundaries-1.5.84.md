# 1.5.84 B站 voucher 边界与公开端点复核

1.5.83 的 WBI 搜索在线上先读到 426/427 条唯一视频，随后继续请求时站点返回 HTTP 200、`code=0`，但 `data` 只有 `v_voucher`，没有结果。旧适配器把它当成“0 条结果”，这是错误分类。

本版修正：`research_bilibili_wbi_search.py` 检测 `data.v_voucher`，在每页回执写 `anti_bot_challenge=true`、`challenge_type=site_voucher`，整体 `stop_reason=anti_bot_voucher`，并把该次运行标为 `failed`。不绕验证码、不换身份、不自动重试；需要间隔后由调用者决定是否重新发起。

同日另外三条负面复核：

- Reddit 官方 `www/api/old/oauth` 的 `.json` 与 comments 端点：直连 ConnectTimeout，代理 403 网络安全页，没有匿名可用入口。
- Tumblr 裸 `/post/<id>`：HTTP、HTTPS、去 www、`t.umblr.com`、`oembed`、根域 `api/read/json` 六种变体全部 404；现有 `research_tumblr_resolve.py` 通过公开索引补 blog 段仍是正确路线。
- 小红书 `search_result` 与 `explore` 页面 SSR `window.__INITIAL_STATE__` 不含搜索结果或推荐笔记（`feeds:[]`）；未签名 `edith` 搜索接口 404，匿名原生会话仍需页面签名与验证。

证据目录：`bili-wbi-search-installed-1626`、`bili-wbi-search-recheck-1626`、`reddit-json-survey-1621`、`tumblr-bare-survey-1622`、`xhs-search-survey-1623`。