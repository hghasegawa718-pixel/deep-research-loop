# 匿名阅读器与签名回复的边界（1.6.142）

本轮逐项联网搜索后做了新的匿名实测。原始回执留在本机工作目录，不计入插件包；插件包只收脱敏摘要和 SHA-256，摘要里的 `raw_receipts` 能绑定原始字节。所有结果 `complete=false`。

- **Reddit RSS**：`www.reddit.com/r/.../.rss` 经代理 HTTPError、直连超时；`old.reddit.com` 经代理 HTTP 200 但正文是 `Welcome to Reddit` 登录外壳，换 Atom/curl/浏览器/JSON 四种 Accept 与 UA 后 12 次探测中仅两次 200，仍是同一登录外壳。公开 RSS 不是当前帖子评论树入口，见 `boundaries/reddit-rss-summary.json`。
- **通用阅读器后端**：`example.com` 在 Google Translate 与 Jina 阅读器都能 200，说明后端本身可用；Reddit 目标经翻译代理 403、Jina 200 但正文明确写出目标 403/`blocked by network security`，allorigins 520/522、corsproxy 403。结论是目标站封锁，不是后端下线，见 `boundaries/anonymous-reader-backends-summary.json`。
- **Wayback CDX**：Reddit、Instagram、TikTok 三个目标的 CDX 查询都是 HTTP 200、`[]` 三字节，未找到可读取快照，见 `boundaries/wayback-cdx-summary.json`。
- **抖音评论**：本地 a_bogus 签名获取的公开主评列表正常返回 1 条主评与 1 条内嵌回复；按上游公开源码的 `item_id`/`comment_id` 契约签名的 `/comment/list/reply/` 两次都 HTTP 200、正文 0 字节；页面点击也没有发出 reply RPC。只有 `reply_comment` 内嵌预览可读，见 `boundaries/douyin-signed-reply-summary.json` 与 `boundaries/douyin-upstream-contract-summary.json`。

这些是接口级边界，不证明服务端内部原因，也不作为验证码、登录态或出口轮换的许可。签名 URL 中的 `msToken`、`verifyFp`、`a_bogus` 留在包外，包内只存状态、字节数和哈希。
