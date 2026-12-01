# 1.5.80 微博双窗口并集与抖音 reply 匿名边界

新增 `scripts/research_weibo_receipt_union.py --receipts <回执...> --output-dir <目录>`：把不同 `ajax_max_id_type` 的匿名公开回执摊平、按评论 ID 去重，并保留每个节点的来源回执列表。嵌套的 `embedded_replies`、`child_comments`、`ajax_reply_comments` 都作为节点参与并集，结果仍标 `complete=false`。

线上实测（2026-11-18，帖子 5352434046339577）：

- type=1 回执（`retries/weibo-adapter-mt1-1000-1568/weibo-comments-result.json`）：11002 条根评论，无回复展开。
- type=0 回执（`weibo-type0-1607/weibo-comments-result.json`）：7428 条根评论、541 条回复、96 条子评论。
- 并集（`weibo-union-1609/weibo-union-result.json`）：11674 个唯一节点（11013 根 + 661 回复），提示总数 13646；type=0 只新增 13 条 type=1 没有的根评论，主要是回复增量。两种排序都在匿名窗口耗尽后返回 NEED_LOGIN。

抖音楼中楼负面证据（`douyin-react-expand-1608`）：匿名浏览器打开视频 7387714210857372940，先 patch `fetch`/`XMLHttpRequest` 再点击页面上全部“展开 N 条回复”按钮。第一次运行捕获到站点自己发出 8 次 `/aweme/v1/web/comment/list/reply/` 请求，全部 HTTP 200 但响应体 0 字节；第二次运行捕获 `response` 对象而非只读 `responseText`，页面发出了 12 个展开按钮点击但没有 reply 请求。页面同时显示“请先登录后发表评论”。这说明单纯补 `a_bogus` 或手动拼参数不能得到楼中楼正文；站点自身的匿名 reply 请求同样拿不到内容。现有适配器只保留 web 回执内嵌的 `reply_comment`，不声称完整子回复树。

所有结果都只使用匿名公开页面与站点在内存里签发的访客值；没有读取用户 Cookie、登录态、令牌或浏览器 profile，也不绕过验证码或地区封锁。