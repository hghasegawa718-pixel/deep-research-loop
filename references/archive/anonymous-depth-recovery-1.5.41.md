# 1.5.41 X 匿名回复游标与公开搜索

anonTweet 公开实例的 BFF 暴露 `/api/tweet/replies/{id}`、`/api/tweet/search`、`/api/tweet/list/{id}` 与 `/api/ig/get/{shortcode}`，无需登录或账号。新增 `scripts/research_anon_tweet.py` 直接调用这些公开端点，沿服务端 `nextCursor` 有界翻页，按推文 ID 去重，并分别记录每页行数、新增数与下一游标。

线上实测（2026-11-18，经本机代理）：

- 帖子 `2032649981690261684`：5 页读到 **150 条唯一回复**，仍有下一游标。此前 X 公开 conversation 路线只读到十余条回复，匿名覆盖明显提升。
- 搜索 `AI safety`：两页 40 条真实公开推文，仍有下一游标。
- 公开实例的 `/api/user/timeline/{username}` 返回 `Not enabled`（实例默认关闭，需自行部署并配置 Key），适配器如实保存服务错误，不伪称时间线可用。
- List 端点在该示例列表返回空数组，同样记为无结果；Instagram 单帖端点可读正文与媒体元数据，评论仍不在范围内。

本路线仍是有界第三方公开窗口，不读用户 Cookie、登录态、令牌或浏览器 profile，不绕验证码，`complete=false`。服务方可能限流或下线，每次回执保留真实状态。
