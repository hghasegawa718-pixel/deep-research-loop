# 1.6.90 豆瓣裸话题链接规范化

以前把 `https://m.douban.com/group/topic/<id>/` 这类裸话题链接交给 `research_douban_group_topic.py` 会得到 HTTPError 和 0 行，而同一话题从公开 explore 页进入时可读。1.6.90 在输入是无查询参数的裸 topic URL 时，先匿名读取 `https://www.douban.com/group/explore`，只在同一公开页的链接里找相同数字 ID 的 `_spm_id` 规范链接；找到才替换，找不到就按原链接读取。`--no-resolve` 可以关闭这一步。没有登录、Cookie、令牌或验证码处理。

本轮真实复核：裸链接 `https://m.douban.com/group/topic/506062472/` → `https://www.douban.com/group/topic/506062472/?_spm_id=...`，正文可读并读到 **38 条回复**（此前同一裸链接为 denied/0）。回执 `douban-group-result.json` SHA-256 `a741ee49b29654177b2ec24fa9218aa084f61d1dbc7d42a2faf5af2434e48263`；explore 页 SHA-256 `91c924baed84aebe49b4d27777508ed220101fd9c7b9f6c1ad14ce16777bb670`；话题页 SHA-256 `c444ab8ac54ba756385b23994d9ee902764fd081ada90949a506c580d01f9de3`。

这只是可公开发现的话题的入口修正，不代表私密小组、隐藏回复或完整树可读；结果仍 `complete=false`。原始回执在 `assets/live-receipts-1.6.90/douban-resolve/`。
