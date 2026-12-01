# 1.6.26 微信公众号正文与新增边界

`scripts/research_wechat_mp_article.py --url <mp.weixin.qq.com/s/<id>> --output-dir <目录> [--proxy ...]` 匿名请求公开微信文章页，从 `og:title` 与 `js_content` 节点提取正文，保存 `article.txt`、`page_head.html` 与完整页面 SHA-256。线上文章 `hz9JXtJeUPRfUGzfD-pZuA` 读到标题「两万字长文，读懂人形机器人强化学习运动控制：42篇论文搭起的算法圣经」和 30711 字正文；第一次短响应只有约 17KB 的壳，适配器会以 `shell_detected` 与空正文记录，不把它写成文章。

搜狗微信索引仍只能给出标题、摘要、公众号名和时间。结果里的 `/link?url=...` 是混淆参数，匿名直连进入 antispider；本轮未解码、未提交验证码。公开文章 URL 可来自搜索引擎索引或用户提供的公开链接，找到链接后再用本适配器读正文。评论、点赞和阅读数不在适配器范围内，结果一律 `complete=false`。

京东：在全新匿名浏览器里用页面自身脚本点击「评价」并点击「加载更多」，`#commentFloor` 仍为空；这与 `comment_getCommentList` 业务码 601 一致。快手：全新匿名浏览器打开公开短视频页返回 `{"result":2,"error_msg":null}` 且无 comment 节点；未读取 Cookie 或浏览器 profile。证据在 `work/new-sources-20261119/boundary-1626`。
