# 匿名窗口复核 1.6.92：知乎评论变体与微信公众号评论

本轮不登录、不读取 Cookie/令牌/浏览器 profile、不绕验证码、不轮换身份。所有回执保留原始字节与 SHA-256，样本一律 `complete=false`。

## 知乎：回答评论可读，文章和问题评论是硬边界

沿用 `research_zhihu_comments.py` 的 `order=normal&limit=20&offset=0&status=open` 参数形状，用同一组浏览器请求头实测：

- 回答 `1993418784334177262`：HTTP 200，6 条真实评论，`common_counts=6`；回执 SHA-256 `b48b4a384c5a6c18865d7b54073ff9769946bcddf015b2720ee80f7384e71e9e`。这是现有适配器已经使用的路线，本轮复核仍有效。
- 文章 `2062463440527136754` 的 `comment_v5/.../root_comment`：HTTP 200，但 `data=[]`；`paging.totals=11`、`counts.total_counts=11`、`collapsed_counts=4`。匿名只能看到计数，不能看到评论正文。五种 `limit/order_by/status` 组合结果一致，回执见 `work/evidence/zhihu-variant-1692/`。
- 问题 `19550225` 的 `/api/v4/questions/<id>/comments`：HTTP 403，错误 `code=40353`、`need_login=true`，跳 `account/unhuman` 登录页。回执 SHA-256 `6aa8664ee2bc44df0935c06e4eb1c78753d84059729d2731e5f5e3994d1f1fd4`。
- `/api/v4/articles/<id>/comments` 直接 404。

因此表格中“部分问题/文章评论 403 或空”应精确分成：问题 403 需登录；文章 v5 匿名返回空数组与计数；只有回答评论有实际正文。

## 微信公众号：文章正文可读，评论接口进入验证页

公开文章 `https://mp.weixin.qq.com/s/hz9JXtJeUPRfUGzfD-pZuA` 的匿名 HTML 可解析出 `biz=Mzg5Mjc3MjA5Nw==`、`appmsgid=2247495239`、`comment_id=4520446507472535553`，说明需要的参数都在公开页面里。原始 HTML 4,931,084 字节，SHA-256 前缀 `6117d431918faba6`。

按公开文档构造 `https://mp.weixin.qq.com/mp/appmsg_comment?action=getcomment&scene=...&__biz=...&appmsgid=...&idx=1&comment_id=...&offset=0&limit=100`，`scene=0/1/2` 都返回 HTTP 200 的“验证”HTML（2,138 字节，SHA-256 `068d9ab18cbfcf8b5ad8370acd5d98eb6fd79f050f01896f1bf1524a160c5134`），不是 JSON 评论。改用直连 iPhone UA、桌面 UA 和代理 MobileMicroMessenger UA 仍是同一验证页哈希。没有输入验证码、没有读取会话，评论正文维持不可得。

## 结论

本轮没有新的可读来源；价值在于把“可能有免会话评论接口”的候选逐条实测关闭，防止后续把计数或验证页误当成评论正文。知乎回答评论继续可用，微信公众号文章正文继续可用，两者的评论仍是有界或不可得。
