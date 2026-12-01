# 1.5.86 Facebook 公开回复样本与边界

`scripts/research_facebook_jina_comments.py` 经公共 Jina 阅读器匿名读取一个公开 Facebook 帖子。线上 NASA 公开帖 `1587860636042640` 的一次成功读取得到 13 个节点：10 个根评论样本、3 个带 `reply_comment_id` 的回复样本，平台提示 686 条评论，`complete=false`。回执目录：`work/social-platform-audit-20261118/fb-jina-adapter-1758`。

阅读器在同一帖上还返回过 `This page isn't available right now` 和跳登录页两种状态。适配器分别记为 `reader_page_unavailable`（一次有界重试后停止）和 `login_wall`，不把失败页当空评论，也不绕登录。公共回执保存前删除 `__cft__`、`__tn__` 签名参数和 blob 链接，只保留正文、作者、时间标签和公开评论 ID。

回复树仍是“Most Relevant”过滤后的有界样本，不能由 13 个节点推断 686 条评论；完整反应与嵌套回复树仍需要登录或授权服务。