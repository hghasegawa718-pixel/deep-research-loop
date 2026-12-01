# 匿名深度恢复补充记录（1.5.43）

本页只记录本轮新增的、可复核的匿名路线。所有结果 `complete=false`；平台提示总数只作为线索。没有读取用户 Cookie、登录态、令牌或浏览器 profile，也没有绕验证码或轮换身份。

## 微博：PC AJAX 根评论回复展开

`research_weibo_comments.py --ajax-reply-roots N` 在已有匿访客会话里对每个有回复的根评论请求：

`https://weibo.com/ajax/statuses/buildComments?id=<root_id>&is_mix=1&fetch_level=1&count=20&flow=0&max_id=0`

返回的第一页最多 20 条回复，与移动版 `hotFlowChild` 的 10 条窗口按评论 ID 去重合并。继续传 `max_id` 在本轮实测返回空批次，不能声称全树。

线上回执 `work/social-platform-audit-20261118/weibo-ajax-replies-1543/weibo-comments-result.json`：主评 40、内嵌回复 24、移动子评 30、AJAX 回复新增 37；5 个根分别提示 70/40/23/14/14 条回复。总数提示 13646，匿名公开窗口仍未到顶。

## YouTube：回复 continuation + 多来源合稿

`research_youtube_comments_api.py` 的 Innertube 回复 continuation 在新加坡出口下实测读到 30 条真实回复（此前一次运行只有根评论）。`research_youtube_comment_union.py` 现在可重复传 `--extra-innertube-result` 和 `--adlicio-result`，按评论 ID 去重，Adlicio 没有 ID 的评论用正文和作者生成稳定合成键。

线上回执 `youtube-union-live-1543`：yt-dlp 733 行、两次 Innertube 1138 行、Adlicio 100 行，合并后 876 个唯一评论；视频提示 804。提示数小于唯一数说明提示不是完整树证明，不把比值当作覆盖率。

## Reddit：Adlicio 匿名评论搜索

`research_adlicio_reddit_search.py` 直接 POST `https://tryadlicio.com/api/tools/reddit-comment-search`，字段 `keyword` 必填，`scope` 为 `all|subreddit|user|post`（非 `all` 还需 `target`）。本轮在该网络先得到 `scope=all` 200（AI safety，含匹配评论）与 `scope=subreddit` 200（ArtificialInteligence，200 条匹配），随后触发公开服务的 `adlicio_rate_limited`，`retryAfterMs` 约 2.77e6；适配器如实保存 429 与等待提示，不自动重试、不换身份。

`reddit-viewer` 仍是按帖子读评论的主路线；搜索适配器只是公开索引补样本，不代表完整回复树。

## 复核后的边界

微博剩余主评和更深层回复、Instagram 原生会话与完整树、X 关注流和受保护推文、小红书原生 API 和深层回复、TikTok 地区出口、抖音子回复、贴吧验证码、B站剩余 2 节点、Tumblr 裸短链验证、Facebook 反应与回复树、Reddit 完整树都仍有匿名边界。本轮新增能力缩小了微博回复、YouTube 评论合并和 Reddit 搜索样本缺口，没有消除这些边界。
