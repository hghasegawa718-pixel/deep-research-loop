# 1.5.46 Instagram 访客 SSR 评论与边界复核

## Instagram SSR 评论

登出的公开帖子页在 Relay `__bbox` 脚本里直接带有 `xig_polaris_media.comments_connection.edges`。适配器在 `persist:false` 的全新 Edge 上下文中打开公开帖子，解析所有以 `{` 开头的脚本 JSON，收集 `pk`、`text`、`user.username/id`、`created_at`、`comment_like_count`、`parent_comment_id`、`child_comment_count` 和 `page_info.end_cursor`。

线上 `https://www.instagram.com/p/DfajF1zvsbl/` 得到 9 条评论，页面提示 `has_next_page=true`。与同帖 ZocialComment 100 条样本按 `pk` 去重，重叠 8 条、SSR 独有 1 条，合计 101 条唯一评论。SSR 页自身显示登录/注册提示，适配器如实记录 `login_wall_visible=true`。

同源 `/api/v1/media/<id>/comments/` 在页面上下文请求返回 HTML；页面 GraphQL 翻页请求返回 `1675002 Unauthorized logged out query`。因此本路线只是 SSR 有界样本，不能声称全量评论树，结果始终 `complete=false`。

## ZocialComment 数据修正

该服务返回的 Instagram 原生行用 `pk` 而不是 `id`，作者嵌套在 `user.username`。旧版适配器把这两个字段写成 null；1.5.46 改为按 `id`/`pk`/`strong_id__` 和 `user.username/id/pk` 提取。Facebook 等行的 `id`/`author_name` 继续优先。

## 微博更深层级复核

匿名访客会话下 `fetch_level=1` 仍可取根评论回复；把同一根评论改为 `fetch_level=2` 和 `3`，HTTP 200、`ok=1`，但 `data` 为 0 行。这不是更深的匿名窗口，不改微博现有上限。

回执：`work/social-platform-audit-20261118/ig-ssr-1900/`。没有读取用户 Cookie、令牌或 profile。
