# 快手 tesla 评论树匿名路线（1.6.127）

`scripts/research_kuaishou_tesla_tree.py --photo-id <短视频ID或URL> --output-dir <目录>` 使用快手公开 GraphQL 的 `teslaCommentList` 与 `teslaSubCommentList`，匿名读取公开视频的根评论和子回复。根评按 `pcursor` 翻页；仅对 `subCommentCount > 0` 的根评请求子回复，子回复也按自己的 `pcursor` 翻页。每次响应原文与 SHA-256 保存在输出目录，结果标记 `complete=false`。

## 实测

目标 `https://www.kuaishou.com/short-video/3x939pzdn2kawvw`，2026-11-20 匿名桌面 UA，无登录、Cookie、令牌、浏览器 profile 或验证码操作：

- `teslaCommentList` 提示 51 条根评，匿名游标翻页读到 25 条唯一根评，`pcursor=no_more`。
- 其中 5 条根评提示 7 条子回复，`teslaSubCommentList` 逐根读到 7 条真实子回复，每个根的空游标后均为 `no_more`。
- 合计 32 个节点，7 个原始 GraphQL 回执，零 GraphQL errors，结果 SHA-256 `12df90963a8392376f1f2c1d10b92cd5c1982236c41e910841169b70d72a2f10`。回执清单见 `assets/live-receipts-1.6.127/kuaishou-tesla/manifest.json`。

## 与旧路线的关系

旧的 `visionCommentList` 在同轮直接请求返回 `Need captcha`（回执 SHA-256 `9c4e8ba172473c7405fc6550c50fc4e60f299e423ad9802b9443423a85e17820`）；`visionSubCommentList` 在更早的 UI 点击测试里返回空数组，直接请求同样报验证码。旧的 `subCommentList` 操作已从 schema 移除，服务端返回 `Cannot query field "subCommentList"`。本轮通过 GraphQL 字段/参数探测确认 `teslaSubCommentList` 仍存在且接受 `photoId/rootCommentId/pcursor`，并首次匿名取得非空子回复。

## 边界

- 提示 51 条根评，实际公开窗口 25 条；`no_more` 只说明当前匿名游标结束，不能据此声称平台全量或解释差额。
- 结果保持 `complete=false`，不读取登录态内容、不绕过验证码、不轮换身份或出口。
- GraphQL schema 可在无通知情况下变更；适配器遇到 errors 会保留原文并停止该分支。
