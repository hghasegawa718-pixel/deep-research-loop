# 1.6.44 新来源突破：快手匿名 DOM 评论

快手 GraphQL 的 `visionCommentList` 要求 captcha，但公开作品页在普通桌面 Chrome UA 下会把匿名可见评论直接渲染进 `.comment-item` 节点。适配器 `scripts/research_kuaishou_dom_comments.py --url <公开作品URL> --output-dir <目录>` 用非持久浏览器打开作品页，读取这些 DOM 节点并保存投影和 SHA-256。

同一作品 `3x939pzdn2kawvw` 的多轮实测分别读到 16、9 条，说明这个匿名窗口有波动；页面存在“查看更多回复”节点，但程序化展开没有得到稳定的子回复增量，所以不声称完整回复树。没有读取 Cookie、令牌、登录态或浏览器 profile，也没有绕验证码；`complete=false`。

证据：`work/new-sources-20261119/ks-capture-1688/` 与 `live-1691/`、`live-1693/`、`live-1694/`。
