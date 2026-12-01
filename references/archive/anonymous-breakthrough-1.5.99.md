# 1.5.99 X 公开用户时间线窗口扩展

`research_x_twitterviewer.py` 新增 `--mode timeline --handle <账号> --kind posts|replies|media`：读取 `twitterviewer.app` 的公开 `GET /api/x/user/{handle}/timeline`，按站点游标翻页并把游标留在内存；回执只记录页数、每页条数、新增唯一数和 `cursor_advanced` 布尔值，不保存游标值。与 1.5.98 的 conversation 回复模式一样，不读用户 Cookie、登录态或浏览器 profile。

线上实测（2026-11-19，账号 OpenAI，东京出口，`kind=posts`，`--pages 60 --timeout 60`）：44 页后游标耗尽，读到 723 条唯一公开时间线帖文。作为对照，1.5.96 的 x-cli guest 时间线在同一账号读到 500 条；这里是公开阅读器自己的匿名窗口，不代表 X 官方 guest API 的上限提高。

适配器回执：`work/social-platform-audit-20261119/x-twitterviewer-timeline-adapter/`。`replies` 与 `media` 两种 kind 也可用，但本轮只把 `posts` 作为已实测路线登记；`complete=false` 保持不变。

这不是登录后的关注流，也不改变搜索与受保护推文的边界。公开服务可能随时改变索引和游标策略，后续读数可与 723 不同，不能回算为本轮成绩。
