# 1.5.12 平台缺口复核与突破

本页记录 2026-11-17 对 12 个社交平台表格的逐行复核。所有路线匿名、只读；不读取用户 Cookie、登录态、令牌或浏览器 profile，不绕验证码，不轮换身份。所有评论结果 `complete=false`；平台显示的总数只是线索。

## 本轮新增实测突破

1. **Reddit 完整公开评论树**：`research_reddit_archive.py` 读取 Arctic Shift 匿名公开归档接口 `/api/comments/tree?link_id=t3_<id>&limit=500`，保留原始响应与 SHA-256，扁平化嵌套回复。测试帖取得 16 根评论、42 条评论、最大深度 6。`research_reddit_read.py` 将该路线接入统一读取链：直接 `.json` 失败后读取归档树，同时保留 Agent Reach 正文回退。归档可能滞后于线上，不声称实时完整树。
2. **B站根评论从 3 条扩到 99 条**：旧 `/x/v2/reply` 在该视频只返回 3 条热评。新增 `research_bilibili_wbi_comments.py` 从公开 `/x/web-interface/nav` 获取 WBI  img/sub key，按站内签名算法请求 `/x/v2/reply/wbi/main`，沿 `pagination_reply.next_offset` 翻页。5 页实测 99 条根评论，提示总数 359/370。WBI key 是公开页面元数据，无登录。
3. **Facebook 从公开搜索预览扩到正文、反应和评论**：将上游 0.3.0 `fb` 单向二进制（zip SHA-256 `15cf9ffc92aeef25e64425905b7181ff2e651a0e2b8cf5fa079ad29aa11d10df`，与官方 checksums.txt 一致）封装为 `assets/facebook-cli/fb.exe`，`research_facebook_cli.py` 固定 `--tier 0 --no-cache --retries 0`，使用每次运行独立的 data-dir。NASA 公开帖实测 10 条顶层评论、7 类完整反应（Like 13011 等）、正文与 686 条评论总数线索。完整嵌套回复体仍需登录。
4. **TikTok 从当前受阻恢复为部分可用**：显式代理出口下 Tikwm 镜像 `https://www.tikwm.com/api/comment/list` 取得 59 条真实评论，`https://www.tikwm.com/api/comment/reply` 取得 10 条回复（测试帖 2957 条评论提示）。适配器记录原生接口失败与镜像成功两条回执；镜像回复端点需 `video_id` 与 `comment_id`。
5. **YouTube 评论预算扩到实际完整分区**：`research_video_ytdlp.py --mode comments --comment-limit 200 --comment-parent-limit 20 --comment-reply-limit 100 --comment-replies-per-thread 5 --comment-reply-depth 3` 在阅读视频上取得 27/27 条评论（20 根 + 7 回复），不再只有 8 条样本。不同视频仍按实际总数与返回窗口判断。
6. **微博匿名评论窗口大幅扩大**：`research_weibo_comments.py --pages 5 --legacy-pages 2 --ajax-pages 20 --flow both --include-replies` 实测 677 根评论、79 条回复，35 个 PC AJAX 页成功；更深层仍返回 `NEED_LOGIN`。
7. **Tumblr 裸短链可解析**：新增 `research_tumblr_resolve.py`。先以 post id 与可选关键词查公开 Tumblr 搜索索引，匹配 `<blog>/<post_id>` 规范 URL，再调用现有 SSR 正文适配器。实测 `/post/712667645961469952` 解析到 `xinguozhi` 并读到正文；裸链自身仍可能触发真人验证。
8. **X 中文搜索本轮成功**：`research_x_public.py --mode search --query 人工智能` 返回 20 条真实结果。此前某次查询 404 只记为 FxTwitter 索引未收录并建议公开索引回退，不代表中文搜索整体不可用。关注流和受保护推文仍需登录。
9. **抖音主评论窗口参数化**：`research_douyin_comments.py --count 50` 已支持；同一测试帖仍只返回 5 条（总数提示 6），新增内嵌子回复路线保持可用。没有伪造缺失的第 6 条。

## 逐行状态

| 平台 | 本轮状态 | 已验证覆盖 | 仍存边界 |
| --- | --- | --- | --- |
| 抖音 | 部分可用 | 5 主评论、1 条内嵌子回复，视频本体可下载 | 总数提示 6，第 6 条未公开返回；深层子回复未全量 |
| 小红书 | 部分可用 | 公开页 10 主评论；匿名 API 结构已逆向 | 子回复 API 在本机直连与代理出口均触发 `300012 IP at risk`，不绕验 |
| 贴吧 | 部分可用 | aiotieba 公开主题与有界楼中楼 | 独立浏览器可能遇百度验证码；完整楼层不保证 |
| B站 | 可用、扩大有界 | WBI 5 页 99 根评论；子回复分页 15 条 | 提示总数 359 以上，未声明完整树；412 仍记录 |
| 微博 | 部分可用、大幅扩大 | 677 根评论、79 回复、35 AJAX 页 | 13646 提示总数与更深层要求登录 |
| X | 部分可用 | 中文搜索 20 条；英文搜索、时间线、conversation 可用 | 关注流与受保护推文需登录；索引未命中是查询边界 |
| YouTube | 可用 | 27/27 条评论（本视频完整分区） | 其他视频仍按预算与平台返回判断 |
| TikTok | 部分可用 | Tikwm 镜像 59 评论、10 回复 | 原生出口仍可能 INVALID_UPSTREAM_RESPONSE；地区与反自动化限制依赖出口 |
| Tumblr | 部分可用 | 裸链经公开索引解析后 SSR 正文可读 | 裸链可能真人验证；私密博客与完整 notes 树不可得 |
| Instagram | 部分可用 | embed 元数据、公开索引帖文可见 | 匿名评论接口 `status=fail`/GraphQL `1675002`；完整回复树需授权服务 |
| Facebook | 可用、扩大有界 | 帖子正文、7 类反应、10 顶层评论 | 686 提示总数与嵌套回复体未全量 |
| Reddit | 可用、扩大有界 | Arctic Shift 42 条/6 层评论树 + 正文回退 | 归档快照可能滞后；完整实时树不声称 |

## 证据

工作目录：`work/social-platform-audit-20261117/`。

- `retries/reddit-arctic-shift-live/reddit-archive-result.json`
- `retries/bilibili-wbi-live/bilibili-wbi-result.json`
- `retries/facebook-adapter-live/facebook-cli-result.json`
- `retries/tiktok-replies-live/tiktok-comments-result.json`
- `retries/youtube-deep-live/LF9sd-2jCoY.info.json`
- `retries/weibo-max-live/weibo-comments-result.json`
- `retries/tumblr-resolver-live2/tumblr-resolve-result.json`
- `retries/x-chinese-live/x-public-result.json`
- `retries/douyin-count50-live/douyin-comments-result.json`

## 依赖封装

- `scripts/research_reddit_archive.py`、`research_bilibili_wbi_comments.py`、`research_facebook_cli.py`、`research_tumblr_resolve.py`
- `assets/facebook-cli/fb.exe`、`LICENSE`、`README.md`（上游 0.3.0，校验和已核对）
- 现有 `research_tiktok_comments.py`、`research_video_ytdlp.py`、`research_weibo_comments.py`、`research_x_public.py`、`research_douyin_comments.py` 已更新
- 离线测试随包发布；全量 157 tests 通过
