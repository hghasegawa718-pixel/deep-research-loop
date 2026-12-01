# 1.6.43 新来源突破：百度地图评论补到 28/28

1.6.39 只按 tab 1–5 读取，得到 16/28。进一步探测发现 `comment_sort` 参数在这个公开接口上不是简单的“排序编号”：保持 `tab=1`，把 `comment_sort` 从 1 依次取到 60，每次返回 10 条，并集正好覆盖该 POI 提示的全部 **28 条评论**。从第 21 个取值开始读数达到 28，因此适配器默认扫描 `1-30` 留有余量。

命令：`scripts/research_baidu_map_comments.py --uid <POI uid> --output-dir <目录>`（可用 `--sorts 1-30` 调整扫描范围；传空字符串恢复旧的 tab 扫描）。本地候选和安装版都实测 28/28。60 次请求的原始 JSON、端点、SHA-256 保存在 `work/new-sources-20261119/live-1685/baidu_sorts/`，安装版回执在 `live-1686/baidu_comments_full/`。

这只能说明该 POI 的公开提示总数已被读完，不能证明隐藏/删除评论或回复树完整，结果仍标 `complete=false`。
