# 1.5.32 微博访客深分页

## 新发现

`weibo.com/ajax/statuses/buildComments` 的公开匿名分页受 `max_id_type` 影响。此前适配器只传默认值 0，自动访客会话下约 15 页即结束（298 条）。传 `max_id_type=1` 或 `flow=1` 后进入更大的匿名窗口。

适配器新增 `--ajax-max-id-type 0|1`，并把它写进每个 AJAX 请求、页回执和最终结果。首页 `is_reload=1`，后续页 `is_reload=0`；响应报告的 `max_id_type` 只在确认为 0/1 整数时才更新游标类型。

## 实测

对帖子 `5352434046339577` 用 `--ajax-pages 1000 --ajax-max-id-type 1 --flow 0`：556 页返回有效数据，得到 11002 条唯一根评论，平台 `total_number=13646`；随后空批次结束，适配器没有继续伪造请求。此前默认类型的窗口只有 298 条；旧版分页路线约 11013 条，属于另一条公开窗口。

访客会话由 `genvisitor` 与 `visitor/visitor` 自动建立，只在内存中保存站点签发的匿名会话，不读取用户 Cookie、令牌或浏览器 profile，也不保存认证值。

## 边界

- 仍不是完整树：提示 13646 大于已读 11002，`complete=false` 保留；子回复仍通过公开的 `hotFlowChild` 有界读取。
- `flow=1` 与 `max_id_type=1` 在当前测试帖收敛到相近窗口，具体平台行为随帖子和时间变化。
- 206 个离线测试通过。
