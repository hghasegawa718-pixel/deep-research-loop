# 1.6.120 抖音子回复匿名端点复核

本轮用公开视频 `7387714210857372940` 与真实根评论 `7436197833286058793`（主评列表提示 `reply_comment_total=1`）匿名复核抖音回复端点。未使用 Cookie、登录态、签名令牌或验证码绕过；全部经本地代理读取公开响应。

| 端点/参数 | 结果 |
| --- | --- |
| `www.iesdouyin.com/web/api/v2/comment/list/reply/`（`item_id`/`aweme_id`/`group_id`，GET/POST） | `status_code=1`, `status_msg="Url doesn't match"`。 |
| `www.iesdouyin.com/web/api/v2/comment/reply/list/` | 同上。 |
| `www.douyin.com/aweme/v1/web/comment/list/reply/`（GET/POST，form/JSON） | HTTP 错误或 0 字节空体。 |
| `www.iesdouyin.com/aweme/v1/comment/list/reply/`（`aweme_id`/`item_id`/`group_id`，含 `aid=6383`） | HTTP 200，但响应是空 `comments` 加 `status_code=-99999` 日志段；所有参数组合均无回复正文。 |

主评接口仍返回真实主评（本例 10 条，5 条提示有回复），但 `reply_comment` 数组为空。结论：旧版 reply 端点仍关闭，新发现的 v1 端点虽接受请求形状，却只返回空结果，不能作为匿名子回复来源。抖音评论适配器继续把子回复记为有界样本、`complete=false`。

原始响应和 SHA-256 在本目录 `probe.json` 与各 `*.raw`。证据已并入 DRL 1.6.120 与 AWR 0.3.197 并安装到两棵技能树。完整约 0.98 GB 分发 ZIP 另待磁盘空间恢复后重建；已先交付仅 191 KB 的 delta 包，内容与安装文件逐字节核对。
