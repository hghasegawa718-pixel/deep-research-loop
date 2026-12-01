# 1.6.79 新突破：B站动态回复树

## 可用路线

`python scripts/research_bilibili_dynamic_reply_tree.py --dynamic-id <动态ID或opus链接> --output-dir <目录> [--root-modes 2,3 --max-root-pages 20 --max-child-roots 200 --child-pages 5]`

- 动态详情公开端点解析 `comment_id_str` 与 `comment_type`，避免把 dynamic id 当 oid。
- `x/v2/reply/main` 双排序游标读取根评论。
- 对每个 `rcount>0` 的根调用 `x/v2/reply/reply`，保存每页原始响应；`parent` 字段形成真实父子边，支持回复对回复的深层链。
- 结果给出 `unique_nodes`、`child_nodes_added`、`parent_edges`，始终 `complete=false`；`comment_count_hint` 只是提示。

## 实测

动态 1270116370284019812：oid 117607176869138，1006 个唯一节点、507 条父子边、507 个新增子节点，提示 1199。原始回执在 `assets/live-receipts-1.6.79/bilibili_dynamic_reply_tree/`。

## 限制

只展开有正回复提示的根，超出预算的子链不读。隐藏、删除、折叠与站点计数差不可证。不读登录态，不绕验证码。
