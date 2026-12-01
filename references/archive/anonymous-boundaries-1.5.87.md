# 1.5.87 Instagram 公共阅读器评论并集

`scripts/research_instagram_jina_comments.py --url <公开帖子URL> --proxy ... --extra-sorts` 经公共 Jina 阅读器匿名读取 Instagram 帖子页的可见评论。`--extra-sorts` 合并默认页、`?sort=most_recent` 与 `?sort=oldest` 三个渲染，按公开 `c/<comment_id>` permalink ID 去重。线上 `DfajF1zvsbl` 得到 8 个节点，其中 8 个不在原匿名 GraphQL 并集里。

`scripts/research_instagram_comment_union.py` 新增可选 `--jina-receipt`，把这份有界回执并入原两源并集并单列 `jina_unique` / `jina_only`。同一测试帖并集从 2510 增至 2518 个唯一节点，平台提示 14725，`complete=false`。回执：`work/social-platform-audit-20261118/ig-jina-variants-1808`、`instagram-union-jina-1808`。

评论 permalink 单独打开仍返回登录页，不声称能展开回复树；保存前删除 CDN 签名参数与图片行，不写 Cookie、令牌或浏览器 profile。

本轮公共阅读器负面边界：Reddit `.json` 经 Jina 返回 403；小红书带 `xsec_token` 的公开笔记经 Jina 到登录页；抖音视频页经 Jina 只有标题和元数据，没有评论列表。三类都保留探测文本，不伪装成成功。