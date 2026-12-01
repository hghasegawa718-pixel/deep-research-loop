# Facebook 公开帖评论的匿名第三方阅读器路线（1.6.138）

## 实际可用路线

- 公共阅读器家族有一个通用端点 `POST /api/tools/comment-scraper`，JSON 体必须带 `tool` 和 `url`。本轮找到可用的 `tool` 名为 `facebook-scraper`。
- 关键实现细节：该端点专用页面在当前浏览器出口可能加载失败，但同一站点的 TikTok 工具页可稳定加载；同源会话内调用通用端点不受影响。适配器用可加载的同源页面作宿主，不读取 Cookie、令牌或浏览器 profile。
- 线上公开帖 `https://www.facebook.com/NASA/posts/1587860636042640` 返回 HTTP 200：`ok=true`，`source=facebook`，`count=50`，50 条评论含作者、正文、点赞数与评论 permalink。原始响应 SHA-256 `580d01a67f81aed7b7de95c932f5b960dff6696dba9db31115d1ca76cf19fdaf`，原件在 `assets/live-receipts-1.6.138/fb-adlicio/api-response.json`，归一化结果在同目录 `facebook-adlicio-result.json`。
- 脱离页面直接 POST 同一端点返回 403 `Open the tool page to run it.`；原始字节在 `direct-post-boundary.bin`。
- 插件适配器：`scripts/research_facebook_adlicio.py --url <公开帖子URL> --output-dir <目录>`。一次页面加载、一次端点请求，无自动重试、登录或验证绕过。

## 边界

- 50 条是第三方阅读器的有界样本；`count` 是本次加载数，不是平台总评论数，`complete=false`。
- 该投影不含反应分布与经服务端验证的回复父 ID，不替代现有 tier0/Jina 路线，也不与它们混算覆盖。
- 只覆盖公开可见内容；登录态、tier1 与完整回复树仍不在匿名范围内。
