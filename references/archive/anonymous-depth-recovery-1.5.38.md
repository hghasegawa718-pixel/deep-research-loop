# 1.5.38 Reddit 匿名 GraphQL 评论树

用户已撤回登录授权，因此本轮只做无需人工操作的匿名公开路线。新增 `scripts/research_reddit_gql.py`：用 Reddit 官方 Android 客户端的 application-only token 请求 `gql-fed.reddit.com` 的持久化 `PostComments` / `SearchPosts` 操作， token、loid 与 session 只存在于内存，不写入回执或交付包，不读取用户 Cookie、登录态、浏览器 profile，也不解验证码。

线上实测（2026-11-18，经本机 HTTP_PROXY/HTTPS_PROXY）：

- Token 端点 HTTP 200；`PostComments` 对 `1khbx7l` 读到 40 个唯一评论节点，平台 hint 为 42。
- 对 `fr4qr7` 以游标队列展开 12 页，读到 596 个唯一评论节点，平台 hint 5579；仍有 107 个未展开游标，因此 `complete=false`。同一帖子的旧归档并集只有 42 条，这是匿名实时 GraphQL 路线的实质增量。
- `SearchPosts` 搜 `ai safety` 两页读到 20 条唯一公开帖子；搜索排序需使用 `TOP`，评论默认 `CONFIDENCE`。

输出目录保存 `reddit-gql-result.json`：逐页树数、新增唯一节点数、游标哈希、响应哈希、作者/正文/父节点/深度/分数/永久链接，以及 `comment_count_hint`、`cursors_pending`、`complete=false`。四段离线测试覆盖帖子 ID 解析、游标去重与前沿、证据落盘无凭据、搜索翻页去重。传输波动（超时、连接关闭、不完整读取）按页记录错误，不让一次波动冒充评论结束。

边界：Reddit 的 application-only token 仍是匿名应用凭据，不是用户账号；`PostComments` 暴露的是公开匿名窗口，待展开游标不等于已读评论。平台提示数不能当作覆盖率证明。