# 外部工具复核（1.6.120）

对 Instagram 与 X 的剩余回复树缺口继续检索到两个候选，逐个查看公开源码或实测后不纳入插件：

- **Instaloader 4.16**：宣称可读已登出状态的公开帖评论。实测 `Post.from_shortcode(..., "DfajF1zvsbl")` 经本地代理返回 `BadResponseException: Fetching Post metadata failed`，直连则 300 秒连接超时。没有取得评论，不打包。
- **Xtract Replies**（`siavashh/xtract-replies`，最后推送 2026-08-30）：Chrome 扩展，GitHub 源码里的 `instagram.js` 是 DOM 滚动与 `aria-label` 抽取，没有私有接口；需要在浏览器里手工加载扩展。现有 DOM 适配器已经覆盖同类可见内容，装扩展不构成新的匿名路线，不打包。

原始回执在 `work/social-v130/live-discovery/external-tools-1120/receipt.json`，含两个测试的返回类别和仓库源码观察。没有登录、读取 Cookie、绕验证码或轮换身份。
