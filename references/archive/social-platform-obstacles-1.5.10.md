# 1.5.10 抖音匿名主评论突破

页面上的“登录后即可参与互动讨论 / 请先登录后发表评论”只说明发布与展开控件受登录门限制，并不等于公开评论正文不可读。两条匿名接口在不同层面有效：

1. 临时 CloakBrowser 中打开视频页后，同源 `fetch` 可以调用 `www.douyin.com/aweme/v1/web/comment/list/`，返回 `status_code=0`、`total`、`has_more`、`cursor` 和结构化评论对象。网页接口的正文有混淆，不能单独作为中文正文。
2. `www.iesdouyin.com/web/api/v2/comment/list/?aweme_id=<id>&cursor=0&count=20` 在移动 UA 下匿名返回真实中文评论，可直接读取作者、正文、时间和回复计数。

`scripts/research_douyin_comments.py` 同时读取两条接口，用 cid 合并：网页接口提供分页/回复计数字段，旧 H5 接口提供可读正文。显式 `--probe-replies` 会在同一临时匿名浏览器里探测一条 `comment/list/reply/` 请求，并记录真实 `timeout`；没有返回正文就保留空回复，不伪造。

实测 `7687930761748197706`：网页接口 HTTP 200、`total=6`、`has_more=0`、`cursor=20`；旧接口返回 5 条真实中文主评论。其中一条 `reply_comment_total=1`，但网页回复端点在 9 秒匿名探测内未返回正文，另外三个旧端点分别返回 403、`status_code=1` 或空数组；开源 `a_bogus` 签名在匿名直连下返回 200 空 body。因此这里只能登记有界主评论窗口，`pagination.complete=false`，不能声称读完第 6 条或子回复树。

浏览器是 `persist:false` 的全新上下文；插件不读取用户 Cookie、令牌、profile 或登录态，也不打包任何此类凭据。证据：`work/social-v150-probe/live-162-douyin-comments/douyin-comments-result.json`。
