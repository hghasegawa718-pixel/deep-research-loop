# 1.6.378：第 4 题复盘与插件修正

第 4 题“列出所有已知《羊村大崩坏》二创作品及下载链接”的可核验结果来自贴吧 74 个主题正文、YouTube/B站元数据与四条实际审读的视频。复盘发现并修正三项与插件直接相关的问题：

1. runtime enqueue chema 的 `web_run` 不接受 `community_platforms`，旧说明容易让执行器把 28 源覆盖动作写成无效 spec。已在 `runtime-enqueue-schema-note-1.6.377.md` 追加 1.6.378 更正：`web_run` 仅保留 payload 搜索字段，平台覆盖另存回执；`tieba_aiotieba` 顶层必须带 `community_platforms`。
2. aiotieba 的 `pages` 不在 enqueue schema，`--forum` 仅用于 search，thread 只需 tid/URL；`comment_limit` 使用 1..50。前置 warning 与 JSON 混在 stdout 时，以落盘 envelope 为准。
3. 描述整稿入口在本轮仍返回 `input_route_binding_or_execution_incomplete`，没有公开正文。继续按 1.6.375 的常驻授权回退为执行器自写，文首显式标注，不冒充 Qwen。

第 4 题的方法边界：贴吧搜索可得 192 个唯一主题，但“所有已知”只能解释为本轮可发现、可访问、可核验项；64 条链接的 HTTP200 只证明页面可达，不能证明文件可下载。Q4 的 28 源覆盖和媒体实读回执保存在 `work/ten-questions/q4/`。
