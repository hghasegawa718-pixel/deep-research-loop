# 1.6.80 新证据：Reddit 匿名并集 9042 节点

`research_reddit_gql.py --mode comments --post-id 1xtzyoo --sorts CONFIDENCE --pages 100 --max-nodes 40000 --proxy <本地代理>` 本轮线上得到 6328 节点。与既有四份公开回执用 `research_reddit_receipt_union.py` 合并后为 9042 唯一节点，提示 9165。回执与原文件摘要见 `assets/live-receipts-1.6.80/reddit_union_deep/manifest.json`。

`complete=false`：提示计数不是保证，归档不是实时全树；不读取登录态，不绕验证码。
