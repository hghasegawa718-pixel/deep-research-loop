# 1.5.71 TikTok 匿名根评论默认深分页

`research_tiktok_comments.py` 原先 `--pages 1 --total-limit 200`，公开 TikWM 镜像的游标几乎没有被完整跟随。现在默认 `--pages 100 --total-limit 4000`。

实测同一公开视频 `7304809083817774382`（平台提示 2750）：

| 预算 | 唯一根评论 |
| --- | --- |
| 默认旧值（1 页 / 200 上限） | 49 |
| 100 页 / 4000 上限 | 2418 |

深跑约 3 分钟；快速探测可显式传更小的 `--pages` 和 `--total-limit`。结果是匿名公开窗口，隐藏评论、地区出口限制和登录态内容不在范围内，仍 `complete=false`。回复分页见 1.5.68。

证据：`work/social-platform-audit-20261118/tiktok-default-budget-1814/`、`tiktok-deep-budget-1814/`。
