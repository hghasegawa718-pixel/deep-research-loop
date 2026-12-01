# QQ 频道匿名回复扩展（1.6.143）

`research_qq_channel_comments.py` 现在默认做两次同源匿名捕获：先保存页面自己的 `GetFeedComments` 响应，再只改写公开请求字段 `replyListNum`（1→20）捕获第二次响应，按评论 ID 与回复 ID 合并。没有读取或写入 Cookie、令牌、请求头值、浏览器 profile，也没有登录、绕验证码或轮换身份。

同一公开帖子上：首次响应 14 根评、3 条内嵌回复、2 个根带 `nextPageReply=true`；扩展响应 14 根评、14 条回复、0 个 `nextPageReply=true`。两次原始 JSON 与 SHA-256 见 `assets/live-receipts-1.6.143/qq-channel/`。平台提示总数为 30，实际可见 28 个节点，因此结果仍是 `complete=false`；不得把公开计数当作已读条数，也不推断被折叠、隐藏或删除的评论。

游标续页复查：用页面返回的 `attchInfo` 改写 `from=2` 后返回空根评数组，且游标推进到下一页；把 `listNum` 改成 50/100 返回 `retcode=10000` 参数错误。这些是接口级边界，见 `evidence-1143` 的本地原始回执摘要。
