# 1.5.73 Reddit 分支游标按量优先

`PostComments` 顶层 sentinel 读完后，剩余工作来自评论分支的 `more.cursor`。这些游标在同一个响应里带有公开的 `more.count` 提示。1.5.66 的队列把所有分支按发现顺序先进先出处理，导致每次只有 1–2 条的小分支先占满页预算，而 count=127、105、86 的分支排在后面。

现在分支游标使用按 `-count` 排序的堆，count 相同的按发现顺序处理。`count` 只是站点提示，实际返回数仍逐页核验并去重。

实测同一帖子 `1xtzyoo`（提示约 9050）：

| 策略 | 页数 | 唯一评论 |
| --- | --- | --- |
| 1.5.66 sentinel 优先，分支 FIFO | 150 | 6007 |
| 1.5.73 sentinel 优先，分支按 count | 150 | 6941 |

回执新增 `cursor_strategy=sentinel_first_branch_count_priority`。无登录、Cookie、令牌或 profile 落盘；公开窗口仍是有界样本，`complete=false`。

证据：`work/social-platform-audit-20261118/reddit-gql-priority-1816/reddit-gql-result.json`。
