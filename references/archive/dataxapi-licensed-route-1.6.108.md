# DataXAPI 授权数据服务路线（1.6.108）

匿名路线到顶的评论/回复树，有一批存在明确的按次付费数据服务端点。这是**授权数据服务**，不是匿名突破：它不需要我们的登录态，但需要用户自己的 `DATAXAPI_API_KEY`，并按次计费。默认只做免费目录检索和请求规划，不调用收费接口。

## 线上目录证据

2026-11-20 通过免密接口取得原始回执，保存在 `assets/dataxapi-catalog-1.6.108/`：

- `capabilities.json`：revision `720fc3ea8dadb865`，237 个端点，SHA-256 `D3BEF4C4BABD6314DF3BA6D9DDD9CB65804385B0AD90564603E0CE1319938BFC`
- `contracts.json`：21 次免密 `catalog/search` 汇总出的 30 个端点参数合同，SHA-256 `093f3e0f80803d2b96e3509305b6cb7f2a1db735692aae382cead5b2856752ac`
- `probe-report.json`：23 次免密请求的状态、字节数与逐文件哈希；`key_used=false`、`paid_calls=0`
- 21 个查询的原始响应均为文件；其中点评、高德、京东、淘宝、豆瓣、QQ 频道、飞猪返回 0 个匹配

## 覆盖的缺口

| 缺口 | 端点 | 单次价格 |
| --- | --- | --- |
| 微信公众号文章评论/回复 | `wechat_mp.articles.comments.list`、`wechat_mp.comments.replies.list` | $0.02 |
| 微信视频号评论/回复 | `wechat_channels.videos.comments.list`、`wechat_channels.comments.replies.list` | $0.02 / $0.015 |
| 快手子回复 | `kuaishou.comments.replies.list` | $0.002 |
| 抖音子回复 | `douyin.comments.replies.list` | $0.002 |
| 知乎评论/回复 | `zhihu.answers.comments.list`、`zhihu.comments.replies.list` | $0.002 |
| 小红书评论/回复 | `xiaohongshu.notes.comments.list`、`xiaohongshu.comments.replies.list` | $0.02 |
| 微博评论/回复 | `weibo.posts.comments.list`、`weibo.comments.replies.list` | $0.002 |
| TikTok 评论/回复 | `tiktok.videos.comments.list`、`tiktok.comments.replies.list` | $0.002 |
| Instagram 评论/回复 | `instagram.posts.comments.list`、`instagram.comments.replies.list` | $0.002 |
| Facebook 帖子评论 | `facebook.posts.comments.list` | $0.002 |
| Reddit 帖子评论 | `reddit.posts.comments.list` | $0.002 |
| YouTube 评论/回复 | `youtube.videos.comments.list`、`youtube.comments.replies.list` | $0.002 |
| B站评论/回复 | `bilibili.videos.comments.list`、`bilibili.comments.replies.list` | $0.002 |
| X 公开搜索/主页帖子 | `x.posts.search`、`x.users.posts.list` | $0.002 |

`x_following_timeline` 明确标记为 `no_licensed_endpoint`：目录里没有“某账号关注流”这种需要本人登录态的端点，不能拿用户帖子列表冒充关注流。

未覆盖：贴吧、大众点评/美团、高德、京东评论/问大家/追评、淘宝评价、闲鱼聊天、豆瓣小组、QQ频道、飞猪、携程、马蜂窝。继续用匿名路线和接口级边界记录。

## 适配器

```text
python scripts/research_dataxapi.py --query "wechat article comments" --output-dir <目录>
python scripts/research_dataxapi.py --gap wechat_mp_comments --param "url=<完整文章链接>" --output-dir <目录>
```

默认输出 `dataxapi-plan.json`，含方法、路径、参数、`X-Max-Price` 上限、幂等键、目录哈希、`licensed_route=true`、`anonymous=false`、`complete=false`。缺参数时状态为 `incomplete`；免密目录没有参数合同的状态为 `needs_contract`，两者都不能发送。

只有用户自行设置 `DATAXAPI_API_KEY` 并显式加 `--send`，才会向 `https://api.dataxapi.com` 发出一次请求。密钥只从环境读取，不打印、不写入文件、不进入 URL；输出只保存公开响应、`meta.billing`、`request_id` 和来源标注。`402 insufficient_balance` 停止并展示服务的 `top_up_url`，不循环重试；`charged=null` 提示先用 `request_id` 查调用状态。每页是独立计费调用，适配器不自动翻页，也不把单页写成全量树。

线上规划回执：`assets/live-receipts-1.6.108/wechat-plan2/dataxapi-plan.json`，SHA-256 `DE6D690A12858028B0661DC59AE10E6B6E1BBC9451F6325451E16882B0C449D1`。无 Key 的 `--send` 实测返回 `DATAXAPI_API_KEY_not_configured`，`attempted=false`、`paid_calls=0`。

交付时保留来源句：`Data source: DataXAPI, fetched at <实际取数时间>`。


## 1.6.109 扩大免密目录搜索（2026-11-20）

另做 31 个关键词的免密 `catalog/search`，原始响应在 `assets/dataxapi-catalog-1.6.108/expand-*.json`，汇总见 `expand-report.json` 与 `expand-endpoints.json`（`key_used=false`、`paid_calls=0`）。扩大搜索命中 12 个端点，其中 7 个此前无合同、本轮并入 `contracts.json`（现 37 个合同）：

| 缺口 | 新端点 | 单次价格 |
| --- | --- | --- |
| 微信公众号文章正文/计数 | `wechat_mp.articles.get`、`wechat_mp.articles.metrics` | $0.02 |
| 微信搜一搜视频/视频号视频详情 | `wechat_channels.videos.search`、`wechat_channels.videos.get`、`wechat_channels.backup.videos.search` | $0.02 / $0.1 |
| 快手顶层评论 | `kuaishou.videos.comments.list` | $0.002 |
| LinkedIn 帖子搜索/详情 | `linkedin.posts.search`、`linkedin.posts.get` | $0.002 |

新增 gap 名：`wechat_mp_article`、`wechat_channels_search`、`kuaishou_comments`、`linkedin_posts`。这些仍是按次付费授权补全，`anonymous=false`、`complete=false`，需要用户自己的 Key。

扩大搜索再次确认 0 匹配：豆瓣小组、QQ频道、大众点评/美团、高德/百度地图、淘宝/京东评价与问大家、闲鱼聊天、飞猪/携程/马蜂窝、贴吧、X 关注流、Threads。这些平台没有可规划的授权端点，继续用匿名公开路线和接口级边界记录。

清除：1.6.108 包内 `wechat-nokey/` 旧回执含计数器修复前的 `key_used=true, paid_calls=1`，但无真实付费调用，已删除；正确回执为 `wechat-nokey3/`（`attempted=false`、`paid_calls=0`）。

本轮另实测（接口级边界，未封装新适配器）：知乎 `api/v4/comment_v5/.../root_comment` 在当前出口返回 403 `need_login`/`unhuman`，公开 HTML 也 403；搜狗微信搜索、豆瓣小组话题/探索页、QQ频道首页匿名返回 200，已有适配器覆盖。
