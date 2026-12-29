# Crawlfeed 授权补全路线（1.6.120）

2026-11-20 匿名读取服务商公开 OpenAPI（`https://api.crawlfeed.dev/openapi.json`，HTTP 200，SHA-256 `1ac462c048ad88d162f19044ae941bc6e125c635af29856d443b09369e5b8f38`）和官方平台文档后确认：`/v1/{platform}/comments` 支持 29 个平台，`/v1/{platform}/replies` 支持 TikTok 和 Instagram；鉴权是 HTTP Bearer，`post_id` 必填，回复还需要 `comment_id`，可选 `cursor`/`fresh`/`enrich`/`include_raw`，官方示例用 `meta.next_cursor` 翻页。原始响应在 `assets/crawlfeed-licensed-1.6.120/`。

`scripts/tools/research_crawlfeed.py` 按这份公开契约规划请求，默认不联网、不需要密钥；只有显式 `--send` 且用户自己配置 `CRAWLFEED_KEY` 后才调用一次。密钥不打印、不写入回执、不进 URL。没有密钥时记 `api_key_missing`，不重试。每个平台一个工具名，例如：

```text
python scripts/tools/research_crawlfeed.py --tool tiktok_replies --args-json '{"post_id":"...","comment_id":"..."}' --output-dir <目录>
python scripts/tools/research_crawlfeed.py --tool instagram_comments --args-json '{"post_id":"..."}' --output-dir <目录>
```

这补的是**授权数据服务**能力：TikTok 回复树、Instagram 回复树和 29 个平台的评论分页可以由用户自己的 Key 查询。它不证明匿名可达，也不是平台官方接口；所有返回页仍标 `complete=false`，不把公开数据服务的样本写成平台全量树。用户没有配置 Key 时，这只是一个已验证的规划路线。

免费网页工具 `https://crawlfeed.dev/tools/instagram-comment-exporter` 声称免注册、免登录，但正常浏览器打开后显示 Cloudflare Turnstile：提交按钮停在「Checking your browser」，`cf-turnstile-response` 为空。没有求解或绕过挑战，所以不作为匿名路线，也不宣称它可用。
