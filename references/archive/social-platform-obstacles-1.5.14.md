# 1.5.14 平台缺口复核与计数更正

本轮继续按用户 12 平台表格逐行搜索和实测。匿名只读约束不变：不读用户 Cookie、登录态、令牌或浏览器 profile，不绕验证码，不轮换身份。

## 本轮实测结果

1. **抖音“5/6 条评论”是计数口径问题，已用回执更正**：匿名页面捕获到的 `comment/list` 响应中，`total=6`、`has_more=0`，返回 5 个根评论，其中一根的 `reply_comment_total=1` 且内嵌 `reply_comment` 一条，正文为“谢谢。我全部用的环保材质…”。因此测试视频的 6 条公开项目是 5 根评论 + 1 内嵌回复，并非漏读第 6 条。`research_douyin_comments.py` 新增 `comment_accounting()`，回执给出 `returned_items`、`embedded_replies_returned`、`embedded_replies_expected`、`total_hint_accounted`；实测 `total_hint_accounted=true`，同时保持 `complete=false`，不把独立回复树说成完整。证据：`retries/douyin-page-capture/raw.json`、`retries/douyin-accounting-live/douyin-comments-result.json`。三条新离线测试通过。
2. **小红书两家出口都被风险拦截**：用包内 pw.mjs 临时浏览器分别以代理 `127.0.0.1:7890` 和直连打开带 `xsec_token` 的公开笔记，两者都跳到 `website-login/error?error_code=300012`（当前网络存在风险），没有触发评论接口，也没有可读展开按钮。证据：`retries/xhs-subcomment-browser/raw.json` 与 `raw-direct.json`。不绕验、不复用用户会话。
3. **Instagram 匿名评论端点复核**：对已知 media id 请求 `/api/v1/media/<id>/comments/`、`/info/` 得到站点 HTML 而非 JSON；`?__a=1&__d=dis` 为 404；三个公共镜像站返回 Cloudflare 挑战。证据：`retries/instagram-anon-probes/probe.json`。仅公开 embed 元数据仍可用。
4. **Reddit 直接 `.json` 的失败原因再确认**：包内 curl_cffi Chrome 模拟直连超时，代理出口返回 403 页面；统一读取链继续以 Arctic Shift 匿名归档树和公开网页正文为回退。证据：`retries/reddit-curl-cffi/probe.json`。
5. **X 中文搜索的公开索引探测未获得可用推文 ID**：DuckDuckGo HTML 返回 202 挑战，Bing/Google 页面没有可解析的 `x.com/.../status/<id>`；现有 FxTwitter 中文搜索 20 条实测仍是主要可用路线。证据：`retries/x-ddg-hybrid/search.json`、`search2.json`。

## 逐行状态

| 平台 | 状态 | 说明 |
| --- | --- | --- |
| 抖音 | 可用、公开项目计数已核清 | 5 根 + 1 内嵌回复 = 提示总数 6；独立回复树仍不声称完整 |
| 小红书 | 部分可用 | 公开页 10 主评；直连与代理出口均 300012 |
| 贴吧 | 部分可用 | 公开主题与有界楼中楼；独立浏览器可能验证码 |
| B站 | 可用、有界 | WBI 178 根评论，`is_end=true`，提示 374；完整树不声称 |
| 微博 | 部分可用 | 677 根、79 回复；更深层 NEED_LOGIN |
| X | 部分可用 | FxTwitter 搜索/时间线/conversation 可用；公开索引备选本轮无新结果 |
| YouTube | 可用、有界 | 扩展预算下测试视频 27/27 |
| TikTok | 部分可用 | Tikwm 59 主评、10 回复，回复可 cursor 分页 |
| Tumblr | 部分可用 | SSR 正文可读；public replies 端点 elements 为空 |
| Instagram | 部分可用 | 匿名评论端点复核失败；embed 元数据可读 |
| Facebook | 部分可用 | tier 0 正文、反应和首屏评论；cursor 续页需 session，不使用 |
| Reddit | 部分可用 | 直接 JSON 超时/403；归档树与网页回退可用 |

## 测试

`Ran 161 tests ... OK`（158 项原测试 + 3 项抖音计数测试）。
