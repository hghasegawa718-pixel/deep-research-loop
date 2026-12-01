# 匿名桥接边界复核（1.6.115）

2026-11-20 对两条此前未深挖的匿名桥接做实测，原始回执与 SHA-256 在 `assets/live-receipts-1.6.115/`（`key_used=false`、`paid_calls=0`）。

## RSSHub 公共实例：全部不可用

对实例列表中的 12 个公共实例探测 `/github/trending/daily`，原始响应在 `rsshub-instances/`，汇总 `rsshub-instances-report.json`。结果：`usable=[]`，状态为 403 / 503 / 404 / SSL 错误 / 502，没有一个返回可解析 RSS。公共 RSSHub 桥在当前出口不能作为匿名替代路线，插件不内置这批实例作为默认回退。

## 微信公众号文章评论：真人验证

对一篇公开文章（URL 在 `wechat-comment-gate-report.json`）匿名抓取 4.9MB HTML，页面内联 `comment_id=4520446507472535553`、`biz`、`mid`、`sessionid`，但 `window.appmsg_token = "" || ""`、`comment_enabled` 为空。说明匿名访问拿不到评论签名 token。

从页面加载的 `appmsg_comment.*.js` 提取到当前真实路由是 `/mp/appmsg_comment?action=getcomment`（旧的 `/mp/comment`、`/v1/getcomment` 返回 404）。用页面内真实参数请求该路由：HTTP 200 但正文是 2138 字节的「验证」页，不是评论 JSON。这是明确的真人验证边界，此前记录的 `no session` 判断准确。

匿名文章正文仍可读；评论的授权补全路线是 DataXAPI `wechat_mp.articles.comments.list` 与 SocialToAI `wechat.comments`，两者都只规划、需要用户自己的 Key。本轮不登录、不读 Cookie/令牌/profile、不绕验证码。

## 结论

这两条都不构成可突破的匿名路线，属于接口级可说明的边界。把有界正文/验证页写成评论原文是错误的，插件继续标 `complete=false`。
