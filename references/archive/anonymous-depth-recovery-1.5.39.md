# 1.5.39 YouTube 匿名 Innertube 评论续读

新增 `scripts/research_youtube_comments_api.py`：从普通 watch 页读取公开 Web 客户端 key 与匿名 visitor id，生成官方评论 section continuation，直接调用 `youtubei/v1/next` 翻页。支持 `--sort top|new|both`、顶层游标续页、回复 continuation 队列与按 ID 去重；公开 API key/visitor id 只在内存，不写入回执，不读取用户 Cookie、登录态、浏览器 profile 或付费 key。网络波动按页记录并做有界只读重试。

新增 `scripts/research_youtube_comment_union.py`：按评论 ID 合并 yt-dlp 回执和 Innertube 回执，保留各自来源、输入 SHA-256 与覆盖线索。

线上实测（2026-11-18，视频 LF9sd-2jCoY，经本机 HTTP_PROXY/HTTPS_PROXY）：

- Innertube Newest 70 页预算实际读 36 页，688 个唯一根评论；平台提示 804。
- Top+Newest 双窗口带回复展开：486 个唯一评论（460 根 + 26 回复），说明回复 continuation 能读出真实子评论，但仍是有界窗口。
- yt-dlp 同题历史回执 733 个唯一评论；与 Innertube Newest 合并后 **775 个唯一评论**，覆盖率线索 0.9639，其中 Innertube 独有 42 个 ID。

这些结果高于单独 yt-dlp 的 733，但仍不等于平台提示的 804，更不是完整嵌套树。所有结果 `complete=false`，`comment_count_hint` 只作线索。