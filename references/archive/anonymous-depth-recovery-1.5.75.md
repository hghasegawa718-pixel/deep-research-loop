# 1.5.75 Reddit 深分页默认

`research_reddit_gql.py` 的匿名 `PostComments` 游标队列在 1.5.73 已按顶层 sentinel 优先、分支 `more.count` 从大到小处理。150 页默认在帖子 `1xtzyoo` 读到 6941 条唯一评论；同一公开帖提高到 350 页、4 万节点上限后读到 **7560** 条，提示 9059，仍有 121 个游标待处理。

默认预算改为 `--pages 350 --max-nodes 40000`。低评论帖仍会在游标耗尽时自然停止；需要快速探测时显式降低 `--pages`。结果仍是有界匿名窗口，`complete=false`，不登录、不读 Cookie 或 profile。

证据：`work/social-platform-audit-20261118/reddit-gql-350-1575/reddit-gql-result.json`。
