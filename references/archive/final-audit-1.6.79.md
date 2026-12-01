# 1.6.79 最终审计：B站动态完整回复树突破与匿名边界复核

## 新突破：B站动态子回复树

1.6.78 已用 `web-dynamic detail` 把动态 id 解析为真实评论 oid，但只读取根评论（499 条，提示 1199，无父子边）。本轮复用该 oid，直接请求站点自己的匿名 `GET https://api.bilibili.com/x/v2/reply/reply?type=1&oid=<oid>&root=<rpid>&ps=20&pn=<n>`：HTTP 200，返回真实 `replies`，`parent` 指向根或上一层回复，`rcount` 给出提示。1.6.78 回执里 70 个根带正 `rcount`，全部在预算内展开。

`research_bilibili_dynamic_reply_tree.py` 封装完整链：dynamic id → detail 解析 oid/type → `reply/main` 双排序根游标 → 所有正 `rcount` 根的子回复分页。动态 1270116370284019812 线上读到 **1006 个唯一节点、507 条真实父子边、507 个新增子节点**，根提示仍为 1199，保留 detail、每页根评和每个子回复请求的原始 JSON 与 SHA-256。结果仍 `complete=false`：隐藏/删除节点、未展开的深层链和站点计数差不可证，没有绕过任何验证码。

## 复核的匿名边界（1.6.79 manifest）

- 知乎 `comment_v5` 与 `api.zhihu.com` 两条不同主机的评论端点都返回同一 403 响应，正文是 `need_login` / `code 40353` 并指向 `account/unhuman`。没有匿名评论入口，Tardis 答案正文仍只覆盖正文。
- B站 `dm/web/seg.so` 对该 opus oid 返回 HTTP 200、0 字节；该 oid 不是视频 cid，不能据此声称互动弹幕不可用，只记录此入口无载荷。
- QQ 频道公开帖子 SSR HTML 155011 字节里没有 `vecComment`/`totalNum`，评论只能来自站点自身浏览器发起的 `GetFeedComments`，第二页与子回复仍需登录。
- Facebook Jina 阅读器本轮对 NASA 公开帖返回 0 节点，先前有界样本不可复现；保留失败回执，不把旧读数当本轮证据。

所有请求均为匿名；不读取 Cookie、令牌、浏览器 profile，不绕验证码或轮换身份。
