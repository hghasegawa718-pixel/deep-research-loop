# 1.6.103 淘宝商品评价匿名边界

对公开 `item.taobao.com/item.htm?id=674682735129` 的一次匿名浏览器导航直接进入 `login.taobao.com/havanaone/login/login.htm`，页面标题为“登录”，正文为密码/短信/扫码登录；商品详情跳转路径含 `_____tmd_____/page/login_jump`。页面没有发出公开评价、`问大家` 或追评列表请求，只有登录二维码生成请求。

回执：`assets/anonymous-boundaries-1.6.103/taobao-comment-boundary.json`，SHA-256 `c0ade15b5f908412421b582ac9705ace28e681b1890f57ed5c078be1a279dfa3`。这是接口级匿名边界，不证明商品没有评价。搜索摘要和商品标题不能写成评价原文；完整评价需要用户自己在平台界面查看。完整树不声称，`complete=false`。
