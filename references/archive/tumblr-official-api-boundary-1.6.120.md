# 1.6.120 Tumblr 官方 API 匿名边界

搜索结果提到 Tumblr 官方 v2 REST API 的 `/posts` 与 `/tagged` 可能无需认证。本轮以匿名请求实际复核：

| 请求 | 结果 |
| --- | --- |
| `/v2/blog/staff/posts?id=<post_id>&notes_info=true&reblog_info=true` | HTTP 401 `Unauthorized` |
| `/v2/blog/staff/posts?limit=5` | HTTP 401 `Unauthorized` |
| `/v2/tagged?tag=design&limit=5` | HTTP 401 `Unauthorized` |
| `/v2/blog/staff/notes?id=<post_id>` | HTTP 401 `Unauthorized` |

原始响应和 SHA-256 在本目录。结论：这套官方 API 不能替代 `<blog>/<post_id>` 的 SSR 正文和站内 `apiFetch` notes 路线；裸 `/post/<id>` 的真人验证边界不变。没有使用 API Key、Cookie 或登录态。

已并入 DRL 1.6.120 / AWR 0.3.197 并安装；完整分发 ZIP 因磁盘空间延后，delta 包与安装文件逐字节一致。
