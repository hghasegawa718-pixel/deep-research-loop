# 2026-11-18 微博深挖默认参数（1.5.61）

约束：匿名、公开、无需人工操作；匿名访客会话仅在内存中使用，不读用户 Cookie、令牌或 profile，不绕验证码。

此前 `research_weibo_comments.py` 的默认参数只有 1 页热评、0 页旧版分页和 0 页 PC AJAX，远低于已验证可用的匿名窗口。线上同题对比：

| 配置 | 根评 | 提示总数 | 覆盖 |
|---|---:|---:|---:|
| 旧默认 | 665 | 13646 | 约 4.9% |
| 深挖参数 | 1996 | 13646 | 约 14.6% |

深挖参数读到 200 个 AJAX 页面（热度与时间双排序各 100 页）、2 页旧版分页，并额外读到 76 条回复、102 条子评和 56 条 AJAX 回复。更深层仍返回 `NEED_LOGIN`，因此 `complete=false` 保留。

新默认值：`--pages 5`、`--legacy-pages 2`、`--ajax-pages 200`、`--ajax-max-id-type 1`、`--flow both`，回复相关上限提高到 20。需要更 exhaustive 的匿名窗口时仍可显式传 `--ajax-pages 1000`，耗时会显著增加。没有登录、身份轮换或验证码绕过。

证据：`work/social-platform-audit-20261118/weibo-deep-defaults-1561.json`、`weibo-deep-defaults-1561/weibo-comments-result.json`。
