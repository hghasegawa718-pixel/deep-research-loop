# 2026-11-18 小红书初始状态游标复核（1.5.56）

约束：匿名、公开、无需人工操作；只读公开 `xsec_token` 分享链接，不读用户 Cookie/令牌/profile，不绕验证码。

## 实测

公开笔记 `6add5a9a000000002c02785a` 的 `window.__INITIAL_STATE__.note.noteDetailMap.<id>.comments` 含 10 条根评，每条带 1 条 `subComments`，并且有 `cursor`、`hasMore=true`、根评上的 `subCommentCursor`/`subCommentHasMore`。DOM 适配器已经读到同样的 10 根 + 10 回复。

继续尝试三种匿名分页：

1. 对 `.note-scroller` 连续 6 次滚到底：评论仍是 10 条，没有发出新的 `comment/page` 请求。
2. 用抓到的公开端点 `https://webapi.rednote.com/api/sns/web/v2/comment/page?note_id=<id>&cursor=<cursor>&xsec_token=<公开分享参数>` 直接请求：406、`{"code":-1,"success":false}`。
3. 在同一页面上下文用站点 `fetch` 请求：仍 406，站点桥接没有替这次调用补上签名头。

因此游标虽存在，但匿名路线无法继续翻页；页面“登录查看全部评论内容”的边界成立。现有 `research_xhs_browser.py` 的 10 根 + 10 回复仍是有界样本。

证据：`work/social-platform-audit-20261118/xhs-state-boundary-1556.json` 及其列出的五个原始探测文件。
