# 2026-11-18 安装后复核与登出态 GraphQL 边界（1.5.59）

约束：匿名、公开、无需人工操作；不读用户 Cookie、令牌、profile，不绕验证码/风控。

## YouTube 安装后复核

1.5.58 的默认预算安装后再次以默认参数实测视频 `LF9sd-2jCoY`：179 页、0 重试、**804 条唯一评论 = 688 根 + 116 回复**，与平台提示 804 完全一致。此前独立运行读到 803 条，差异来自评论窗口变化。即使数量一致仍标 `complete=false`，因为隐藏或删除的评论无法匿名判定。证据 `youtube-installed-verify-1559.json`。

## Instagram 登出态 GraphQL

公开页面和站点 JS 里能定位到 `PolarisLoggedOutDesktopWWWPostCommentsPaginationQuery` 的 doc_id `29066632289630283`、`after/first/media_id` 参数形状，SSR 也带 `end_cursor`。但站外用 doc_id POST `/api/graphql` 返回 HTML 登录外壳；页面内匿名 fetch 也只返回 HTML 登录外壳。正常站点请求还带额外匿名请求元数据，读取或重放这些 token 值超出当前约束，因此不实现这条路线。现有 SSR 适配器读到 10 条有界评论。LurkAPI 的免费工具入口有 Cloudflare Turnstile，未使用。

## RSSHub 公共实例

`rsshub.app` 的 X/Twitter、Instagram、微博、Reddit 路由本轮分别返回 403 或 404，无法作为匿名补充路线。

证据：`work/social-platform-audit-20261118/youtube-installed-verify-1559.json`、`ig-loggedout-graphql-1559.json`、`rsshub-public-1559.json`。
