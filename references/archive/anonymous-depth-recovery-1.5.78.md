# 1.5.78 匿名路线复核：X guest 单帖与 Instagram 深评

## X TweetResultByRestId

- 本机代理下 `POST https://api.x.com/1.1/guest/activate.json` 返回匿名 guest token，令牌只在内存。
- 当前官方前端包发现 `TweetResultByRestId` 的三个查询 ID；`mBvBWlQTokiFzvsbpVLiKQ` 与 `T9pF_JQAreIoqn0HjHrUjg` 在补齐公开 Relay 功能变量后 HTTP 200。遗漏变量时接口明确返回 422 和变量名，不是登录拒绝。
- 线上测试帖 2122750124543926515（OpenAI 公开推文）读到 239 字正文、作者、ISO 时间、回复/转发/点赞/浏览数；回执在 `work/social-platform-audit-20261118/x-guest-tweet-live-1598/x-guest-result.json`。
- 当前 x-web 返回体把正文放在 `details.full_text`、时间放在 `details.created_at_ms`、互动数放在 `counts` 与 `views`；适配器兼容旧的 `legacy` 时间线形状。
- 负面结果保留：`SearchTimeline`、`SearchByRawQuery`、`TweetDetail` 使用当前查询 ID 和完整变量仍是 404 空正文；关注流与受保护推文不尝试登录绕过。必须用搜索时用已封装的 FxTwitter、公开索引、syndication 和 anonTweet 路线。
- 所有结果 `complete=false`；不保存 guest token、公开 bearer 值、用户 Cookie、登录态或浏览器 profile。

## Instagram IGWatcher 恢复

- 早期 403 是节流而非永久封锁。冷却后深跑 `work/social-platform-audit-20261118/igwatcher-recovered-1583/instagram-igwatcher-replies-result.json`：229 条主评论、19 条回复、`stop_reason=cursor_exhausted`、评论数提示 14725 只是线索。
- 站点公开的页面 token 与请求签名只在内存；回执记录 `credential_handling` 的否定事实，不写令牌值。没有登录、Cookie、浏览器 profile、验证码或 Turnstile 通过。
- 结果仍有界：`complete=false`，不代表全量回复树。

## 验证

- 新增 `tests/test_x_guest_tweet_mode_1593.py`，覆盖 Relay 变量、单帖回执、x-web 正文形状与无效 post id。
- 离线适配器和线上结果分别登记；不把 HTTP 200 或样本数写成完整性证明。
