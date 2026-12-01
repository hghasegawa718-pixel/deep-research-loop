# 1.6.103 京东商品评论签名接口边界

公开 `https://item.jd.com/<sku>.html` 页面自身发出 `https://api.m.jd.com/?functionId=getLegoWareDetailComment&...` 评论请求；`h5st`、`uuid`、`x-api-eid-token`、`t` 等签名值由站点在页面内生成。本轮用一次性匿名浏览器观察站点自发的请求，不重放、不读 Cookie/令牌/profile、不解验证码。

实测 SKU `100012043978`：

- 页面跳到 `pc-frequent-pro.pf.jd.com/?from=pc_item&reason=403` 频控页。
- `getLegoWareDetailComment` 返回 HTTP 403；旧 `club.jd.com/comment/productPageComments.action` 与 `productCommentSummaries.action` 返回 444 `The Request Forbidden`；旧 `functionId=getCommentList` 返回 `the current API does not exist`。
- 回执：`assets/live-receipts-1.6.103/jd-comment-gate-result.json`，SHA-256 `a8b87ffd61efc7faeb638a4ae8e213a2b4bc1f6aec7ec14ed2f258e845fd4767`。

适配器 `scripts/research_jd_comment_gate.py` 只保存脱敏后的 URL 与响应投影，分类为 `frequency_control_or_login_gate`。这是匿名公开收集的边界，不证明评论内容不存在。商品标题和搜索摘要不能写成评论原文；完整评价、问大家和追评仍需能够正常访问商品页的用户在平台界面自行查看。完整树不声称，`complete=false`。
