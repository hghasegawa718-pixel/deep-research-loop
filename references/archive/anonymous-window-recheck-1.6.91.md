# 匿名窗口复核 1.6.91：Instagram SSR / Tumblr 裸 id / 高德 API

本轮只做匿名、只读探测：不登录、不读取 Cookie/令牌/浏览器 profile、不绕验证码、不轮换身份。没有取得新的全量树，以下结果按真实回执登记，样本一律 `complete=false`。

## Instagram：纯 HTTP 读取 SSR 评论已封装

原先 `research_instagram_ssr_comments.py` 需要启动临时浏览器。实际测试发现，用普通浏览器的完整请求头直接 GET 公开帖页面，也会在 `script[type=application/json]` 的 Relay `__bbox` 里返回 `comments_connection.edges`。

- 规范路径：`https://www.instagram.com/p/DfajF1zvsbl/`，经本机代理出口，HTTP 200，841020 字节，SHA-256 `1293899c265408170eb63e29981d1016f8219082e1ffd570198f098c0d41c370`。
- 解析得到 10 条真实评论，含 id、正文、作者、时间、点赞数；原始解析结果 SHA-256 `fb5a64c354f658c2bc84d937e21de310e3bc834ba5f8b0a9ee124b8bdbcb64b7`。
- 页面同时给出 `page_info.end_cursor`，`has_next_page=true`。这只是页面声明，不代表匿名可读下一页。

新增 `scripts/research_instagram_http_comments.py`，不依赖浏览器，输出原始 HTML、解析结果和 SHA-256，并明确标记 `complete=false`。先前用简化请求头（只带 `X-IG-App-ID`）拿到的页面没有评论节点，说明请求头形状会影响是否返回 SSR 评论数据。

### 分页仍是匿名硬边界

页面根查询 ID 为 `39974491408862996`，Relay 端点是 `/api/graphql/`。匿名 POST 该查询并带 `cursor` 或 `first/after` 都返回 200，但正文是登出外壳 HTML，不是 JSON 评论数据：`work/evidence/ig-ghost-ssr-1691/graphql-receipt.json` 记录两次探测的状态、字节和哈希。`/api/v1/media/<pk>/comments/` 同样返回 HTML 登录壳。因此第一页游标只能作为证据保留，不能据它声称读到更多评论。

`dalroot/instagram-use` 与 `dalroot/meta-graph-unofficial` 的 Ghost Mode 读的是同一类登出 SSR 页面；其 README 明确说匿名访问不保证、live 集成未验证，认证模式还需要 session cookie。它们没有提供新的匿名分页能力，故不封装。

## Tumblr：裸 post id 反查仍不可用

针对 `832558375726366720` 实测：

- `/api/read?id=...`、`/api/read/json?id=...`、`api.tumblr.com/v2/blog/<id>/posts`、`/post/<id>/permalink`、`/services/post/<id>` 都是 404。
- `/p/<id>` 返回 200，但在页面里它是名为 `p` 的博客首页，canonical 为 `https://www.tumblr.com/p`，并没有目标帖正文或博客 slug；回执 SHA-256 `2367b2b2f1c7fef1d02008217f245fef0792f21d1c59386913977a10aa825007`。
- 因此只有已知 `<blog>/<post_id>` 规范路径仍能读；裸 id 不能匿名还原规范路径，付费第三方服务未经授权不使用。

## 高德地图：公开接口没有 UGC 字段

搜索当前高德 Web 服务 API 文档，POI/搜索/路径接口不提供评论、评分列表或问答；robots 也声明不提供 UGC 内容抓取。匿名浏览器路线此前已落到 `/ssr/search` 的登录面板。这条维持硬边界，百度地图评论只能作为同类替代并注明不是高德原文。

## 结论

本轮的真实增量是 Instagram 评论读取去掉了浏览器依赖，并把三条边界从推测升级为带哈希的接口级证据。所有结果仍是有界样本，不宣称完整回复树。
