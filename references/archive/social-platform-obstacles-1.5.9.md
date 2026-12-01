# 1.5.9 抖音视频本体突破

yt-dlp 的抖音 extractor 在 detail API 返回 403 时报 “Fresh cookies needed”。但这不是获取视频本体的唯一路线：临时 CloakBrowser 打开视频页后，`<video>` / `<source>` 会包含站点签名的 mp4 URL。新增 `scripts/research_douyin_video.py` 抓取该 URL，选择 `br` 最高的源，用 `Referer: https://www.douyin.com/` 加代理直接下载，带 `--max-bytes` 硬上限。

实测视频 `7687930761748197706`：下载 1,252,115 字节，ffprobe 识别为 `mov,mp4,m4a,3gp,3g2,mj2`，时长 31.598 秒；结果是真实视频文件，不是页面文案。浏览器上下文是临时的，不读用户 Cookie、登录态或 profile。

评论区仍是登录边界：页面显示“登录后即可参与互动讨论 / 请先登录后发表评论”，没有评论列表请求，适配器如实记 `comments.login_required=true` 且不伪造评论。授权 Apify Actor 仍是用户配置后的备用路线。
