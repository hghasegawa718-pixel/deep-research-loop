# 1.6.38 新增边界复核

知乎文章评论：对文章 `2062463440527136754`（公开提示 11 条评论）尝试 `/api/v4/articles/<id>/comments` 的三种参数形状，全部 HTTP 404。公开 Tardis 文章页只内嵌 `comment_count`，没有评论列表或评论请求脚本。因此知乎目前仍只有回答评论适配器可用。

B站动态评论：`x/v2/reply/main` 的 HTTP 412 在多分钟内持续，浏览器页面尝试也没有产生可用的评论响应。此前瞬时大读数没有原始回执，继续不登记。

证据在 `work/new-sources-20261119/boundary-1666/evidence.json`。未登录、未读 Cookie、未绕验证码或限流。
