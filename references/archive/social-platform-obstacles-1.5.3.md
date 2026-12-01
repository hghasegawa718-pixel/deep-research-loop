# 1.5.3 微博双排序评论窗口

微博 PC `buildComments` 的 `flow=0`（热度）和 `flow=1`（时间）返回不同的公开评论集合。`research_weibo_comments.py --ajax-pages 20 --flow both` 先按热度翻页，再按时间翻页，按评论 ID 去重。测试帖 `5352434046339577` 得到 665 条真实评论、37 个成功页，平台总数仍为 13646。证据在 `work/social-v150-probe/live-152/weibo-both/weibo-comments-result.json`。

这是匿名公开窗口的进一步扩展，不是全量树：热度排序在约 16 页后返回空行，时间排序继续到 20 页上限；两条排序合并后仍远少于总数，更深层保留给登录用户。适配器继续把 `total_number`、已读条数和 `complete=false` 分开登记。
