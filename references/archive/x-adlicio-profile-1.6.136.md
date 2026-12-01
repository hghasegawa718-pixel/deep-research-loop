# X 公开主页的匿名第三方阅读器路线（1.6.136）

## 实际可用路线

- 公开工具页：<https://tryadlicio.com/tools/twitter-viewer>，接受 `@handle`、主页链接或帖子链接。页面自身调用 `POST /api/tools/twitter-viewer`，JSON 体为 `{"url": "<公开主页URL>"}`。
- 全新匿名浏览器上下文中，页面自身 `fetch` 返回 HTTP 200。实测 `@levelsio` 得到 `kind=profile`：公开主页正文 bio、关注者 994699、发帖计数提示 183082、验证状态、链接与 19 条公开帖子（含互动计数）。原始响应 SHA-256 `1e02e73b089da98eb6e3eb0f2c2c3d90a8f2e48bdca3d2725415572bd5b37171`，原件在 `assets/live-receipts-1.6.136/x-adlicio-profile/api-response.json`，归一化结果在同目录 `x-adlicio-result.json`。
- 脱离页面直接 POST 同一端点返回 403 `Open the tool page to run it.`；原始字节在 `direct-post-boundary.bin`。适配器只走页面自身的普通匿名会话，不读取或保存 Cookie、令牌、浏览器 profile。
- 插件适配器：`scripts/research_x_adlicio_profile.py --url <公开主页URL> --output-dir <目录>`（也可用 `--handle`）。一次页面加载、一次端点请求，无自动重试或验证绕过。

## 边界

- 19 条帖子是第三方阅读器的有界样本；183082 是站点公开计数提示，不是已读覆盖量，`complete=false`。
- 受保护账号与登录后关注流不在这条匿名路线范围内。
- Reddit viewer 同类端点本轮测试返回 `TypeError: Failed to fetch`，只说明当前出口与时刻的网络状态，不能写成平台能力边界；没有为它发版或伪造回执。
