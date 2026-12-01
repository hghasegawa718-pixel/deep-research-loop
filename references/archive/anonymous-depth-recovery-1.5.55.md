# 2026-11-18 Tumblr / 微博替代入口复核（1.5.55）

约束：匿名、公开、无需人工操作；不读 Cookie/登录态/profile，不绕验证码，不轮换身份。

## Tumblr

通过本地代理 `http://127.0.0.1:7890` 可以连通 `www.tumblr.com`，但以下三条路径对已验证存在的 post ID `802394382071365632` 都返回 404、`Not found.` 页面：

- `/oembed/1.0?url=<post>`
- `/services/oembed?url=<post>`
- `/post/<id>` 裸路径

因此 oEmbed 不能用来解析裸 post ID；继续用 `research_tumblr_resolve.py` 的公开索引路线和 `<blog>/<post_id>` SSR 正文。

## 微博

同一代理下 `m.weibo.cn/detail/5352434046339577` 与 `/status/5352434046339577` 都返回 200、9606 字节的 JS 外壳，正文里没有“评论”或 `hotflow` 标记；匿名评论仍需走现有 hotflow / PC AJAX / 旧版分页接口，HTML 外壳不能补上更深层评论。

证据：`work/social-platform-audit-20261118/anonymous-boundary-recheck-1555.json`。这些是当时环境的阴性结果，不代表平台永久策略。
