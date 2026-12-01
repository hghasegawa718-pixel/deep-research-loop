# Reddit fetcher.sh 授权补全路线（1.6.128）

2026-11-20 匿名复核 Reddit 直连 JSON 和 `reddit.fetcher.sh` 公开文档。五个匿名 Reddit JSON 主机在当前出口都 ConnectTimeout，原始记录见 `assets/reddit-fetcher-contract-1.6.128/` 之外的 `evidence-1127/reddit-json-hosts-1127.json`（发布包只带官方合同和匿名 402 回执）。

官方公开文档与目录：

- `GET https://reddit.fetcher.sh/.well-known/ai-catalog.json` — HTTP 200，2,870 字节，SHA-256 `0a0aa0095cbc863196588f22a925f5da1314a40cca584c7b997acfed71af410d`
`GET https://reddit.fetcher.sh/index.md` — HTTP 200，4,079 字节，SHA-256 `6a4756b8a585a7aa0ea184d63613a0c3c563f3d12ad6c5164a5a464ececebe04`
- `GET https://reddit.fetcher.sh/llms.txt` — HTTP 200，3,186 字节，SHA-256 `b3574ed025674c47745966bbabee22d4339d3ee4d9012ac6cbb8bf6c38319593`
- 无凭据调用 `GET https://reddit.fetcher.sh/api/post/1xtzyoo/comments?limit=2` — HTTP 402，4,424 字节，SHA-256 `4d575049afc5eb786d5e4579029faaecf379361d1625aff308ef2e61f09b6600`

文档列出 15 个 GET 端点，每次 0.002 美元，付款方式为 x402 链上支付或预付 `bby_live_` Bearer Key；明确不需要 Reddit API 审批、OAuth 或账户。这里没有匿名免费层，402 回执是接口级证据，不把付费服务说成匿名突破。

新增 `scripts/research_reddit_fetcher.py`：默认离线规划帖子、评论、单条回复、搜索、subreddit 帖子、用户评论六类缺口，参数和 sort/limit 按公开 OpenAPI 约束检查；显式 `--send` 才向服务发一次 GET，密钥只从用户环境变量 `FETCHER_REDDIT_API_KEY` 读取，不落盘、不打印、不打包。插件有意不实现 x402 自动付款，不代注册、不代付费、不自动重试、不读 Cookie/登录态/profile。

```text
python scripts/research_reddit_fetcher.py --gap reddit_comments \
  --param id=1xtzyoo --param sort=top --param limit=100 \
  --output-dir writer/reddit-fetcher-first
```

确认价格、参数和账户授权后，同一命令加 `--send`。`plan.json` 保留合同哈希、402 边界、`licensed_route=true`、`anonymous=false`、`complete=false`；`result.json` 记录是否真实发送。平台提示数只作线索，不声称完整评论树。
