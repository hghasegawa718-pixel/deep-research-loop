# Instagram 公开评论的匿名第三方阅读器路线（1.6.134）

## 实际可用路线

- 公开工具页：<https://tryadlicio.com/tools/instagram-comment-viewer>。页面自带同一公开端点的调用逻辑：`POST /api/tools/instagram-comment-viewer`，JSON 体只有 `{"url": "<公开帖子URL>"}`（可选 `find`、`refresh`）。
- 在不登录、不读取 Cookie/令牌、不使用浏览器 profile 的全新匿名浏览器上下文中，页面自己发出的 `fetch` 取得 HTTP 200：`ok=true`，`result.comments` 21 条，其中 7 条 `isReply=true`，`totalComments=590`，`cached=true`。原始响应 45fd381c… SHA-256 `45fd381cd19ca309504f12573114534ca353146c9797e77c71e665e1bab76b6a`，完整正文在 `assets/live-receipts-1.6.134/ig-adlicio/api-response.json`，归一化结果在同目录 `instagram-adlicio-result.json`。
- 直接脱离页面用普通 HTTP 客户端 POST 同一端点返回 403 `Open the tool page to run it.`；这条边界回执保存在同目录 `direct-post-boundary.json`。适配器因此使用页面自身的普通匿名会话完成请求，不导出或保存任何认证状态。
- 插件适配器：`scripts/research_instagram_adlicio.py --url <公开帖子URL> --output-dir <目录>`。只做一次页面加载和一次端点请求，没有自动重试、登录、令牌读取或身份验证绕过。

## 边界

- 21 条是第三方公开阅读器的有界样本，提示 590 只作覆盖线索，`complete=false`。
- `isReply` 是阅读器标签，未提供经服务端验证的父子 ID，不声称完整回复树。
- 页面导航偶发 `net::ERR_TIMED_OUT` 或 `page.goto` 超时；这只说明当前出口和时刻的网络状态，适配器保存失败状态而不重放，也不把它写成平台永久不可用。
