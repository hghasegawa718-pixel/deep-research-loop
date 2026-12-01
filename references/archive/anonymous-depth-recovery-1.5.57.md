# 2026-11-18 Instagram 移动/嵌入页复核（1.5.57）

约束：匿名、公开、无需人工操作；不读用户 Cookie/令牌/profile，不绕验证码。

## 实测

- 通过本地代理访问 `https://m.instagram.com/p/DfajF1zvsbl/`：200、700362 字节，但在页面里没有 `edge_media_to_parent_comment`、`end_cursor` 等 SSR 评论结构；只有 meta 描述给出评论数提示（15K）。
- `https://www.instagram.com/p/DfajF1zvsbl/embed/captioned/` 和 `/embed/`：200、约 539KB，页面里 25 处 `comment` 都是 CSS 变量名（如 `--comment-background`），没有评论正文。

因此移动页和嵌入页都不能替代现有 `research_instagram_ssr_comments.py` 的登出态 Relay SSR 节点（线上 9 条）以及免费访客评论服务样本。页面提示数仍只是提示，完整回复树仍未取得。

证据：`work/social-platform-audit-20261118/instagram-alt-surface-1557.json`、`ig-mobile-page.html`、`ig-embed-page.html`。
