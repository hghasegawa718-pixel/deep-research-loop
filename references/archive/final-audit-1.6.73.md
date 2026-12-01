# 1.6.73 最终审计：新接口级边界证据（无新覆盖）

本轮对表中仍未突破的项做了新一轮联网搜索与接口级实测，全部在不登录、不读取 Cookie/令牌/浏览器 profile、不绕验证码、不轮换身份的前提下完成。没有新的匿名覆盖，因此不声称任何平台限制被解除；所有样本继续 `complete=false`。

## 新增证据（assets/boundary-receipts-1.6.73/manifest.json）

- **微信公众号评论**：已知文章页 `var appmsg_token = ""`，即匿名访客 token 为空；`mp/appmsg_comment?action=getcomment` 返回"请在微信客户端打开"验证页（含 `WeixinJSBridgeReady`）。这证明匿名路线不是参数取错，而是接口要求微信客户端会话。搜索到的替代方案（DataXAPI、Scavio 等）均为付费数据服务，无密钥且不在包内。
- **Reddit 官方 RSS 与 JSON**：对真实帖子 `1y0p9m9` 做三种入口实测。直连 `.rss` 超时；经 Jina 镜像 `.rss` 返回 HTTP 200 但正文为 404 Not Found；`.json` 经镜像返回 403 "blocked by network security"。同一帖子的 Arctic Shift `comments/tree` 匿名返回 36 条 `link_id` 匹配的真实评论，确认公开归档仍是当前唯一可行的匿名评论树来源。
- **Tumblr 裸 post id**：`www.tumblr.com/oembed/1.0?url=.../post/<id>` 直连超时，经 Jina 镜像 403；以 `site:tumblr.com/post/<id>` 查 Bing，直连与镜像均 HTTP 200，但结果中没有对应规范 blog 路径。裸 `/post/<id>` 解析缺口未被解除。
- **Invidious 实例 API 直连**：实例列表可达（10 个实例），但四个 HTTPS 实例的 `/api/v1/videos/<id>` 在本机出口全部超时；只有经 Jina 镜像可用，这一已封装路线是 1.6.72 YouTube 父子树的依据。

## 结论

本轮没有可封装的新匿名路线，产生的是排除性证据：微信公众号评论、Reddit 官方端点、Tumblr 裸 post id 的不可得性从"旧结论"更新为"本轮真实 ID 的接口级读数"。所有原始响应字节、SHA-256 和分类见回执 manifest。
