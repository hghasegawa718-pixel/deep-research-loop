# 1.6.35 新来源突破与新增边界

什么值得买评论此前默认参数 `is_fold_comment=-1` 读到 830 根，接口同时提示 `root_total=835`。本轮对同一文章 `apqv7447` 比较了 `is_fold_comment` 的 1/0/2 和 `sort=new`：首页参数为 `0` 时能读到 5 个默认窗口缺失的折叠根，完整游标翻页得到 **835/835 根评论**。新增根 ID 为 `382997571`、`383003315`、`383126801`、`383147889`、`383227037`，其回复提示均为 0。回复仍是 68/68。原始 JSON、端点、状态和 SHA-256 保存在 `work/new-sources-20261119/live-1653/smzdm_fold/`。适配器根评论首页现用 `is_fold_comment=0`，回复请求保持不变。

本轮新增的接口级边界集中在 `work/new-sources-20261119/boundary-1653/evidence.json`：

- 京东 PC 商品页真实调用 `api.m.jd.com/?functionId=getLegoWareDetailComment`，带站点签发的 h5st 后返回 HTTP 403；移动商品页真实调用 `ware/comment/getCommentList`（评价）和 `ware/qa/getInfo`（问大家），HTTP 200 但业务码均为 601。此前只记旧 `club.jd.com` 444 或“API 不存在”并不完整。
- 知乎问题评论沿用已验证的回答评论参数形状（`order=normal&status=open`、`X-Requested-With`）仍返回 403 / code 40353；Tardis 客户端脚本只包含 `answers/<id>/comments`，没有问题评论调用。
- 视频号公开 `feed.js`（SHA-256 `25fc73e72d4a26f0b2fe5658578a1774ec4aaf4e41c3f5672ae422d18dedb7da`）只调用 `get_feed_info`，评论入口是 `WeixinJSBridge.openFinderView` 的 `commentScene`，匿名网页没有评论列表请求。

这些失败只说明当前匿名请求窗口；未登录、未读取 Cookie、未绕验证码、未轮换身份。所有样本仍 `complete=false`。
