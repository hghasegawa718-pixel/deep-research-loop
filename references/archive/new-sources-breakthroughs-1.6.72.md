# 1.6.72 最终审计：YouTube 评论父子树匿名突破

## 新证据

公开 Invidious 实例列表 `https://api.invidious.io/instances.json` 当前返回 10 个实例，其中 `inv.nadeko.net` 的公开评论端点 `GET /api/v1/comments/{videoId}` 经已封装的 Jina Reader 官方中国镜像 `r.jinaai.cn` 可达：HTTP 200，返回 `commentCount`、`comments[]`，每条根评论带 `replies.replyCount` 与 `replies.continuation`。带上父评论的 continuation 再请求同一端点，返回该父的真实回复页，于是父子关系由"从哪个父的 continuation 拉取"显式建立，而不是从摊平的 `info.json` 推断。

实测 `dQw4w9WgXcQ`：根 20 条，其中 12 条带回复提示；拉取 5 个回复页得到 52 个唯一节点、40 条父子边。`commentCount` 提示 2462499 只作线索。直接访问各 Invidious 实例 API 在本机出口全部超时，但实例列表和 Jina 镜像可达，因此不需要登录、Cookie、令牌、浏览器 profile 或身份轮换。

## 代码与验收

新增 `scripts/research_youtube_invidious_tree.py`：一次根请求加有限回复页请求，continuation 只在内存使用，写盘前用 SHA-256 代替；保留原始 Reader 文本和每页 JSON，标注 `complete=false`。新增 3 项离线测试。AWR 新增 `youtube_invidious_tree` channel。

这把 YouTube 从"回复摊平、无父子层级"推进到"显式父子边"，但仍是匿名有界窗口：不等于全量树，隐藏/删除内容不可证。
