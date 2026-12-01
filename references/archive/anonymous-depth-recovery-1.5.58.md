# 2026-11-18 匿名评论树突破与边界复核（1.5.58）

约束：匿名、公开、无需人工操作；不读用户 Cookie/令牌/profile，不绕验证码或风控。

## YouTube：接近完整的匿名评论树

`research_youtube_comments_api.py` 从正常 watch 页提取公开 web key 和匿名 visitor id，再沿 `youtubei/v1/next` 的 continuation 翻 top/new 两种排序和回复线程。此前默认 `--pages 80` 只得到 431 条；将默认值提高到 `--pages 400`、`--max-reply-threads 500` 后，视频 `LF9sd-2jCoY` 实测：

- 179 页、0 次传输重试。
- 803 条唯一评论 = 688 根 + 115 回复；平台提示 804 条。
- 与 yt-dlp、Adlicio 结果并集为 903 个 ID，但其中包括第三方服务的合成 ID 与当前提示之外的评论，因此覆盖声明只采用 Innertube 的 803 条。

这仍标 `complete=false`：差 1 条提示数，且隐藏/删除评论无法匿名区分。命令示例：

```text
python scripts/research_youtube_comments_api.py --video-id LF9sd-2jCoY --output-dir writer/youtube-full --proxy http://127.0.0.1:7890 --sort both --pages 400 --max-comments 10000 --max-reply-threads 500 --reply-pages 20 --timeout 45 --retries 2
```

## Instagram 桌面页（阴性）

桌面 HTML 539358 字节、33 个 `data-sjs` JSON 载荷全部可解析，没有评论节点、`end_cursor` 或 Polaris 媒体字段；`comments`、`comment_count` 等标记在原始 HTML 中均为 0。LurkAPI 的“免费试用”入口要求 Cloudflare Turnstile，按红线不使用。

## Reddit 直连与 RSS（阴性）

匿名浏览器访问 old/www Reddit 的帖子页与 `.json` 得到 403 网络安全页；RSS 路径分别 404、429 或返回无 `<entry>` 的站点外壳；Arctic Shift 把 limit 提到 25000 后这帖仍只有 16 个节点。Reddit 继续只用已封装的归档与公开正文路线。

证据：`work/social-platform-audit-20261118/youtube-full-tree-1558.json`、`ig-desktop-sjs-1558.json`、`reddit-anonymous-block-1558.json`。
