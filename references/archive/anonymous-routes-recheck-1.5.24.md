# 1.5.24 无需人工操作的路线复核

用户选择：不再登录、不使用 Cookie/登录态或任何需要本人操作的路线。以下结果均为匿名实测。

| 尝试 | 实测结果 | 结论 |
| --- | --- | --- |
| Reddit 公共 CORS 代理 | allorigins/codetabs 522，corsproxy 403 | 不能替代被拦截的 `.json` |
| 小红书浏览器自签名评论请求 | `window._webmsxyw` 可生成 `X-s`/`X-t`，请求 edith 评论接口返回 461 | 仍需验证码，不绕过 |
| Instagram 匿名页内 fetch | `/api/v1/media/<id>/comments/` 返回 200 但正文是登录 HTML | 评论仍需登录 |
| Facebook 评论插件 | `plugins/comments.php` 返回 19799 字节空壳，浏览器渲染后文本 0 | 不提供匿名评论 |
| Reddit embed | `embed.reddit.com` 显示“查看 42 条评论”，但评论树不在嵌入页 | 归档并集仍是可用匿名路线 |
| X / Facebook / 微博 / Tumblr 持久化配置 | 无可用登录态或跳登录页 | 本轮不启用 |

保留的匿名可用路线不变：微博 AJAX 双排序 1000 页上限、B站 376/378、TikTok 新加坡出口镜像、YouTube 108 条评论、Tumblr 规范路径、Facebook tier0 + 公共阅读器、Reddit 归档并集、贴吧 aiotieba、抖音 web API 样本、X 公开搜索/时间线/conversation。
