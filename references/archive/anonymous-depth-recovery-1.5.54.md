# 2026-11-18 X 访客 GraphQL 路线复核（1.5.54）

约束：匿名、公开、无需人工操作；不读取用户 Cookie/登录态/用户令牌，不绕验证码，不轮换身份。

## 实测

- 本机直连时 `x.com`、`api.x.com`、`api.twitter.com` DNS 解析失败；通过用户本地代理 `http://127.0.0.1:7890` 后，`POST /1.1/guest/activate.json` 返回 200 和 `guest_token`。站点公开的 Bearer 与访客 token 都不是用户凭据。
- 用公开源码中的 `SearchTimeline` 查询 ID（`Yw6L66Pw54NHKuq4Dp7b4Q`）带访客 token 请求 GraphQL，返回 **404、0 字节**。这证明此环境此路线不可用，不推断服务永久状态。
- 抓取 `entry-client-logged-out-Dwbylad1.js` 及其依赖，共 69 个 JS chunk，没有找到 `UserTweets` 操作；访客前端本身不暴露完整时间线查询。
- 让浏览器走同一本地代理打开 `https://x.com/NASA`，报 `net::ERR_HTTP_RESPONSE_CODE_FAILURE`，页面无法进入。

结论：X 原生搜索/首页时间线继续受登录边界限制；现有 `research_x_public.py`（FxTwitter 公开搜索/单帖/会话）、`research_x_syndication_timeline.py`（公开主页 SSR）和 `research_anon_tweet.py` 仍是可用匿名路线。

证据：`work/social-platform-audit-20261118/x-guest-route-1554.json`、`x-guest-browser-probe.json`、`probe_x_guest_route.py`。
