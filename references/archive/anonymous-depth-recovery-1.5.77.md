# 1.5.77 匿名路线复核：X guest 公共时间线与 Reddit 排序并集

本轮继续坚持无需用户手动操作的匿名路线：不登录、不读取或导入用户 Cookie、不使用浏览器 profile、不绕验证码、不轮换身份。站点自铸的匿名访客令牌和公开前端 bearer 只在进程内存中存在，不写入回执、日志或插件包。

## X guest 公共时间线

此前只确认 `guest/activate.json` 可通过本机代理返回令牌，同时误以为登出资源里没有 `UserTweets`，因此把 guest GraphQL 记为死路。本轮直接以 X 公开前端 bearer + 内存 guest token 请求官方 GraphQL，得到两个可复现结果：

- `UserByScreenName`：HTTP 200，返回公开账号的 rest_id、简介、粉丝与发帖计数。
- `UserTweets`：HTTP 200，返回公开主页时间线、Bottom 游标和推文正文。用 `OpenAI` 实测 5 页读到 87 条唯一推文，用户 rest_id `4398626122`。

新增 `scripts/research_x_guest_gql.py`，默认只准备一次请求，实际读取使用 CLI；回执记录页码、新增去重数、游标摘要、用户摘要和工具哈希，不保存 guest token、公开 bearer 或其他认证头。`complete=false`。

负面结果同样保留：`SearchTimeline` 使用同一个 guest token 仍返回 404 空正文；当前登出入口包抓取 160 个资源后未见 `SearchTimeline` 或 `UserTweets` 操作名；一个公开 `TweetDetail` 查询哈希同样 404。它们不推翻已实测的公开主页时间线，但说明搜索、关注流和受保护推文仍在登录墙后。既有 FxTwitter、syndication、anonTweet 与 Nitter 路线继续保留。

证据：`work/social-platform-audit-20261118/x_guest_activate_probe.py`、`x-guest-gql-live-1579c/`、`x_guest_gql_probe.py`、`x_guest_gql_probe3.py`、`x_bundle_crawl.py`、`x_tweetdetail_queryid_probe.py`。

## Reddit 多公开排序并集

高评论帖 `1xtzyoo`（提示 9064）继续测试匿名 GraphQL 的 `PostComments` 公开排序：

- `NEW` 排序 80 页：2977 条唯一评论，3 个待处理游标。
- 既有 `CONFIDENCE` 350 页：7560 条唯一评论。
- 按评论 ID 合并：8331 条，其中 NEW 独有 771 条，交集 2206 条。

新增 `research_reddit_gql.py --sorts NEW,CONFIDENCE`，按给定顺序分别运行公开排序，再按评论 ID 合并；回执记录每次排序的页数、新增数和待处理游标。所有排序仍是独立的有界匿名窗口，并集也不得标记完整。证据：`reddit-gql-sort-new-80-1577/reddit-gql-result.json`、`reddit-gql-350-1575/reddit-gql-result.json`。

## 验收边界

DRL 1.5.77 共 290 项离线测试通过。线上 X 适配器安装前后均实际取得公开时间线；Reddit 并集由两份线上回执去重得到。没有把 guest token、用户状态或搜索 404 写成“已突破搜索/关注流”，也没有把新增样本误报为全量回复树。
