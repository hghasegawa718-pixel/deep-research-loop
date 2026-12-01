# Redlib 公共实例复核（1.6.111）

2026-11-20 对 Redlib 实例目录列出的 15 个公开实例做匿名可达性复核，统一探测 `/r/technology`。原始响应与逐文件 SHA-256 在 `assets/live-receipts-1.6.111/redlib-instances/`，汇总 `redlib-instances-report.json`（`key_used=false`、`paid_calls=0`）。判定为可用需 HTTP 200、正文大于 30 KB 且含清单标志；否则记录真实状态。

| host | HTTP | 字节 | 判定 |
| --- | --- | --- | --- |
| redlib.catsarch.com | 429 | 7267 | 限流 |
| redlib.privacyredirect.com | 403 | 2679 | 拒绝 |
| safereddit.com | 200 | 4343 | 非清单页（挑战/外壳） |
| redlib.freedit.eu | 403 | 5603 | 拒绝 |
| redlib.nadeko.net | 418 | 2919 | 反自动化 |
| l.opnxng.com | 429 | 7267 | 限流 |
| red.artemislena.eu | 200 | 7128 | 非清单页 |
| redlib.tux.pizza | — | — | SSL 错误 |
| redlib.perennialte.ch | 410 | 10945 | 下线 |
| redlib.vimmer.dev | — | — | SSL 错误 |
| lr.n8pjl.ca | — | — | SSL 错误 |
| redlib.ducks.party | 200 | 1790 | 非清单页 |
| redlib.kittywi.re | — | — | SSL 错误 |
| libreddit.privacydev.net | 502 | 552 | 网关错误 |
| redlib.miningtcup.me | 400 | 105 | 错误 |

结论：15 个实例没有一个返回可用的公开清单页（usable=[]）。这与此前 `research_reddit_public.py` 记录的 Redlib 网络安全挑战一致。Reddit 匿名路线继续依赖 `research_reddit_gql.py` 的匿名 GraphQL 游标、`research_reddit_receipt_union.py` 并集，以及 Arctic Shift / PullPush 归档适配器；不把 200 挑战页当成正文，不循环重试失效实例，不轮换身份。插件不内置这批失效实例作为默认回退。
