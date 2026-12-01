# 1.6.93 YouTube 直连 Invidious 父子树

本轮在匿名、不登录、不读 Cookie/令牌/profile、不绕验证码、不轮换身份的前提下，把 YouTube 评论树读取从 Jina 包装改为直连公共 Invidious 实例的 `/api/v1/comments/<video_id>`。

## 真实读数

同题 `dQw4w9WgXcQ`，本机显式代理出口：

| 路线 | 根页 | 唯一节点 | 回复页 | 父子边 | 停止原因 |
| --- | --- | --- | --- | --- | --- |
| Jina 包装 `research_youtube_invidious_tree.py` | 21 | 508 | 13 | 88 | `rate_limited` |
| 直连首轮（预算 10 根页 / 60 回复页） | 11 | 724 | 60 | 505 | `budget_reached` |
| 直连干净回执（同上参数，修正后） | 11 | 437 | 27 | 218 | `transport_SSLError` |

首轮回执：`work/evidence/yt-direct-tree-1693-first/youtube-direct-tree-result.json`，SHA-256 `064d3db39815c08a0467bf7524f0abcab5a0c14bd94c1e2d1bde529f75b81d2e`。干净回执：`work/evidence/yt-direct-tree-1693b/youtube-direct-tree-result.json`，SHA-256 `8b34f7a0069c212f9a9f60ae16e760f583306e4a765c27bf9b2ba06927d71b38`。Jina 边界回执在 `<TEMP>/yt-tree-1693`。

直连路线的父子边来自"取某个具名父评论的 replies continuation"这一真实请求，不是从摊平回复猜父亲。首轮 505 条边远大于旧路线的 88 条，说明 Jina 包装的限流才是主要瓶颈，而不是接口本身。

## 适配器约束

`scripts/research_youtube_invidious_direct_tree.py`：

- 只用公开实例自己的 JSON 端点，请求间有可配置节流，默认 0.4 秒。
- 429、非 JSON、形状不符和传输异常分别分类为停止原因，不做自动重试。
- continuation 只在内存使用；落盘原始页递归删除 `continuation` 键，meta 里只留下 SHA-256。
- `comment_count_hint` 是实例声明的计数线索（本例 2462498），不是已读条数；结果始终 `complete=false`。

## 仍未解除

- 会话级 SSL EOF 会让该次回复阶段提前停止；适配器如实记为 `transport_SSLError`，不自动重放可能已受理的请求。
- 根页和回复页都受预算与公共实例窗口约束；平台提示总数与已读节点仍有巨大差额。
- YouTube 评论的更深层嵌套回复未证明完整，父子边只覆盖显式取过 continuation 的父评论。
