# 1.5.25 YouTube 评论预算实测

- 低预算 1000/100/500/5/3：108 条评论。
- 推荐预算 5000/1000/1000/1000/10：733 条唯一评论，646 根评论 + 87 回复，无重复 ID。
- 极限预算 10000/1000/1000/1000/10：仍是 733 条；提示约 804 条，匿名公开窗口到顶。
- 证据：`work/social-platform-audit-20261117/retries/youtube-deep-1000-1518/`、`youtube-max-1518/`、`youtube-max10000-1518/`。

评论与回复在结果 JSON 的 `info[0].summary.comments` 中，同时原始 `*.info.json` 保留 `parent` 字段以区分根和回复。结果仍标 `bounded_tree=true`，不把提示总数写成已读完整树。
