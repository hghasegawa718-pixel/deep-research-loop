# 1.6.48 京东浏览器边界复核

真实移动浏览器打开公开商品页 `100012043978` 后，页面自身依次请求 `comment_getCommentList`（评价）、`ware_qa`（问大家）和 `item_intruduce_info`，全部带站点签发的 h5st，但业务码都是 601。桌面版商品 URL 仍落到 PC 频控页。

该商品页自身显示“问答 暂无提问信息”，所以 601 不能解释成“这个商品没有评论”；它只是当前匿名请求窗口的限流/风控响应。证据：`work/new-sources-20261119/boundary-1709/evidence.json`，输入在 `jd-dom-1708/`。没有登录、Cookie 读取或签名重放，`complete=false`。
