# 1.6.2 Instagram 匿名评论窗口恢复与三源并集

同一公开帖 `DfajF1zvsbl` 在 2026-11-19 的东京出口重新验证：站点匿名 Relay `PolarisLoggedOutDesktopWWWPostCommentsPaginationQuery` 读到 141 页后 `CURSOR_EXHAUSTED`，获得 2374 条唯一主评；IgWatcher 公共 widget 读到 412 条主评，在第 29 页 HTTP 403 停止；Jina 公开阅读器补全 10 条可见主评。按评论 ID 合并三源得到 2425 个唯一节点（重叠 361），全部标 `complete=false`，平台提示 14805 只作覆盖线索。

这次对匿名 GraphQL 回执逐项检查，`child_count>0` 的节点数为 0，因此这条路线在本帖没有可展开的子回复；匿名浏览器中可见的“回复”按钮是互动入口，触发它不等于读取子回复树。此前短链 `DTmFSpEkOWL` 当前显示“帖子无法访问”，已作为帖子状态而非接口故障保留在 `work/social-platform-audit-20261119/ig-diag-161/`。

原始回执 SHA256：anon `ee56170286caef6ef545f9b160b0ce608a1824c566ba5b0ddaefdc5879b2ce4c`；IgWatcher `0d78199cc94bd2bd10fa6ff385d8e6d2b9206e5d3b41000e9f596d6cea52cfa6`；Jina `b3a834fcea8888fea33d97c92691bad21616a6ff5d88cc08a0beaa627dfafb1d`；并集 `65e8d43c63708190881ccb4d50acf3671b71ad040b4c9b8e3142525c13f03432`。目录分别为 `work/social-platform-audit-20261119/instagram-anon-deep-400-161/`、`igwatcher-refresh-161/`、`ig-jina-refresh-161/`、`instagram-union-161/`。没有读用户 Cookie、登录态、浏览器 profile 或短期站点令牌；不绕验证码。读数随公开索引变化，不回算首轮成绩。
