# 1.6.32 新来源突破：B站动态评论

公开动态的返回结果带 `comment_id`。此前只读取动态正文，没有读取该动态自己的评论。本轮确认：

- 视频类动态（如 `DYNAMIC_TYPE_AV`）用 `type=1` 绑定 `comment_id`；
- 图文类动态（如 `DYNAMIC_TYPE_DRAW`）用 `type=11`；
- 端点：`https://api.bilibili.com/x/v2/reply/main?type=<1|11>&oid=<comment_id>&mode=3&next=<cursor>&ps=20`；
- `cursor.all_count` 给公开提示，`cursor.next` 与 `is_end` 可继续翻页；
- 每条根评论内嵌 `replies` 子回复，适配器一并摊平。

线上 `comment_id=117607176869138`，六页读到 94 条根评论、43 条内嵌子回复，`all_count=1189`；`comment_id=415253806` 的图文动态用 `type=11` 也读到 19 条根评论。适配器 `scripts/research_bilibili_dynamic_comments.py` 在 1 和 11 之间自动回退，逐页保存原始字节与 SHA-256，标 `complete=false`。

同轮边界：微信公众号真实文章可解析 `comment_id`，但 `mp/appmsg_comment?action=getcomment` 匿名返回 `no session`；知乎 `api.zhihu.com` 回答评论返回 403 `code=10003`，v5/v4 评论端点仍 `need_login`。这些都不算突破。

证据：`work/new-sources-20261119/boundary-1640`、`boundary-1641`、`boundary-1642`、`live-1643/bili_dynamic_comments`。
