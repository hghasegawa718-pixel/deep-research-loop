# 1.6.33 新来源突破：什么值得买公开评论 API

什么值得买文章页的 SSR 只给首屏 20 根评论。读取文章页自带的 Nuxt 脚本后发现公开端点：

```text
https://zhiyou.smzdm.com/web/article/ajax_comment_list
?channel_id=<页面内 channel_id>&article_id=<文章 ID>&sort=hot&root_id=0&limit=20&is_fold_comment=-1&with_atta=1&with_smiles=1&with_self=0
```

根评论按响应里的 `next_comment_id`、`next_sort_v2`、`next_self_id`、`next_has_fold_comment` 继续翻页；回复用同一端点传 `root_id=<根评论ID>`、`comment_id=<根评论ID>`、`sort=old`、`limit=50`。`limit=100` 会返回 `error_code=-1`，所以回复分页上限是 50。

线上文章 `apqv7447`：43 页读到 830 根评论，提示 `root_total=835`；19 个带子回复的根共读到 68 条回复，提示同样是 68。每条请求的原始 JSON 都保存在 `work/new-sources-20261119/live-1646/smzdm_comments/raw/`，结果文件记录端点、状态和 SHA-256，仍标 `complete=false`。

适配器：`scripts/research_smzdm_comments.py --url https://post.smzdm.com/p/<id>/ --output-dir <目录>`；`channel_id` 默认从公开文章页识别。不读取 Cookie、令牌或浏览器 profile，不绕验证码。

证据：`work/new-sources-20261119/boundary-1645`（页面和脚本原件及哈希）、`live-1646/smzdm_comments`。
