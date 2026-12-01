# 1.4.8 平台障碍复核与新增公开路线

本页记录 2026-11-17 对“X 原生时间线、小红书/Instagram 原生会话、微博评论验证、Tumblr HTML 验证、各平台完整回复树是否真的无解”的复核。结论分三类：已实测突破、有明确工具路线但需要用户授权或配置、当前公开匿名路线不可得。所有适配器只用匿名公开接口；不读取用户 Cookie、登录态、令牌或浏览器 profile，不绕过验证码。

## 已实测突破

### X：syndication 单帖后备

`scripts/research_x_public.py --mode syndication --post-id <id> --proxy http://127.0.0.1:7890 --output-dir <dir>` 从 `cdn.syndication.twimg.com/tweet-result` 读取单帖正文、作者、日期、赞数、会话数与展开链接。东京代理出口下实测 NASA 帖 `favorite_count=1311`、`conversation_count=139`。`api.fxtwitter.com` 的 `/2/search`、`/2/profile/<user>/statuses`、`/2/thread`、`/2/conversation` 继续可读公开搜索、主页时间线、单帖与有界回复树（证据 `ev_53ee1dc21008f603ddbca9df34022f3a502a1abcc5606f1a9b18444e981fbcf8`）。

真实边界：X 的“关注流/首页时间线”与受保护内容需要登录。公开 Nitter 实例本轮复核为 `xcancel.com` 451 服务暂停，`nitter.tiekoetter.com`、`nuku.trabun.org` 为 bot 检查，`nitter.privacyredirect.com` 为 Gandalf 门，`nitter.catsarch.com` 429/403；它们不是可用的匿名后备。

### Tumblr：SSR 正文

`/post/<id>` 可能触发真人验证，但 `/<blog>/<post_id>` 可读 SSR 页面。`scripts/research_tumblr_post.py --url https://www.tumblr.com/staff/832577330595643392 --output-dir <dir>` 解析 `___INITIAL_STATE___` 中 `PeeprRoute.initialTimeline.objects[0]`，取得正文、标题、`noteCount`、`likeCount`、`reblogCount`、`replyCount`、`content`、`trail` 与转发来源。实测 `AO3 is down: a few safety tips`，notes 24681。REA 证据 `ev_9721b0659ff230a03d64a1352b827cb11cfce0a48568ac181167dbe33ba87b31`，DOM SHA-256 `17db7c5e5b695bb6e86f7c7781a8ad59664d6210817aba9ac3eccc10a8f8724e`。页面仍加载广告/recaptcha 资源，但正文来自 SSR JSON，挑战页不会被当作正文。

### 微博：旧版评论分页补量

`scripts/research_weibo_comments.py --pid <id> --legacy-pages 2` 在 hotflow 根评论 20 条之外，再读 `https://m.weibo.cn/api/comments/show?id=<pid>&mid=<pid>&page=n` 的公开旧版分页，按评论 ID 去重。PID `5352434046339577` 实测从 20 增至 35 条真实评论；`hotFlowChild` 继续有界补取子回复。hotflow 下一页与旧版第 3 页返回 `ok=-100 NEED_LOGIN`，因此“完整评论树”仍是登录边界。

### TikTok：非受限出口 + 匿名评论 API

印度出口的视频页跳 `/in/about` 封禁公告；东京出口下 yt-dlp 能读标题、作者、时长与播放/赞/评数。新增 `scripts/research_tiktok_comments.py --url <tiktok-video> --proxy http://127.0.0.1:7890 --output-dir <dir> [--include-replies]` 读取匿名公开 JSON：

- `https://www.tiktok.com/api/comment/list/?aid=1988&aweme_id=<id>&cursor=0&count=20`
- `https://www.tiktok.com/api/comment/list/reply/?aid=1988&item_id=<id>&comment_id=<cid>&cursor=0&count=20`

实测示例 `status_code=0`、`total=1`、真实评论可读。回执记录 `proxy_used`、`authentication=none`、分页游标和原始响应哈希。回复受 `max_reply_roots`/`reply_count` 限制，结果明确标 `complete=false`。

## 本轮继续搜索后仍然成立的边界

### 小红书原生会话与完整评论树

匿名 `a1`/`webId` + 站点 `login/activate` 可以取得详情，但评论与子评论在东京出口报 `NeedVerifyError`（461/471），直连同一脚本也报同一错误；旧 `fe_api/burdock/v2/comments` 返回 406，`www.../api/sns/web/v2/comment/page` 无签名返回 500。公开 HTML 在部分入口跳登录，但带有效 `xsec_token` 的浏览器路径仍能读正文与可见评论样本。mitmproxy HAR（`deep-reverse-146/xhs-comments.har`）与 APIReGen 模型（`deep-reverse-146/xhs-apiregen-model.json`）只给出接口结构，抓包中的会话凭据按约束不复用。

GitHub 复核：`xiaohongshu-cli`、`xhshow` 已是包内最佳匿名方案；`maoxiancat/xhs-discution-web-crawler` 明确要求用户登录；`Smoaflie/rednote_interface` 需要用户 Cookie/扫码；`submato/apiserver-xhs-mcp` 是付费 DataFlow Token 路线（无需小红书账号，但需用户自己开通并按次计费）。没有发现经实测可用的免费匿名完整回复树工具。结论：原生会话和完整树需要用户本人在正常浏览器登录，或配置有授权的第三方数据服务；插件不伪造凭据。

### Instagram 原生会话与完整评论树

本轮直接复测：`i.instagram.com/api/v1/media/<pk>/comments/` 在多种 Android UA 与公开 app-id 下都返回 `status=fail`；`www.instagram.com/api/v1/media/<pk>/comments/` 302 到登录；GraphQL 访客查询返回 `1675002`。`facebookexternalhit` UA 的 embed 页能读公开正文/媒体，yt-dlp 有界评论样本可继续用。GitHub 复核：`Bilal140202/igagent` 是免登录媒体采集，没有评论树；`p33mTheRealOne/social-pulse` 只给公开计数与有界样本，完整数据仍要用户 Cookie；`brightdata/instagram-scraper`、`everyinfra/instagram-scraper-python`、`okdataapi/instagram-api` 都是需授权/计费的数据服务。结论不变：完整树需要登录态或授权数据服务。

### 各平台完整回复树

当前可证明的树状覆盖：X conversation 有界回复、B站子回复、微博 `hotFlowChild` 有界子回复与旧版分页、YouTube `total,parents,replies,replies_per_thread` 有界深度、TikTok 评论/回复端点、Tumblr 正文与可见回复计数。小红书子评论在验证码边界内；Instagram 仅有样本；Facebook 公开搜索与帖子预览不保证完整反应及评论。任何适配器返回的 `total` 与 `comments_returned` 都分开登记，公开计数不等于完整树。

## REA / mitmproxy / APIReGen 的使用边界

REA 浏览器场景用 `research_rea_proxy_capture.py` 启动显式代理 Edge，再以 connect 模式调用 `capture_browser_scenario`，动作字段必须用 `action` 与 `duration_ms`；REA launch 本身不继承代理环境变量。已取得 Tumblr SSR、XHS 与 Instagram 的 DOM/网络证据，不读取 Cookie 或令牌。mitmproxy 用于 XHS HAR，APIReGen 用于接口结构假设；两者不提供可用登录态，也不把抓包中的认证字段变为插件能力。

## 相关文件

- `assets/social-platform-health-1.4.8.json`
- `references/social-platform-obstacles-1.4.7.md` 及更早版本保留历史结论
