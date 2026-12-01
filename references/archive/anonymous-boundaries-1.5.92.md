# 1.5.92 新一轮匿名工具评估与 XHS 三重确认

## XHS 匿名天花板第三次独立确认

前两轮确认：页面签名函数 `_webmsxyw` 可见但捕获请求头 replay 返回 406；`research_xhs_browser.py` 的 `.show-more` DOM 点击只读内嵌回复。本轮改用真实输入事件复核：Playwright `mouse.wheel` 在 `.note-scroller` 上滚动 20 次，并对 `.show-more` 用 `mouse.click` 真实坐标点击 6 次。结果根评论恒为 10、内嵌回复恒为 10、可见提示仍为 `展开 2/7 条回复`，网络只出现首次 `comment/page` 200（10 条、`hasMore=true`、返回 cursor），没有任何后续分页请求。DOM 点击和真实鼠标事件都不能让匿名会话越过窗口，三层证据一致。

## 新候选工具全部有门槛，未纳入包

- Crawlora MCP（MIT，源码公开，`xiaohongshu_note_comments` 宣称 browser-minted 匿名签名分页）实际是本地 stdio 包装 `https://api.crawlora.net/api/v1`，必须 `CRAWLORA_API_KEY`；插件已有 `research_licensed_social.py` 覆盖此路线，无需重复打包。
- fetcher.sh（reddit/twitter.fetcher.sh，无账号、15 个 Reddit GET）实测无支付调用返回 402 `Payment Required`，文档明确 $0.002/次 USDC 或 Bearer 预付费；不属于无手动操作路线。
- Reddit 替代镜像：safereddit.com 返回 Anubis `Verifying your browser`，redlib.ducks.party 返回 JS 加载页，libreddit.privacydev.net 502，redlib.perennialte.ch 410。既有 Redlib 实例表仍是唯一可读首屏。
- anonTweet `GET /api/tweet/list/{id}` 对三个公开 List ID 都返回空数组；`user/timeline` 固定 429。已封装的 replies/search/status 路线不变。
- 所有导流到登录、验证码、付费或 API key 的候选都记为边界，未伪装成可匿名使用。

本轮未登录、未读 Cookie/令牌/profile，未绕验证码或地区封锁。所有样本仍 `complete=false`。