# Reddit 公开帖评论的匿名第三方阅读器路线（1.6.137）

## 实际可用路线

- 公开阅读器家族的 `POST /api/tools/reddit-viewer` 接受 JSON 体 `{"url": "<公开帖子URL>"}`。
- 关键发现：Reddit 工具页本身在部分浏览器的当前出口会 `ERR_CONNECTION_CLOSED`，但同一站点的 TikTok 工具页可稳定加载；同源会话内调用 Reddit 端点不受影响。适配器因此用一个可加载的同源工具页作宿主，然后只调用目标端点，不读取 Cookie、令牌或浏览器 profile。
- 线上测试帖 `r/ArtificialInteligence/comments/1khbx7l`：HTTP 200，`kind=post`，15 条评论，`depth` 分布为 12 个根、2 个一级回复、1 个二级回复，`more=0`，帖子公开计数提示 42，`cached=true`。原始响应 SHA-256 `6b5fc347b10ecee1a65d9728866af67fb5a6a1960f001bdfc3492abf9f162e00`，原件在 `assets/live-receipts-1.6.137/reddit-adlicio/api-response.json`，归一化结果在同目录 `reddit-adlicio-result.json`。
- 脱离页面直接 POST 同一端点返回 403 `Open the tool page to run it.`；原始字节在 `direct-post-boundary.bin`。
- 插件适配器：`scripts/research_reddit_adlicio.py --url <公开帖子URL> --output-dir <目录>`。一次页面加载、一次端点请求，无自动重试、登录或验证绕过。

## 边界

- 15 条是有界样本，42 只是站点计数提示，`complete=false`。
- `depth` 是阅读器的层级标签，未与服务端父 ID 交叉验证；`more=0` 不证明整棵回复树已完整。
- 只覆盖公开帖；直接 `.json` 在当前出口的 403/超时由既有适配器如实记录，本路线不替换也不伪造那部分证据。
