# 1.6.0 X 匿名公开高级搜索

此前 X 的站内搜索被记为登录边界或公开索引回退。复核 twitterviewer.app 的前端脚本后发现，站点自己的高级搜索页实际调用 `GET /api/x/search`，参数名为 `all`、`phrase`、`any`、`none`、`tags`、`from`、`to`、`mention`、`since`、`until`、`lang`、`minReplies`、`minLikes`、`minReposts`，布尔标记为 `media=1`、`verified=1`、`replies=0`、`reposts=1`、`sort=latest`。前端把服务端返回的 `cursor` 追加到同一 URL 翻页；这说明此前用 `q=` 或 `query=` 猜参数所得 400/404 不是搜索接口不存在。

`scripts/research_x_twitterviewer.py` 新增 `--mode search`，把这些字段显式暴露成 CLI 参数，并按 `top`/`latest` 两种排序去重。`--search-sorts top latest --pages 10` 在东京出口对 `OpenAI` 实测：top 10 页 207 条唯一、latest 10 页 200 条唯一、并集 407 条唯一，全部页 HTTP 200 且游标推进；回执只登记 `cursor_advanced`，不保存游标值、用户 Cookie、登录态或浏览器 profile。站点游标策略改变后读数可以不同，不回算首轮成绩。

证据：`work/social-platform-audit-20261119/x-twitterviewer-search-adapter/`（适配器回执与 JSONL）以及 `work/social-platform-audit-20261119/anonymous-boundaries-1600/`（前端脚本、接口文档和本轮负面状态）。样本仍标 `complete=false`；这不是 X 关注流或受保护推文，不替代登录态内容。

同一批负面证据确认：Arctic Shift `/api/comments/tree` 在 `limit=25000, start_breadth=1000, start_depth=1000` 下仍是 16 根/42 节点；`/api/comments/search` 也只有 42 条同一快照，因此旧 Reddit 帖的归档窗口已到顶。TikWM 评论接口当前直连 403、代理 404；这不是可依赖的匿名路线。抖音 reply 主机、Instagram HasData/2scraper、Facebook comments.php 的失败在 1.5.95、1.5.97 及更早证据中保留，本版不重复声明为新突破。
