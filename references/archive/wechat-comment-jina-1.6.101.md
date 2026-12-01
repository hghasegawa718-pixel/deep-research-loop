# 微信公众号评论 Jina 边界（1.6.101）

新增 `scripts/research_wechat_comment_jina.py`。公开文章页自己发出的 `mp.weixin.qq.com/mp/appmsg_comment` 端点只带公开标识（如 `appmsgid`、`comment_id`、`idx`、`__biz`），适配器把这些端点经公共 Jina Reader 读取，记录真实 JSON 回执；不读取 Cookie、key、pass_ticket 或其他登录状态，也不解验证码。

## 实测

来源回执中的公开文章 `https://mp.weixin.qq.com/s/hz9JXtJeUPRfUGzfD-pZuA` 曾自行请求 `getcomment`、`getsegment`、`getextracomment` 三种动作。经 Jina Reader：

- `getcomment` 返回 HTTP 200，正文为 `{"base_resp":{"ret":-3,"errmsg":"no session"},"ret":-3,"errmsg":"no session","cookie_count":0}`。
- `getsegment` 与 `getextracomment` 返回同样的 `ret=-3 / no session`。

适配器结果 [wechat-comment-jina-result.json](../../work/evidence/wx-comment-jina-1701/wechat-comment-jina-result.json)，SHA-256 `ccc1dd777677baa24a6a156ca6390d4fecd0c0e7722ccc96feef434873c53708`；Reader 原始正文 SHA-256 `ec0b8d820c2d3bec5f1ff037886cce43bb15cfd91f1a102f21cf4720e53429f3`。`no_session=true`，`complete=false`。

## 边界

这条路线把此前的验证页结果细化成接口级 JSON：`no session` 明确表示当前匿名 Reader 请求没有微信会话。适配器只接受 `mp.weixin.qq.com/mp/appmsg_comment` 的三种只读 action，不重试、不换身份、不把公开计数当评论正文。正文可读的已知文章仍由 `research_wechat_mp_article.py` 负责；评论在匿名前提下保持不可读。
