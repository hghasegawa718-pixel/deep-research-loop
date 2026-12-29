# 官方 API 路线（2.0）：YouTube / Reddit / X

脚本：`scripts/research_official_api.py`。所有结果标记 `access_mode: "official_api"`，**不计入匿名覆盖**。

## 原则

- Key 只从环境变量读取；输出/回执只记录"是否存在"，所有写盘文本对 key、token、Basic 串做替换为 `<redacted>`（单测验证）。
- 默认只出计划（`plan` 或不带 `--send`），不联网；`--send` 才发请求。缺 key 时 `--send` 直接返回 `missing_env`，0 请求。
- 429：最多一次 Retry-After 等待（上限 60 s），再 429 即停 `rate_limited`；不轮换身份/Key。
- 输出：`D/comments.jsonl`（id, parent_id, root_id, platform, author, author_id, text, created_at, like_count, reply_count, source）、`D/raw/*.json` + `D/raw/manifest.json`（sha256）、`D/receipt.json`；stdout 一行 JSON 摘要。

## 环境变量

| 平台 | 必需 | 可选 |
|---|---|---|
| YouTube | `YOUTUBE_API_KEY` | — |
| Reddit | `REDDIT_CLIENT_ID` `REDDIT_CLIENT_SECRET` `REDDIT_USER_AGENT`（格式 `platform:app:version (by /u/name)`） | `REDDIT_USERNAME` `REDDIT_PASSWORD`（script 应用走 password grant） |
| X | `X_BEARER_TOKEN` | — |

## YouTube Data API v3

`videos.list(statistics)` 取 `commentCount` → `commentThreads.list(part=snippet,replies, maxResults=100, order=time|relevance)` 翻到无 `nextPageToken` → 对 `totalReplyCount > 内联回复数` 的线程调用 `comments.list(parentId)` 翻到底。每次调用 1 配额单位，默认日配额 10,000。

`complete=true`：线程页翻尽，且每个需展开的线程回复页都翻尽。`commentCount` 包含待审/垃圾/已删评论，无法精确相等，差值只作 `hint_total` 参考；单线程回复数不足记在回执 `reply_count_mismatch_threads`。

## Reddit OAuth

`POST https://www.reddit.com/api/v1/access_token`（client_credentials 或 password）→ `GET https://oauth.reddit.com/comments/<id>?limit=500&depth=10&raw_json=1` → `more` 桩以每批 ≤20 个 id 调 `/api/morechildren`，循环直到没有新桩；"continue this thread"（`id="_"`）桩用 `/comments/<id>?comment=<parent>` 展开。限速 100 QPM/客户端：请求间隔 ≥0.6 s，并遵守 `X-Ratelimit-Remaining/Reset`。token 响应不落盘。

`complete=true`：没有未解析的 more/continue 桩，**且**请求过的 id 全部返回（被删 id 未返回 → `requested_not_returned`，判 false）。

> [!WARNING]
> Reddit 已于 2026-10-31 停止受理新的公开 Data API 应用，并宣布 2027 年逐步下线。只有用户**已有**的 key 能用；没有时回退到 `research_authorized_browser.py`（用户授权会话）或 Arctic Shift 存档。

## X API v2（按量付费）

- `x-conversation`：`/2/tweets/:id` → `/2/tweets/search/recent?query=conversation_id:<cid>`，`next_token` 翻页。
- `x-search`：`/2/tweets/search/recent`。
- `x-user-timeline`：`/2/users/by/username/:u` → `/2/users/:id/tweets`（`pagination_token`）。

**必须给 `--max-usd`**。预算守卫按"帖子读 ~\$0.005 + 展开用户读 ~\$0.010"最坏情况，在每页请求前缩小 `max_results`；不够一页（search 最少 10）即停 `budget_exhausted`，永不超额。价格可用 `--price-post/--price-user` 按控制台实际价覆盖。

边界：recent search 只覆盖 7 天——对话根帖早于 7 天时 `complete=false`；全量归档 `/2/tweets/search/all` 需更高权限，未使用；受保护账号回复对 app-only token 不可见；用户时间线最多 3,200 条。

## 用法

```text
python scripts/research_official_api.py plan --platform youtube --target <url> --expected-items 2000
python scripts/research_official_api.py youtube-comments --video <id|url> --output-dir D --send
python scripts/research_official_api.py reddit-thread --url <post url> --output-dir D --send
python scripts/research_official_api.py x-conversation --tweet <id|url> --output-dir D --max-usd 2 --send
python scripts/access/research_access_doctor.py --output-dir D   # 汇总当前可用的非匿名路线
```

本机无任何 key：plan/doctor 均为 `ready=false`（smoke 输出见 `research-plugins-v2/smoke/official/`）。
