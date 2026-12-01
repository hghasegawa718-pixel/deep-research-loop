# TikTok 公开评论的匿名第三方阅读器路线（1.6.135）

## 实际可用路线

- 公开工具页：<https://tryadlicio.com/tools/tiktok-comment-viewer>。页面自身调用 `POST /api/tools/tiktok-comment-viewer`，JSON 体为 `{"url": "<公开视频URL>"}`。
- 全新匿名浏览器上下文中，页面自身 `fetch` 取得 HTTP 200：`ok=true`，视频 `7304809083817774382` 返回 483 条评论，`totalComments=3026`，`cached=true`。原始响应 SHA-256 `9edb72a5fb18062746f03b78ab616968b6f12f16108545cebaca3ba23a06e07b`，原件在 `assets/live-receipts-1.6.135/tt-adlicio/api-response.json`，归一化结果在同目录 `tiktok-adlicio-result.json`。
- 脱离页面直接 POST 同一端点返回 403 `Open the tool page to run it.`；原始字节在 `direct-post-boundary.bin`。适配器因此只通过页面自身的普通匿名会话请求，不读取或保存 Cookie、令牌或浏览器 profile。
- 插件适配器：`scripts/research_tiktok_adlicio.py --url <公开视频URL> --output-dir <目录>`。只做一次页面加载与一次端点请求，无自动重试、登录或验证绕过。

## 边界

- 483 条是第三方阅读器的有界样本；3026 只是提示，`complete=false`。
- 本轮 `isReply` 全为 false，因此该路线是根评论补充，不替代已有 TikWM 回复样本。
- 页面导航在当前出口偶发 `net::ERR_TIMED_OUT`；适配器保存失败状态，不把它写成平台永久不可用，也不重放可能已被受理的请求。
