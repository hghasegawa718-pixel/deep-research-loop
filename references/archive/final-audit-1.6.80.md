# 1.6.80 最终审计：Reddit 匿名多排序并集推进至 9042 节点

本轮用当前安装的匿名 Android GraphQL 适配器重新读取 `r/AskReddit` 帖子 `1xtzyoo` 的 CONFIDENCE 排序窗口，100 页得到 6328 个唯一评论（新提示值 9165，`cursors_pending=369`）。这份新回执与之前的 CONFIDENCE 350 页、NEW 80 页、TOP/QA/CONTROVERSIAL/OLD 四排序以及 Arctic Shift/PullPush 档案并集按评论 ID 去重后，得到 **9042 个唯一节点**（此前记录为 8976/9072；本轮提示值 9165）。原始 GQL 与并集回执保存在 `assets/live-receipts-1.6.80/reddit_union_deep/`，SHA-256 见 manifest。

这是匿名公开窗口的真实推进，仍不是完整树：还剩 123 个提示节点在窗口外，归档是快照，站点计数本身会变化。结果保持 `complete=false`；没有读取 Cookie、令牌、浏览器 profile，未绕验证码或轮换身份。

## 同时记录的边界

- B站动态根游标在两个排序各到 30 页（568 行）后 `is_end=true`，说明此前 20 页默认设置停在 499 根只是预算问题。随后重复深跑触发站点节流，子回复请求返回失败；不再重试，保留 1.6.79 已验证的 1006 节点树，并把深跑失败如实记录。
- QQ 频道公开帖在本轮浏览器里显示登录墙，只有站点自发的首屏 `GetFeedComments` 响应，没有可用的匿名第二页控件；不把首屏样本写成完整树。
