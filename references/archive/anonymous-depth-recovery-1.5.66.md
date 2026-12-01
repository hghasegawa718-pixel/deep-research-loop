# 1.5.66 Reddit 匿名 GraphQL 顶层游标优先深分页

## 改动

`research_reddit_gql.py` 的 `PostComments` 匿名游标原先进入单一 FIFO 队列。页面 1 通常一次发现上百个游标，其中少量是 `depth=0` 且无 `parentId` 的顶层 sentinel，其余是子评论 `more` 分支。FIFO 会立即消费分支，40 页预算大部分花在每次只新增个位数评论的小分支上。

现在维护两个队列：顶层 sentinel 优先，分支游标只在 sentinel 耗尽后消费。回执新增：

- `cursor_strategy`: `sentinel_first`
- `sentinel_cursors_discovered` / `branch_cursors_discovered`
- `sentinel_pages` / `branch_pages`
- 每个 `page_rows` 项的 `cursor_kind`: `initial` / `sentinel` / `branch`

去重、页数与节点预算、`complete=false`、无登录/Cookie/令牌落盘等约束不变。

## 实测

代理 `http://127.0.0.1:7890`，帖子 `1xtzyoo`（平台提示 9045）：

| 运行 | 页数 | 唯一评论 | sentinel 页 | branch 页 | 待处理游标 |
| --- | --- | --- | --- | --- | --- |
| 安装版 1.5.65 旧队列 | 40 | 1399 | 未记录 | 未记录 | 89 |
| 源码 1.5.66 新队列 | 40 | 2165 | 40 | 0 | 324 |
| 1.5.67 默认 150 页 | 150 | 6007 | 42 | 108 | 263 |
| 1.5.67 深跑 350 页 | 350 | 7006 | 42 | 308 | 119 |

150 页之后新增 200 页只多 999 条，边际收益明显下降，因此默认预算定为 150 页。独立 12 页 sentinel-only 探针曾读到 1794 条，证明顶层 sentinel 是本帖的主要匿名窗口。新适配器在相同预算下超过该探针，因为 sentinel 耗尽后继续使用分支游标。隐藏、删除和登录态评论无法匿名判定，仍 `complete=false`。

证据目录：`work/social-platform-audit-20261118/reddit-gql-installed-1800/`、`reddit-gql-sentinel-1800/`、`reddit-gql-pages-1800/`。

## 本轮其他死路

- `https://www.reddit.com/svc/shreddit/comments/r/...` 代理下 403 Blocked，直连超时；`svc/shreddit/t3_.../comments?sort=top` 代理下 200 但是 314957 字节 `page_not_found` HTML，`shreddit_comments=0`。
- TikWM 公开回复端点 `reply_count` 取 20/30/50/100 在 `cursor=0` 时全部返回 9 条；2026-11-18 发现这是游标未推进造成的，后续游标仍能取到更多回复，见 [1.5.68 TikTok 回复游标](anonymous-depth-recovery-1.5.68.md)。
- Tumblr `api.tumblr.com/v2/...` 四个公开路径全部 HTTP 401，不存在可用的 guest anonymous v2 API；保留 SSR + 站内 `apiFetch` notes 路线。

## 约束

不登录、不读取或打包用户 Cookie/令牌/浏览器 profile，不绕验证码或身份轮换。Reddit application-only token 和 loid 只在内存，不写入回执。平台计数仅作线索，公开样本与完整树分开记。
