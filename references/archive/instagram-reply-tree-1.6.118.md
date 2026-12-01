# 1.6.118 Instagram 回复树的公开 Actor 契约

本轮针对「Instagram 原生 API `login_required`、GraphQL 1675002、yt-dlp 只给有界样本」继续联网搜索。证据原件在 `assets/apify-ig-reply-tree-1.6.118/`，均通过匿名公开 Apify metadata/build API 取得，未使用 token、平台 Cookie 或登录态。

| 证据 | SHA-256 | 结论 |
| --- | --- | --- |
| `publicsignallabs-meta.json` | `17d859af9f1c686e1380cdb33fc96d15e6a0bf89f6cd0989bea08ffc53705068` | actor 公开，`description` 明确「optional nested replies / preserve thread relationships / parent/child linkage / no login or proxy setup」。 |
| `publicsignallabs-build.json` | `fdafe870dada914777d949020c14e3d27eedd855fb63424141eb4b1a8188e586` | 公开 `inputSchema` 有 `includeReplies`、`repliesLimit`、`resultsLimit`、`maxPages`；README 写明父/子关联与去重。 |
| `gabruck97-meta.json` | `e80841321b49de6c797e4fda17a60c65d6d486ee968aedcfbcdeb8c649d4219c` | README 声称 hierarchical reply threads，但公开 dataset schema 只有 `commentId` 等字段，没有 parent/reply 字段。 |
| `gabruck97-build.json` | `e0e99abbe2e96dfb7715d95809cd3a044cfadcb09171ccc41bb61cc0e4886b17` | `exampleRunInput` 为 `helloWorld` 占位符；公开 run 列表返回 401，匿名证据无法验证回复树。 |
| `memo23-meta.json` | `a7cb2e6921df4a15d217cc26a71c560a9a9aacbf5c1690d4fa4f3bee54b728ce` | README 明说 nested replies 需要 session cookie；不受本次约束允许。 |
| `memo23-build.json` | `ff610b1df112bf47f61039ea9e2853b2e96c46c5404dab21ec08887e0dabf9a0` | `inputSchema` 暴露 `cookies` 字段，确认其回复树依赖登录态。 |

`GET /v2/acts?search=...` 匿名返回 401，因此候选发现改由公开网页搜索完成。公开 actor 详情必须用 Apify 实际的 `owner~name` 形式；`owner/name` 路径返回 404。适配器 `research_apify_actor.py` 已接受两种写法并新增离线测试。

## 规划命令

```text
python scripts/research_apify_actor.py   --actor publicsignallabs~instagram-comments-replies   --payload-json "{"media":["<公开帖子URL>"],"includeReplies":true,"resultsLimit":100,"repliesLimit":100,"maxPages":10}"   --output-dir writer/apify-ig-replies-first
```

默认只写计划文件，不联网、不需要密钥。只有用户自行开通 Apify、确认计费并配置 `APIFY_TOKEN` 后，才用同样参数加 `--send` 发一次请求。当前公开价格是按 dataset item `$0.0004` 加每页 `$0.0015`；免费运行最多保存 20 条顶层评论且禁用 `includeReplies`。适配器不代付、不重试、不保存密钥。

即使服务返回父子字段，也只是第三方对公开可见数据的有界抓取：仍须核对平台提示总数与去重后的节点数，结果继续标 `complete=false`。本轮没有真实运行，不宣称 Instagram 回复树已全量取得。

## 与其它路线的关系

匿名 yt-dlp、`research_instagram_embed.py` 和公开索引继续负责正文与有界样本；本页只补一条**用户自备密钥**的回复树候选。X 关注流、小红书原生会话、验证码、地区出口和完整树边界不因此解除。
