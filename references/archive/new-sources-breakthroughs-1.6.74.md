# 1.6.74 最终审计：Reddit 实时评论树匿名突破

## 新证据

Reddit 官方 `.json` 本轮仍返回 403 "blocked by network security"，`.rss` 直连超时、经 Jina 镜像 404。但公开 Redlib 前端的官方实例列表 `redlib-org/redlib-instances` 当前更新于 2026-11-15，列出 12 个社区实例。本机直连这些实例多受 Cloudflare/地区限制，经已封装的 Jina Reader 官方中国镜像读取则有两个实例返回真实帖子页面：`redlib.utilibre.org` 与 `redlib.zanity.net`，均显示完整评论正文、作者、时间戳和 permalink，提示 67 条评论。

Jina Reader 把 HTML 渲染为 Markdown，评论嵌套以 blockquote（`>` 前缀）表达。`research_reddit_redlib_jina.py` 按 `>` 层数计算深度，并用最近的浅层评论建立父边。真实帖子 `r/AskReddit/comments/1y0p9m9` 读到 64 个唯一评论节点、28 条父子边、最大深度 4，对提示 67 覆盖 95.5%。其余实例返回 403、Cloudflare 挑战、Bad Request 或解析错误，全部如实登记并跳过。

## 代码与验收

新增 `scripts/research_reddit_redlib_jina.py`：动态拉官方实例列表，逐个经 Jina 镜像读取，只采用返回真实评论节点且无挑战页的实例；保留每个实例的原始响应 SHA-256 和分类，挑战页不重试。新增 3 项离线测试。AWR 新增 `reddit_redlib_jina` channel。

这条路线补上了此前"Reddit 只有 Arctic Shift / PullPush 归档快照、无实时评论树"的缺口，但仍是匿名有界窗口：不等于全量树，归档和 Redlib 视图可能不同步，所有结果 `complete=false`。不读登录态、Cookie、令牌或浏览器 profile，不绕验证码，不轮换身份。
