# 1.5.98 X conversation 匿名回复窗口扩展

新增 `scripts/research_x_twitterviewer.py`：通过 `twitterviewer.app` 的公开只读接口 `GET /api/x/thread/{id}` 匿名读取 X conversation。两种排序 `relevant` / `recent` 都按站点游标翻页，游标只在内存使用，写盘前从记录和回执里移除 `cursor` 字段，只保留布尔 `cursor_advanced`。不读取用户 Cookie、登录态、浏览器 profile；不绕验证码、不轮换身份。

线上实测（2026-11-19，帖子 `2122750124543926515`，东京出口）：

- `relevant`：35 页后游标耗尽，420 个唯一回复；`recent`：5 页后游标耗尽，47 个唯一回复；并集 459，其中 39 条只出现在 `recent`。
- 适配器以 `--pages 60` 重跑，得到 457 个唯一回复，提示 `replyCount=2214`，`complete=false`。两次读数的细小差异是公开服务实时索引变化，不回算为首轮成绩。
- 站点页面本身也能显示完整 thread 正文与回复，但本适配器只读公开 API，不点击登录、不 Export、不调用需要付费或登录的导出功能。

这个窗口明显超过此前同帖 conversation 的 39–110 条匿名读数，但仍不是全量树：游标耗尽后停止，提示数只作覆盖线索。x-cli 的 tier 1 时间线和 FxTwitter 搜索照旧保留；关注流、受保护推文和搜索页仍需登录态。

证据目录：`work/social-platform-audit-20261119/x-twitterviewer/`，包含页面 HTML、网络元数据、深分页回执、双排序并集和适配器回执。
