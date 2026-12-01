# 1.6.4 匿名突破：小红书现行公开接口主机

本轮对小红书/rednote 的匿名评论路线做了接口级复核。此前插件中的签名客户端把主 API 固定到 `https://edith.xiaohongshu.com`；站点在当前公开页里实际请求的是 `https://webapi.rednote.com/api/sns/web/v2/comment/page`。用旧主机直连和代理都会得到 `NeedVerifyError`，换成现行主机后，同一个站点签发的匿名访客会话可以正常读取公开评论。

## 实测

公开笔记 `6add5a9a000000002c02785a` 的分享链接带有效 `xsec_token`。用 `scripts/research_xhs_rednote_comments.py` 实际读取：

- 根评论 10 条，第二页返回 0 条且 `has_more=false`；
- 逐根调用 `/api/sns/web/v2/comment/sub/page`，得到 47 条唯一子回复，共 19 次有界翻页；
- 页面提示“共 6908 条评论”，只是覆盖线索；样本仍标 `complete=false`；
- 没有用户 Cookie、登录态、浏览器 profile 或验证码处理；站点自签发的访客标识、游标和签名头只在内存中存在，不写入回执。

原始回执：`work/social-platform-audit-20261119/xhs-rednote-adapter-164c/xhs-rednote-comments-result.json`。回执里的分享链接 token 已替换为 `<redacted>`，游标、签名头和 Cookie 字段被移除。

## 边界

换主机解决的是“匿名请求被误判为需要验证”的问题，没有扩大平台的公开窗口：根评论仍是 10 条上限，每个根的子回复在第二页为空。此前用复制签名改游标得到 406 的结论仍适用于旧主机；本轮是在浏览器页面内重新签名的现行主机上复测。页面“登录查看全部评论内容”的提示与深层反向证据一致，不能把 10/47 说成完整树。

两个此前列为候选的微博仓库也已核查并排除：`2scraper/weibo-scraper` 的 `buildComments` 与 `crawl4weibo` 的 `m.weibo.cn/api/comments/show` 都是已有路线的封装，后者还带可选的 Cookie 登录和代理池。它们不突破深层 `NEED_LOGIN`，因此没有接入。
