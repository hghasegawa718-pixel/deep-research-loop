# 1.5.22 匿名路线天花板复核

本轮只记录再次实测后的边界。所有项目 `complete=false`，没有读取用户 Cookie、登录态、令牌或浏览器 profile。

| 项目 | 实测 | 边界结论 |
| --- | --- | --- |
| B站排序 | `mode=0/1/2/3` 各 20 页，均 172 个唯一根，集合完全相同 | 376/378 节点是当前匿名窗口上限 |
| Reddit 归档 | PullPush `size=1000` 返回 44 条；Arctic Shift 42 条 | 归档快照上限，不是实时全树 |
| 抖音子回复 | reply endpoint 30 秒浏览器等待仍 `timeout`，内嵌回复 1 条 | 签名端点不可用，不伪造子回复 |
| Instagram | picuki / imgsed / pixwox 均 403；原生 API `login_required` / `status=fail` | 评论需登录或用户密钥服务 |
| Facebook | 移动 Jina 页 29298 字节、6 个 `reply_comment_id`，但没有回复正文 | 回复 permalink 只剩登录页 |
| Crawlfeed | 页面声明免账号少量查询，实际表单要求 Cloudflare Turnstile | 按红线不绕验证码 |
| 代理出口 | 订阅组 30 个节点中 29 个超时，仅 Direct 可用 | 无干净备用出口可试 |

证据目录：`work/social-platform-audit-20261117/retries/` 中的 `douyin-reply-30s-1518/`、`weibo-deep-1000-1518/`、`youtube-deep-1000-1518/`、`bilibili-union-child50-1518/`。
