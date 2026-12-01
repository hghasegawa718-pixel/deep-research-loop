# 1.6.34 新来源突破：知乎回答评论

此前用 `/api/v4/answers/<id>/comments?limit=...&orderBy=...` 请求知乎评论会返回 403 `need_login`。本轮读取知乎公开 Tardis 落地页自带的客户端脚本，发现页面自己用的评论请求形状：

```text
https://www.zhihu.com/api/v4/answers/<answer_id>/comments?order=normal&limit=10&offset=0&status=open
X-Requested-With: XMLHttpRequest
```

关键差异是 `order=normal`、`status=open`、`offset` 分页，以及 `X-Requested-With` 头；不需要登录、Cookie 或令牌。线上回答 `1993418784334177262` 的 `common_counts=6`，适配器读到 6 条；用 `limit=2` 分 3 页也能沿 `paging.next` 读完，所有原始 JSON 与 SHA-256 保存在 `work/new-sources-20261119/live-1649/zhihu_comments/raw/`。

适配器：`scripts/research_zhihu_comments.py --url <知乎回答URL> --output-dir <目录> [--limit 20]`。返回扁平评论，`reply_to` 是作者名而非经过验证的服务端父 ID，隐藏/折叠评论不在范围内。问题评论端点仍返回 403，文章评论端点没有返回 JSON，所以本轮只登记回答评论这一条路线，仍标 `complete=false`。

证据：`work/new-sources-20261119/boundary-1649`（Tardis 落地页、客户端脚本原件和请求片段）、`live-1649/zhihu_comments`。
