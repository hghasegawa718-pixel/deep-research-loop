# 1.6.106 yt-dlp root 标记修正

1.6.105 的树形投影把 yt-dlp 的 `parent_id="root"` 当作缺失父节点，产生一个假孤儿。该值是顶层评论标记，不是父评论 ID。1.6.106 将 `root/null/none` 视为无父标记，保留其他所有显式边；没有按文本猜测父子关系。

同一真实并集回执重投影：`input_nodes=901`、`root_count=312`、`edges=589`、`orphan_count=0`、`cycle_count=0`、`max_depth=3`。回执 `assets/live-receipts-1.6.106/youtube-nested-tree-result.json` SHA-256 `736e4bf9de3fdbe9357944f740a61aa70bbfa33590665ef33ecce1d3e9e2864d`。仍是本地结构投影，`complete=false`。
