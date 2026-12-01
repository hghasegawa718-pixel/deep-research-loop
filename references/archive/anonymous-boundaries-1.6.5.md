# 1.6.5 匿名边界与冗余源

## Reddit

- `api.pullpush.io/reddit/search/comment/`：本轮线上 521，保留为失败源。
- Arctic Shift `/api/comments/tree` 与 `/api/comments/search`：每请求 `limit` 上限为 100；超过会返回 `limit must be between 1 and 100`。同一帖 1xzzjn8 两源均读到 13 条、提示 14；多帖复核 tree/search 集合一致，新增 search 只作为树端点超时时的冗余，不声称增益。
- `embed.reddit.com`：REA 受控浏览器场景 `ev_fe0c448a21b3cae37f42b16cd32f648146f0bd71581b623c5fc0b6c1882d55e4` 记录 403 和 “You've been blocked by network security”；普通 HTTP 能拿到帖子标题但无评论节点。
- `old.reddit.com` 的 `.json` / `.rss` 路径：HTTP 200 但正文是登录欢迎页；`www.reddit.com` 直连 403/429。`reddit.fetcher.sh` 的 llms.txt 明确是按次付费 x402 或预付费 key，不属于匿名无人工路线。
- redlib 实例清单经官方仓库读取后逐个探测：403/429/418/Anubis 真人验证，不作为绕过目标。

所有结果只作有界匿名窗口，`complete=false`；不读取 Cookie、登录态、令牌或浏览器 profile。
