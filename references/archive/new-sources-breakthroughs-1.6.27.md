# 1.6.27 携程问答、景点与美食点评

`scripts/research_ctrip_ask.py --url <公开携程URL> --output-dir <目录> [--proxy ...]` 用公开 reader 投影读取三类页面，按 URL 自动选模式：

- `/asks/list/...`：线上读到 20 个真实 `askId`，可用于逐条读详情；不自动翻无限页。
- `/asks/detail?askId=...`：线上 askId 16826114 读到问题标题、作者时间和 2/2 条回答正文，相关 askId 作为继续读取的线索。
- `/sight/<城市>/<id>.html`：线上成都动物园页保留原始 markdown、SHA-256、10 条可见点评和 3 个用户问题提示（56/3/5 个回答）。`?page=2`、`?page=3` 返回同一批点评，因此不把参数当成分页能力。
- `/food/<城市>/<id>.html`：线上成都吃客页读到 9 条带作者、人均消费、口味/环境/服务评分和发布日期的点评样本，提示总数 301。

所有模式都保存 `reader.md` 与 `ctrip-ask-result.json`，标 `complete=false`。公开 reader 是第三方渲染投影，不是携程一手 API 证明；提示总数只作覆盖线索，不能替代已读条数。没有读取 Cookie、登录态或浏览器 profile，也没有绕验证。

同一轮的否定证据：知乎普通问题页在全新匿名浏览器返回 40362；第三方知乎评论抓取工具需要付费 API Key 或浏览器反自动化参数，本轮未使用；携程旧 `/questions/` 路径只到短壳，飞猪旅行 reader 为 422。回执在 `work/new-sources-20261119/boundary-1627`。
