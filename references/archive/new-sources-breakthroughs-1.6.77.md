# 1.6.77 最终审计：封装 socialfetch 匿名多平台读取器

## 新工具与依据

联网搜索确认 `EdgeAIG/socialfetch` 是一个 MIT 许可、Python 标准库单文件、明确宣称 "free, no-auth, no-account" 的公开数据读取器，覆盖 X（FixTweet/vxTwitter）、Reddit 公开 JSON、Instagram 匿名 mobile-feed、YouTube（yt-dlp）、Telegram 公开预览、Facebook oEmbed、Bluesky、Mastodon、Lemmy、Hacker News、LinkedIn 和任意 RSS。上游 README 与 MIT LICENSE 已随包保存于 `assets/socialfetch-upstream/`，CLI SHA-256 写入每个回执。

## 实测

- `socialfetch x post https://x.com/jack/status/20`：HTTP 200，读到作者 jack、正文 "just setting up my twttr"、2006-03-21 时间和点赞数 324800；经新适配器 `research_socialfetch.py` 复测 status=ok。
- `socialfetch ig user nasa --limit 3`：在当前出口返回 "could not load @nasa (rate-limited, private, or blocked)"，如实记为失败，不重试、不换身份。
- `status` 全量探测因部分 provider 超时未完成，主动中断；不把它写成成功。

## 边界与范围

socialfetch 本身不是表中 23 项的新突破：X 的 FxTwitter 和 YouTube 的 yt-dlp 已在插件内，IG 在本轮出口受阻，Reddit 官方 JSON 仍被网络安全拦截。它补上的是此前未覆盖的平台（Telegram、Bluesky、Mastodon、Lemmy、HN、LinkedIn）和一个 MIT 许可的匿名通用入口。所有结果仍是 `complete=false` 的有界样本；不读 Cookie、令牌、账号、浏览器 profile，不绕验证码，不轮换身份。

## 代码与验收

新增 `scripts/research_socialfetch.py` 与 2 项离线测试；AWR 新增 `socialfetch` channel。原始 X 回执见 `assets/live-receipts-1.6.77/socialfetch_x/`。
