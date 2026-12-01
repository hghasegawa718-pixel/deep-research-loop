# 匿名评论导出服务复核（1.6.120）

针对 Instagram 完整评论/回复树，检索到两个宣称免登录的公开导出服务，逐个读取公开页面和脚本后确认都不是可匿名使用的路线。

| 服务 | 观察 | 证据 |
| --- | --- | --- |
| Crawlfeed 免费网页工具 | `https://crawlfeed.dev/tools/instagram-comment-exporter` 页面声明免注册免登录，正常浏览器里显示 Cloudflare Turnstile；提交按钮保持「Checking your browser」，`cf-turnstile-response` 为空。未求解、未绕挑战。 | `assets/crawlfeed-licensed-1.6.120/receipt.json` |
| ExportComments | `https://exportcomments.xyz/export-instagram-comments` 营销文案写「no API key / no Instagram login」，但随页面交付的表单脚本把提交跳到 `/register?next=/export?url=<encoded>`，导出前必须先注册。没有发送匿名导出请求，也没有取得评论。 | `assets/exportcomments-boundary-1.6.120/receipt.json` |

这两条只是候选服务的接口级边界，不能推论其它套餐或其它服务同样不可用；在本插件的匿名约束下不把它们算作突破。Instagram 仍用 embed/索引/有界评论样本和授权补全规划，`complete=false`。
