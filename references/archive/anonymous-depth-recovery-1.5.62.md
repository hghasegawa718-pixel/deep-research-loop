# 2026-11-18 Facebook 粘贴链接修正与匿名边界（1.5.62）

约束：匿名、公开、无需人工操作；不读用户 Cookie、令牌或 profile，不绕验证码或地区限制。

- Facebook：`m.facebook.com` 现在会 302 到带 `_rdr` 的桌面页面，但公开线程仍可匿名渲染。此前只支持 `--comment-id`；直接粘贴带 `?comment_id=<root>` 的公开 permalink 时，适配器把 query 规范化掉，导致读到 0 个目标根评。新增 `comment_ids_from_url()`，从粘贴的 URL 读取数字 comment_id；显式 `--comment-id` 优先。线上验证：1 个目标根评、3 条回复、10 条其他可见评论，仍是有界样本。
- 抖音：同一视频在 30 步与 120 步滚动下都只触发 3 个同源 comment/list 页面（12–13 条评论，提示 152）。继续增加滚动步数不会扩大匿名窗口，没有使用签名重放或登录。

证据：`work/social-platform-audit-20261118/facebook-url-query-1562.json`、`facebook-urlquery-candidate-1562/facebook-mobile-replies-result.json`、`douyin-steps120-1562/douyin-native-scroll-result.json`。
