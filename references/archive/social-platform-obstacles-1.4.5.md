# 社交平台障碍与实测突破（1.4.5）

本轮在显式代理出口（本机 127.0.0.1:7890，当前出口 JP/US）下，针对上一轮遗留的
TikTok、小红书、Instagram 三条障碍逐一重试并固化修复。三条均已取得可复核的正文读取，
但仍按实测边界登记，不把发现端点说成全文覆盖。

## TikTok：地区阻断解除 + yt-dlp 元数据突破

上一轮的印度出口地区封禁已随代理出口变化而消失。当前浏览器直接打开视频页仍显示登录墙，
但 yt-dlp 走显式代理后能稳定读取完整公开元数据：标题、描述、上传者、频道、上传日期、
时长、播放/点赞/评论/转发/收藏数、缩略图。实测帖子
`@tiktok/video/6718335390845095173` 返回标题、描述、160200 播放、35200 赞、5478 评论。

- 路线：`research_video_ytdlp.py --url <tiktok> --mode metadata --proxy http://host:port`
- 回执：`work/social-v130/deep-reverse-142/live-v145/tiktok-metadata/`
- 1.4.5 修复：`--platform` 开放 tiktok；metadata 模式不再用时长过滤和 `--no-playlist`
  误伤；yt-dlp 输出的 cookies/signature/token 字段递归过滤为 `[redacted]`。
- 剩余限制：浏览器可见文字仍是登录墙；完整评论树不在 yt-dlp 元数据内，需单独评论接口。

## 小红书：xsec_token 保留 + 笔记正文/评论读取

上一轮的 `error_code=300012 IP at risk` 已消失。根因有两点：
1. 笔记详情页需要 feed/share 链接里的 `xsec_token`，缺少时跳 300031「当前笔记暂时无法浏览」；
2. `research_public_browser.py` 的 URL 清理过去剥掉了所有查询参数，把 token 一起删掉。

修复后 `canonical_url` 对 xiaohongshu 保留 `xsec_token` 与 `xsec_source`（公开分享参数，
不是登录凭证）。新增 `research_xhs_notes.py`：先从公开 feed 页提取带 token 的真实笔记链接，
再逐篇读取正文和可见评论。端到端实测发现 3 篇、读完 3 篇，包含正文、作者、评论样本
（如「在国外被中国男演员救了一命」全文 + 4219 条评论中的可见部分 + 多条回复）。

- 路线：`research_xhs_notes.py --proxy http://host:port --limit N`
- 回执：`work/social-v130/deep-reverse-142/live-v145/xhs-notes-e2e/`、`xhs-note/`
- 剩余限制：评论是可见样本，非完整回复树；「登录查看全部评论」后的内容不读；不做登录。

## Instagram：yt-dlp 轮播元数据突破

上一轮用构造 ID 得到的「链接损坏」不是有效结论。改用真实公开帖子 ID 后，yt-dlp 走代理
能读取完整正文（carousel 顶层 playlist info）：NatGeo 关于 2025-07-01 星际天体的帖子，
正文 620 字符，作者、133460 赞、1121 评论。oEmbed 与主页 HTML 本身不返回正文，
突破来自 yt-dlp 的公开 extractor。

- 路线：`research_video_ytdlp.py --url <instagram /p/ 或 /reel/> --mode metadata --proxy ...`
- 回执：`work/social-v130/deep-reverse-142/live-v145/ig-metadata3/`
- 1.4.5 修复：`--platform` 开放 instagram；新增 `/p|/reel|/tv/<id>` URL 规范化；
  metadata 模式保留轮播 playlist 与顶层 info（正文所在），并对有正文的轮播清除误报失败码；
  敏感字段过滤经实测无 cookies/signature/token 泄漏。
- 剩余限制：帖子搜索仍不支持（仅 URL 直读）；评论需单独接口；Web 壳页本身无正文。

## 未变障碍（分开登记）

- X/Reddit 完整回复树：公开 v2/JSON 有界，未声称完整。
- 微博部分评论访客验证、Tumblr HTML 真人验证：正文分别由公开评论接口和第一方 RSS 覆盖，
  HTML 挑战本身不绕过。
- 各平台登录态内容：一律不读 Cookie、token，不代替用户正常登录。

## 证据边界

本轮三条突破基于当前代理出口的真实线上读取， evidenced by 回执目录内 JSON（含 URL、
状态、字符数、SHA-256、命令与代理记录）。REA / mitmproxy / APIReGen 在本机浏览器场景存在
代理环境变量不继承的限制：REA 浏览器仍直连并超时，不能据此宣称 REA 能力失败，也不虚构
证据 ID。需要强场景证据时应把浏览器显式配置为同一代理再采集。
