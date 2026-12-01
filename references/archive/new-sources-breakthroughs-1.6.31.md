# 1.6.31 新来源匿名突破与边界

## 豆瓣小组子回复：已得到

移动端公开 `rexxar` 单条评论端点：

```text
https://m.douban.com/rexxar/api/v2/group/topic/<topic_id>/comment/<comment_id>
```

它返回 `comment.replies` 与 `comment.total_replies`，而评论列表端点只给根评论。2026-11-19 实测话题 `506062472`：

- 根评论列表 `comments?start=0&count=100`：33 条，`total=33`；
- 逐条请求单评论端点：7 条根带回复，合计 `total_replies=10`，实际读到 10 条子回复；
- 根与回复提示都与读数一致，`start` / `limit` / `reply_start` 参数被站点忽略；
- 每个响应保留原始字节和 SHA-256，输出 `douban-replies-result.json`，`complete=false`。

适配器：`scripts/research_douban_comment_replies.py`。

## 同轮接口级边界

- 知乎：`/api/v4/comment_v5/answers/<id>/root_comment` 与 `/api/v4/answers/<id>/root_comments` 都返回 403 `need_login` / `unhuman`；普通回答页返回 403 且带 `zh-zse-ck` 挑战字段；Jina 阅读器对该 API 连接超时。
- 快手：`www.kuaishou.com/graphql` 的 `__type` introspection 关闭；报错信息确认 `visionCommentList` 只接受 `photoId` 与 `pcursor`，`page` / `rootCommentId` 是未知参数；合法参数或无参数均返回 `Need captcha` 和 captchaSession。没有执行校验，也不保存令牌值。
- 京东：`club.jd.com/comment/productPageComments.action` 返回 444；`api.m.jd.com` 的 `productPageComments` 返回 `the current API does not exist`；`question.jd.com/question/questionList.action` 返回 GBK 壳页。
- 大众点评：`/ajax/bizrev/reviewlist` 旧路径 404；店铺页只有约 4.9 KiB 壳页，未读到评论节点。
- 高德：`/service/poiComment` 返回 `{"status":"8","data":"404 Not found!"}`。

以上均为新增接口证据，不把历史结论复述成新突破；所有适配器继续标 `complete=false`。

## 原始证据

- `work/new-sources-20261119/boundary-1632`
- `work/new-sources-20261119/live-1633`
- `work/new-sources-20261119/boundary-1634`
- `work/new-sources-20261119/boundary-1635`
- `work/new-sources-20261119/boundary-1636`
- `work/new-sources-20261119/boundary-1637`
- `work/new-sources-20261119/live-1638/douban_replies`
