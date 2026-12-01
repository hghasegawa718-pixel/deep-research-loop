# 马蜂窝 SSR 与知乎评论接口边界（1.6.133）

本轮只使用匿名 HTTP GET 与公共 Jina 阅读器，未登录、未读取 Cookie/令牌/浏览器 profile、未绕验证码或切换出口。所有样本 `complete=false`。

## 马蜂窝：规范 SSR 路径可读正文，评论仍是两节点样本

- 适配器 `scripts/research_mafengwo_weng.py` 现在先请求公共阅读器上的规范 SSR 地址 `https://m.mafengwo.cn/mweng/wengdetailssr/weng?id=<id>`，失败时回退旧的 `/weng/detail?id=<id>`。线上笔记 `1738033707659078` 读得 4305 字节，SHA-256 `5356ddcdaaa0f6c87157b5d4dfa61c6e3f06a4f32600e45370bc121a1165e369`，正文可读，评论 2 条，页面提示「查看 26 条评论」。
- 直连同一 SSR 地址返回 HTTP 202、209 字节的 `probe.js` 验证壳；带 `x-respond-with: html` 的阅读器请求也得到同一验证壳。原始字节在 `assets/live-receipts-1.6.133/mafengwo-boundary/mfw-ssr-1133-*`。
- `pagelet.mafengwo.cn/poi/pagelet/poiCommentListApi`（公开 POI 评论参数形状）直连 403；阅读器镜像取回的仍是 403 文本。没有可用的匿名 POI 评论接口。
- `www.mafengwo.cn/poi/<id>.html`、`m.mafengwo.cn/poi/<id>.html` 和站内搜索在阅读器下都落到「Refreshing too often / Verification Code」验证页，直连为 202。这是真人验证边界，未尝试绕过。
- 在 SSR URL 上附加 `page=2`、`commentPage=2`、`comment_page=2`、`p=2`，阅读器仍返回同样的两条可见评论与同样的 26 条提示；公开参数不扩展评论窗口。原始回执在 `assets/live-receipts-1.6.133/mafengwo-boundary/mfw-ssr-paging-1134/`。

## 知乎：回答评论可读，问题/文章评论仍封闭

- `/api/v4/comment_v5/answers/<id>/root_comment` 匿名请求返回 403 `code=40353 need_login`（回答 `1993418784334177262`），阅读器镜像得到同一拒绝。原始回执在 `assets/live-receipts-1.6.133/zhihu-boundary/zhihu-v5-1134/`。
- `/api/v4/comment_v5/articles/<id>/root_comment` 对文章 `25824007` 返回 200，但 `data=[]`，同时 `counts.total_counts=248`、`paging.totals=248`，`edit_status.toast` 为「未登录用户」。旧形状 `/api/v4/articles/<id>/comments?...` 为 404。原始回执在 `assets/live-receipts-1.6.133/zhihu-boundary/zhihu-article-1134/`。
- 问题 `543841577` 的 `/api/v4/comment_v5/questions/<id>/root_comment` 与 `/api/v4/questions/<id>/comments?...` 都返回 403。原始回执在 `assets/live-receipts-1.6.133/zhihu-boundary/zhihu-question-1134/`。
- 已封装的回答评论路线不变：`scripts/research_zhihu_comments.py` 的 `/api/v4/answers/<id>/comments?order=normal&status=open` 仍能匿名读到公开窗口；本轮复核同一回答仍为 6/6 条。公开提示数不等于隐藏、折叠或审核中评论。

这些结果只描述本轮出口和时间的接口状态，超时或拒绝不等于永久不可用；任何读数都不写成完整树。
