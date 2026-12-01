# 1.5.95 匿名边界：抖音 reply 端点与浏览器桥网络证据

2026-11-19 在公开视频 `7387714210857372940` 上复核。所有请求都发生在匿名、临时的浏览器上下文；站点自行签发的访客参数只在内存使用，证据文件只保留参数名、状态码和计数，不保留 Cookie 值、令牌值或完整 URL。

## 已确认可读与不可读

- 根评论接口 `/aweme/v1/web/comment/list/` 实测 HTTP 200、`status_code=0`，单次返回 20 条真实根评论；根评论有 `reply_comment_total` 提示。
- reply 接口 `/aweme/v1/web/comment/list/reply/` 在 `www.douyin.com` 与 `www-hj.douyin.com` 两个主机上分别测试；最小参数集合、完整站点参数集合、仅 `item_id` 与同时带 `aweme_id`/`item_id` 等变体，全部返回 HTTP 200、0 字节、0 条评论。
- 旧公开爬虫源码把 reply 签名写为 `[0,1,8]`，主评写为 `[0,1,14]`。用页面内真实 User-Agent、实际窗口环境以及两种签名标志重新计算 `a_bogus` 后，reply 仍为空，排除仅因签名标志不同造成的失败。
- 页面真实按钮 `.comment-reply-expand-btn` 的文本为“展开5条回复”等。CDP 抓包显示点击后发生的是根评论分页 `cursor=5/10,count=5`，没有 reply 请求；SSR、全局 JSON 和 performance resource 中也没有 reply 正文。
- 页面加载的 152 个脚本中未检出 `comment/list/reply` 字面路由；第三方旧源码中的路由不能代表当前站点仍在启用。

## 证据

- `work/social-platform-audit-20261119/dy-sign-probe-02/probe4-result.json`：主评 200/20 条，reply 三种参数变体 200/0 字节。
- `probe10-result.json`：完整站点参数重签后主评 200/5 条，reply 仍无数据。
- `probe20-result.json`：双主机、双评论 ID、完整站点参数和页面内 fetch，全部 200/0 字节。
- `probe21-result.json`：最小参数与仅 `item_id` 参数、两种签名标志，全部 200/0 字节。
- `probe12-result.json`、`probe18.mjs`、`probe19.mjs`、`probe23.mjs`：点击前后网络差异与真实根评论分页参数；无 reply 请求。
- REA `ev_8e31b2cf2b82dd86127c3ab10462eb90798bd3c6aef77dd8b6ce04bf6a6e2961`：无点击的页面加载场景，确认网络事件可采集；因事件预算，部分 transaction metadata 明确省略，不能据此声称采集完整。
- REA `ev_723890c8286f1e1b6342a26b7533add1e23586bd5dd874f55b4ac754f0ba02fc`：旧 locator 命中多个按钮导致 strict mode violation，是定位器问题，不是后端故障。

## 结论

当前匿名、无登录、无 Cookie、无验证码绕过的路线只能取得有界根评论和主评内嵌的少量子回复；独立 reply 树没有可复现的匿名窗口。结果是 `complete=false`，平台提示的回复数只作覆盖线索。不把空 200 写成成功，也不因为第三方旧源码存在端点就声称当前服务可用。

`assets/browser-bridge/pw.mjs` 新增 `captureNetwork.metadata_only` 与 `captureNetwork.requests`：只保留 URL、状态码和请求方法，供此类接口边界诊断使用；不读取请求/响应正文、Cookie 值或认证头。
