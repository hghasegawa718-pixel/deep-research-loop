# B站动态/opus 匿名评论解析链路（1.6.112）

2026-11-20 实测：B站新版动态（`/opus/<id>`）的网页可能出现验证，但公开 `web-dynamic/detail` 端点匿名返回评论路由参数。原始回执与 SHA-256 在 `assets/live-receipts-1.6.111/bilibili-opus-detail/`，汇总 `bilibili-opus-detail-report.json`（`key_used=false`、`paid_calls=0`）。

## 解析链路

1. `GET https://api.bilibili.com/x/polymer/web-dynamic/v1/detail?id=<opus或dynamic数字ID>&features=itemOpusStyle` — 本轮 `code=0`，读到 `id_str`、`type=DYNAMIC_TYPE_DRAW`、`basic.comment_type=11`、`basic.comment_id_str=411665573`、`module_stat.comment.count=2125`。
2. 把 `comment_id_str` 作为 oid、`comment_type` 作为 type 喂给 `research_bilibili_dynamic_oid_comments.py`：它已实现 opus→detail→oid→公开评论游标的完整链路，保留逐页 SHA-256、跟随公开游标、不读 Cookie/令牌/profile。

## 本轮关键边界

- **非签名 `x/v2/reply/main` 可用**：同参数 `type=11&oid=411665573&mode=3&next=0&ps=20` 返回 `code=0`、20 条根评、`all_count=2125`。
- **WBI 签名 `x/v2/reply/wbi/main` 对该 oid 返回 -403（无权限）**：因此不要对动态 oid 误用 WBI 版；`research_bilibili_wbi_typed_comments.py` 适用于它声明的视频/图文动态，但动态 oid 的可靠路线是 `research_bilibili_dynamic_oid_comments.py` 的非签名游标。
- **深分页仍有界**：mode=2 只有 1 页，mode=3 共 20 页读到 316 个唯一根评，相对 2125 的提示只是有界窗口；子回复不在根评嵌入字段中，需要子页端点单独读取。`complete=false`，不把 316 当成 2125 全量。

## 与动态流边界一致

`x/polymer/web-dynamic/v1/feed/all` 在本轮返回 `code=-101`（需登录），所以登录后的关注流动态仍不可读；这里解析的是已知公开 opus/dynamic 单条链接，不涉及关注流，也不读取登录态。
