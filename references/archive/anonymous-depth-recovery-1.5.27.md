# 1.5.27 匿名深度恢复：TikTok 断点续读

本轮只使用公开匿名接口和本地检查点，不读取用户 Cookie、登录态、令牌或浏览器 profile。

## TikTok 传输失败的正确处理

TikWM 公开评论镜像的 cursor 是公开分页游标。线上深挖从 cursor 900 继续，读到 205 条唯一根评论；cursor 1110 出现连续 `The read operation timed out` 与 Cloudflare 502。此前这类失败会被写成“窗口结束”，现在区分三种情况：

1. 同一 cursor 的瞬时错误按 `--max-transient-errors` 有界重试，记录每次页码和 cursor。
2. 超过重试预算后，可选 `--max-cursor-skips` 允许向前跳一个 `count`，把 `from/to/after_errors` 记录到检查点和最终 `coverage.mirror_skipped_cursors`。
3. 没有剩余跳过额度时记 `MIRROR_TRANSIENT_LIMIT` 并结束，不声称完整。

`--checkpoint` 在每页成功后写入 `tikwm-checkpoint.json`，包含 video_id、cursor、下一页码、已读行、页回执和跳过区间。再次运行时核对 video_id，不符则忽略旧检查点；`--start-cursor` 可显式指定公开 cursor。检查点只包含公开评论和分页状态，不含认证材料。

`--pages` 是绝对结束页码，续接时应给出更大的值，例如首次 `--pages 1`，续接 `--pages 200`。

## 验证

新增 `tests/test_tiktok_checkpoint_1555.py` 覆盖有界 cursor 跳过、续接恢复行与 cursor、错误 video_id 拒绝三部分。全量 200 个离线测试通过。

## 仍然成立的边界

- 评论数和回复数是平台提示，不是已读条数；`complete=false` 不随样本增大而改变。
- 跳过区间是未读缺口，不能用相邻页面推断其内容。
- TikTok 出口地区、TikWM 上游稳定性由运行环境和第三方服务决定，插件不轮换身份或绕验证码。
