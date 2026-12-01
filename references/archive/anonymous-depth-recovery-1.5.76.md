# 1.5.76 匿名路线复核：Tumblr v1 正文与两条失败候选

本轮继续遵守匿名约束：不登录、不读取用户 Cookie/profile、不解验证码、不轮换身份、不绕地区封禁。所有数量提示只作线索，结果 `complete=false`。

## Tumblr 第一方 v1 公开读取（新增可用）

公开博客子域的 `https://<blog>.tumblr.com/api/read/json?id=<post_id>&num=1` 返回 `var tumblr_api_read = {...};`，无需 API key、OAuth、登录态或浏览器 profile。线上对 `nostalgebraist/682571098666205184` 实测 HTTP 200，取得 `regular-body` 27864 字符、`regular-title`、`slug`、canonical URL、标签与 note 提示 101。

新增 `scripts/research_tumblr_readv1.py`：接受规范 URL 或 `--blog/--post-id`，默认带 `--proxy` 走用户本机代理，原始响应与归一化结果分别保存；回执记录 `authentication=none`、`cookies_read=false`、`captcha_solved=false`、`complete=false`。它适合 SSR 页面出现真人验证时的正文回退，仍不能给出完整回复树。`www.tumblr.com/api/read/json?id=...` 实测 404，v2 posts 端点实测 401，不能当作无凭据路线。

证据：`work/social-platform-audit-20261118/tumblr-v1-read.raw.js`、`tumblr-v1-adapter-1576b/`。

## Instagram IGWatcher 冷却复核

21:23 的 403 限流到 21:33 用安装版同帖复核仍返回 `post_full_http_403`，没有换身份或重试绕过。证据：`igwatcher-cooldown-2133/`。

## Random Giveaway Picker 候选（未封装）

公开 JS 暴露 `/api/instagram/post?url=`、`/api/comments/start`、`/api/comments/status?id=`、`/api/comments/replies?job=&comment=`。浏览器匿名上下文实际启动任务并读到 93 条唯一主评，`truncated=true`；任务内评论的 `replyCount` 全空，回复端点返回空数组，对本任务外评论返回 400 `Invalid request.`。因此只取得有界主评样本，不能补 Instagram 子回复，不封装。直接 urllib 请求该站 API 得到 403/404，浏览器上下文可访问，说明实际路线依赖站点页面自身会话；本轮没有复用或导出该会话凭据。证据：`rgp-probe-2135.py`、`rgp-status-2135.json`、`rgp-3497.js`。

## Reddit 500 页预算

同一 `1xtzyoo` 用 500 页/5 万节点深跑在十分钟内未结束，主动停止，没有新增可引用数字。1.5.75 的 350 页/4 万节点、7560 条唯一评论仍是最后一次线上实测值。
