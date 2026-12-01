# 1.6.10 Instagram 子回复匿名边界

公开 Instagram 帖子页的匿名浏览器上下文含 9 处回复文案，但首屏与滚动后只发出 4 个 GraphQL POST：三个 `fetchPolarisLoggedOutExperimentQuery`（doc 26916974064594035）与一个 `QuickPromotionSupportIGSchemaBatchFetchQuery`（doc 28774579702164828）。点击可见“Reply”控件只打开回复输入层，不发出 child-comment 请求。证据在 work/social-platform-audit-20261119/ig-reply-network-170b。

页面 JS 有 `PolarisPostComments__child_comments_connection`、`comments_info_input`、`preview_child_comments` 等 Relay 状态常量，说明登录态 UI 能持有子回复连接；但公开页没有发出可复用的 logged-out child-comment 操作，现有匿名分页查询 `PolarisLoggedOutDesktopWWWPostCommentsPaginationQuery` 的响应也没有 child reply connection。ZocialComment 免费导出虽然给出 30 个根评共 201 条子回复计数提示，但 `includeReplies=1` 的 raw 与 clean 下载均无子回复正文。

因此当前匿名可获取范围只包括公开根评与计数线索；子回复正文属于接口级匿名边界。结果继续标 `complete=false`，不读登录态、Cookie、浏览器 profile，也不绕验证码。
