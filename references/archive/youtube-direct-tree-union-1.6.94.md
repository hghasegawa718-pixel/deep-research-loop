# 1.6.94 YouTube 直连树并入并集器

`research_youtube_comment_union.py` 新增 `--direct-tree`，把 `research_youtube_invidious_direct_tree.py` 的回执按评论 ID 并入，并使用独立来源标签 `invidious_direct_tree` 与独立计数。跨视频回执仍由 `video_id_mismatch` 拒绝，结果仍 `complete=false`。

## 线上并集

同题 `dQw4w9WgXcQ`，输入为公开的 yt-dlp 回执、Innertube 回执、Jina 包装树回执和 1.6.93 直连树回执：

- ytdlp 5 行、Innertube 29 行、Jina 树 541 行、直连树 724 行。
- 并集 901 个唯一评论，590 条父子边；其中 356 个评论只来自直连树。
- 来源标签同时包含 `yt_dlp`、`innertube`、`invidious_tree`、`invidious_direct_tree`，每个节点保留来源。
- 回执：`work/evidence/yt-union-direct-1694/youtube-comment-union-result.json`，SHA-256 `3c75c96412120136854625065abd61e91f85f5c63e045b38d65168adb037be94`。

直连树把 Jina 树没能覆盖的评论带进并集，说明它是独立窗口而不是重复读数。两条树路线都受公共实例窗口和预算约束，平台提示数只作线索。这仍不是全量树。

## 约束

并集器只读本地公开回执，不重新请求平台，不读取 Cookie、令牌或浏览器 profile，不把来源标签当作覆盖率证明。计数线索来自所选 Innertube 回执，跨采集器的 hint 不可直接相除，因此本次 `coverage_hint=null`。
