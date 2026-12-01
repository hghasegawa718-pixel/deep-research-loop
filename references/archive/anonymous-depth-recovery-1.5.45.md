# 1.5.45 Tumblr 匿名回复树

## 路线

公开帖子的 SSR 页面提供站点自身的 `window.tumblr.apiFetch`。适配器在 `persist:false` 的全新浏览器上下文中打开 `<blog>/<post_id>` 规范路径，先请求 `/v2/blog/<blog>/post/<id>/replies?mode=replies&sort=best`，再对每个 `replyCount>0` 的根请求 `/v2/blog/<blog>/post/<id>/replies/<replyId>?mode=replies`。请求头中的 bearer 值是站点发给访客的匿名会话值，由页面自己添加；适配器不读取用户 Cookie、令牌或浏览器 profile，也不打包该值。

每个根/子回复记录 id、replyId、parentId、作者、正文、时间、replyUrl 与 replyCount。深度和节点数由 `--max-depth`、`--max-nodes` 限制，服务端 `links.next` 只跟到 `--pages`。原始 JS 返回值保留在 `tumblr-thread-raw.json`，摘要在 `tumblr-thread-summary.json`。

## 线上证据

`https://www.tumblr.com/2025inreview/802394382071365632`：根端点 48 条，沿 4 个子回复端点取得 9 条子回复，共 57 条；`totalReplies` 提示 96。5 次请求均 200，没有错误回执。结果与提示数不等，继续标 `complete=false`。

回执目录：`work/social-platform-audit-20261118/tumblr-thread-live-1755/`。

## 死胡同

LurkAPI 的免费 TikTok 评论工具要求 Turnstile 真人检查，GetXAPI 免费 X viewer 也返回 Turnstile 挑战，SaveIGReel 的 Instagram 评论导出同样触发 Cloudflare 挑战。按不绕验证码的约束，这些路线只记录，不接入自动适配器。
