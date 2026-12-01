# 1.5.40 匿名公开窗口：Instagram 帖文与 X syndication 时间线

本轮按用户明确的匿名约束继续：不登录任何平台，不读取或导出 Cookie、登录态、令牌、浏览器 profile，不绕验证码或登录墙。只用站点面向匿名访客的公开接口，并把可用路线封装进插件。

## Instagram 公开帖文

IgWatcher 的公开小组件页面在 HTML 中签发匿名 `data-igw-pt`，其前端 JS 用 `sha256(page_token + "\n" + 时间戳毫秒 + "\n" + 规范化路径)` 生成 `X-IGW-Sig`。脚本 `scripts/research_instagram_public_posts.py` 复现这一公开签名，调用 `/wp-json/igw/v1/posts?username=...&limit=...`，按 `nextMaxId` 有界翻页，保留正文、短码、媒体地址、时间、赞/评/播放数与分页回执。

线上 2026-11-18，账号 `@ysklimited`，两页读到 12 条真实公开帖文（含完整 caption 与公开计数）。页面 token 与签名只在内存，不进入回执。该站点的 `/comments` 端点返回 `verification_required`，属于站点自身的验证步骤，本轮不触碰；Instagram 评论仍沿用 yt-dlp 有界样本，完整回复树仍是未解边界。

## X syndication 主页时间线

`scripts/research_x_syndication_timeline.py` 读取 `https://syndication.twitter.com/srv/timeline-profile/screen-name/<handle>` 的 `__NEXT_DATA__`，得到公开 widget 渲染的有界主页窗口：完整推文正文、作者、时间、回复/转推/喜欢/引用数与媒体链接。2026-11-18 首次线上请求读到 `@OpenAI` 20 条完整推文；随后同一出口每小时 30 次上限触发 429，适配器如实保存 `syndication_http_429`，不自动重试、不换身份。

这是公开嵌入时间线，不是登录后的关注流；`complete=false`，不能用来声称读完某账号全部推文或登录态内容。

## 仍然存在的边界

- Instagram 原生评论与完整回复树、X 关注流与受保护推文、小红书与微博更深层评论、Tumblr 裸短链真人验证、TikTok 地区出口与匿名游标上限，均需登录、验证或干净出口，本轮继续搜索但未获得免人工操作的新路线。
- 第三方公开服务的接口可能变化或被限流；适配器按每次回执登记真实状态，不把历史成功当作当前可用。
