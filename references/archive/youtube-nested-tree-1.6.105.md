# 1.6.105 YouTube 显式边树形投影

`research_youtube_comment_union.py` 的并集回执可能同时包含 yt-dlp 摊平回复和带真实 `parent_id` 的树节点。`research_youtube_nested_tree.py --receipt <并集回执> --output-dir <目录>` 只使用回执里已经存在的 `parent_id/parent` 字段做本地投影，不为文本相似或猜测补边；孤儿与环单列，不伪装成根。

实测把 1.6.94 的同题并集回执投影后得到 `input_nodes=901`、`root_count=311`、`edges=589`、`orphan_count=1`、`cycle_count=0`、`max_depth=1`。投影回执：`assets/live-receipts-1.6.105/youtube-nested-tree-result.json`，SHA-256 `ed5bd7c24f3db1f554ff74e54dbb37dc23ef4edcc5015e89d106844146c425a5`。这是本地结构投影，不重新请求平台；缺少的节点仍缺，`complete=false`。
