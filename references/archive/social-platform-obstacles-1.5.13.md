# 1.5.13 平台缺口续攻与实测边界

本页继续逐行核对用户表格的 12 个平台。所有路线匿名只读，不读取用户 Cookie、令牌、登录态或浏览器 profile，不绕验证码，不轮换身份。评论结果一律 `complete=false`；平台提示总数只作为线索。

## 本轮新增实测

1. **TikTok 回复可分页**：`research_tiktok_comments.py` 新增 `--reply-pages`，对 Tikwm 公共镜像的 `/api/comment/reply` 按 cursor 与 hasMore 翻页。实测 `retries/tiktok-reply-pages-live/tiktok-comments-result.json`：`status=ok`，59 条主评论、10 条回复，提示总数 2957；两个回复根的 total_hint 为 9 和 1，分别取到 9 条和 1 条。原生 TikTok 评论接口在该出口仍返回 `INVALID_UPSTREAM_RESPONSE`。脚本单元测试 3 项通过。
2. **B站 WBI 根评论扩大到 178 条**：`research_bilibili_wbi_comments.py --pages 20 --page-size 20 --timeout 30` 对 av117629809328977 读到 10 页、178 根评论、`is_end=true`，回执 `retries/bilibili-wbi-full-live/bilibili-wbi-result.json`。`--page-size 49` 也得到 178 条、7 页结束（`retries/bilibili-wbi-ps49-live/...`）。接口提示总数 374，与已返回根评论数不同，完整树仍不声称；站内搜索偶发 412 单独登记。
3. **Tumblr notes / replies 接口结构证据**：REA 浏览器场景捕获到公开 `api/v2/blog/<blog>/post/<id>/replies?mode=replies&sort=best`。页面内调用写法是 `window.tumblr.apiFetch('/v2/blog/<blog>/post/<id>/replies?mode=replies&sort=best')`，路径前不能再加 `/api`。多个帖子 HTTP 200，`response.totalNotes` 有值，但 `response.totalReplies=0` 且 `response.timeline.elements=[]`；`/notes`、`/conversation` 返回 404。证据 ID `ev_7a0893fadb923596b5ba3271221729f03b42fb27e87da384bfc87cb07385858f`，文件见 `retries/tumblr-notes-network-output2.json`、`retries/tumblr-apifetch-task2.json`、`retries/tumblr-apifetch-output3.json`、`retries/tumblr-endpoints-task.json`。不能用空 elements 伪造 notes 列表。
4. **Facebook CLI 的 continuation 边界**：官方文档核对确认 `fb post <permalink>` 单次已含正文、media、七类反应、第一页评论与 `comments_cursor`；继续 cursor 需要 session/cookie，按用户约束不读取，所以不实现续页。`fb comments -n 3` 明示 “3 of 532 shown”，JSON 的 `missed` 字段表示遗漏；回复有 parent id，可重建局部结构，完整嵌套回复体仍不声称。
5. **候选全部测试**：`python -m unittest discover -s work/social-v130/skill/tests -p "test_*.py" -q` 为 `Ran 158 tests ... OK`。其中的 ResourceWarning 与 fixture 预期 stderr 不影响结果。

## 逐行状态

| 平台 | 续攻后状态 | 已验证覆盖 | 仍有边界 |
| --- | --- | --- | --- |
| 抖音 | 可用、有界 | 主评论 5 条、提示 6；视频可下载；1 条内嵌子回复 | 第 6 条与深层子回复匿名接口未返回 |
| 小红书 | 部分可用 | 公开页 10 主评论；原生 API 结构已由 REA/mitmproxy/APIReGen 定位 | 出口 IP 风险 300012、验证码；不绕验 |
| 贴吧 | 部分可用 | aiotieba 公开主题与有界楼中楼 | 独立浏览器可能遇百度验证码 |
| B站 | 可用、扩大有界 | WBI 178 根评论，`is_end=true`；子回复分页可用 | 提示 374，完整树不声称；站内搜索 412 偶发 |
| 微博 | 部分可用 | 677 根、79 回复、35 AJAX 页 | 提示 13646；更深层 NEED_LOGIN |
| X | 部分可用 | 搜索 20 条、时间线 19 条、conversation 15 条 | 关注流、受保护推文需登录；中文 FxTwitter 索引未命中时走公开索引回退 |
| YouTube | 可用、有界 | 测试视频 27/27；其他按预算 | 评论接口不是全量保证 |
| TikTok | 部分可用 | 镜像 59 主评、10 回复，回复按 cursor 分页实测 | 原生接口 INVALID_UPSTREAM_RESPONSE；出口地区波动 |
| Tumblr | 部分可用 | SSR 正文、标签、指标；notes 接口结构已捕获 | 裸 `/post/<id>` 真人验证；notes elements 空，回复树不可得 |
| Instagram | 部分可用 | embed 元数据、公开索引帖文 | 匿名评论 status=fail / GraphQL 1675002；yt-dlp 本轮元数据失败 |
| Facebook | 部分可用 | tier 0 正文、7 类反应、10 评论 | continuation 需 session，按约束不使用；完整回复树不可得 |
| Reddit | 部分可用 | 归档树 42 条、深度 6；公开网页正文回退 | 直接 `.json` 本轮 URLError；归档快照可能滞后 |

## 依赖封装

- `scripts/research_tiktok_comments.py`（含 reply 分页）
- 现有 `research_bilibili_wbi_comments.py`、`research_reddit_archive.py`、`research_facebook_cli.py`、`assets/facebook-cli/fb.exe` 继续随包发布
- REA / mitmproxy / APIReGen 只作为本机调查证据，不把宿主登录态或 Cookie 打进包
