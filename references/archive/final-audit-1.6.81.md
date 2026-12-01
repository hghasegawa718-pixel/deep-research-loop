# 1.6.81 最终审计

| 项目 | 结果 |
| --- | --- |
| 新增适配器 | scripts/research_reddit_arctic_window.py |
| 离线测试 | tests/test_reddit_arctic_window_1681.py，1 项通过 |
| 线上回执 | assets/live-receipts-1.6.81/reddit_arctic_window_v3/ |
| 回执 SHA-256 | 4b1adc58d52fb6b12aee17f93920bac6241ba49e0f311297c83f80e2694f163a |
| 页面 | 177 页，原始 gzip 与 SHA-256 |
| 并集 | 9042 → 9059 条唯一评论，新增 17 条 |
| 停止原因 | {"asc":"stagnant","desc":"empty_batch"} |
| 完成标记 | complete=false |

HTTP 422 与 IncompleteRead 只做有界只读重试并逐次记录；终态错误标 http_error，不冒充游标耗尽。hint 9150 只作覆盖线索，归档不等于实时全量树。
