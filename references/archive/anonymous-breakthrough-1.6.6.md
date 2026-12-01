# 1.6.6 Tumblr canonical 原作匿名 notes 突破

公开 reblog 页或裸 `/post/<id>` 有时只显示很小的 note 集合，或触发真人验证。第一方 SSR 的 `___INITIAL_STATE___` 里公开 post 对象带有 `canonicalUrl`、`postUrl`、`noteCount` 和 `replyCount`。`research_tumblr_canonical_notes.py` 只读取这个公开 SSR 对象，解析 canonical 原作的 blog 和 post id，再在原作路由上调用站内 `window.tumblr.apiFetch` 的 `/v2/blog/<blog>/notes?id=<post_id>&mode=...`，按服务端 `links.next` 翻页。

线上复核：`https://www.tumblr.com/staff/832577330595643392` 的 SSR canonical 指向 `safety/832558375726366720`，reblog 本身只有 2 条回复样本；原作路由读到 496 条 notes、230 条回复，回复提示 268、notes 提示约 25200。结果仍是有界公开 notes，不声称完整嵌套树，`complete=false`。SSR 与 notes 原始响应都保存在输出目录。

边界：canonical 只取第一方 SSR，不推测私有搜索图；不读 Cookie、令牌、登录态或浏览器 profile；不绕验证码或轮换身份；计数只是提示。公开 reblog 的 `canonicalUrl` 缺失时退回到请求路由。
