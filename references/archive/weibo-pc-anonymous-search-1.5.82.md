# 1.5.82 微博 PC 匿名搜索

新增 `scripts/research_weibo_pc_search.py`：用内存中的站点匿名访客会话请求 `https://weibo.com/ajax/statuses/search`，支持 `--query`、`--pages`、`--sorts default hot time`、`--proxy`、`--timeout`。每一页的响应原件、HTTP 状态、字节数、SHA-256 都单独保存；正文去掉 HTML 标签并还原实体；按 status id 跨排序窗口去重，保留每个节点的来源页。不读取用户 Cookie、登录态、令牌或浏览器 profile，不绕验证码。

此前 `s.weibo.com/weibo` 和 `m.weibo.cn/api/container/getIndex` 的搜索入口在匿名条件下返回登录页或 `ok=-100 NEED_LOGIN`；这个 PC AJAX 入口在访客会话下直接返回公开搜索结果，是新的可用路线。

线上实测（2026-11-18，查询 `Qwen3.7`，默认/热门/时间三种排序，23 次有效页请求）：

- 404 条唯一公开帖子，`total_number` 提示 407，覆盖率线索 0.9926。
- 正文全部非空，含作者、发布时间、转发/评论/点赞数和帖子 URL。
- 单个默认排序 9 页为 369 条；`sort=hot` 的提示为 96，另有 41 条首屏不在默认窗口。
- 结果仍标 `complete=false`：提示数不等于已读完整集合，受保护、删除和登录可见内容不在窗口内。

证据：`work/social-platform-audit-20261118/weibo-pc-search-1618/probe.py`（端点发现）、`weibo-pc-search-adapter-1618/weibo-pc-search-result.json`（适配器线上回执）。