# 1.5.19 平台缺口续攻与边界

## 新增实测突破

- TikTok：`research_tiktok_comments.py` 把公开镜像页数上限提高到 60、总量上限提高到 3000，并对重叠 cursor 返回的同 ID 评论去重。对视频 `7304809083817774382` 实测原始 2656 行、2419 个唯一 ID、47 条回复，服务提示 2750；2600 至 3000 的后续 cursor 返回空批次，说明匿名镜像窗口已经耗尽。证据：`work/social-platform-audit-20261117/retries/tiktok-full-2957-1517/tiktok-comments-result.json`。结果仍标 `complete=false`。
- B站：1.5.18 的 WBI union tree 继续保留。fresh visitor session 只记录匿名 cookie 名称，不保存值；363/376 节点仍是有界窗口。
- 小红书：匿名点击“展开回复”并重新提取 DOM，读到 10 主评和 10 回复；排序方向或原生 API 仍无法突破 IP 风险与登录墙。
- Tumblr：正序与逆序 `mode=replies` 都读到同样的 74 条 reply note（提示 96），说明差额不在匿名可翻页窗口内。
- 抖音：fresh probe 重新确认 5 条主评、1 条嵌入回复、提示 6；独立 reply endpoint 超时。
- Facebook：随附 `fb` CLI 明确说明 tier 1 需要已登录浏览器的两个 Cookie，tier 0 是匿名上限；实测 tier 0 与 tier 1 未登录均只读 10/686 条评论。

## 仍未解除的边界

- X 关注流与受保护推文、微博更深层评论、小红书原生会话、Instagram 完整评论树、Facebook 评论续页和回复树、Tumblr 私密博客/完整嵌套、Reddit 实时完整树仍要求登录态、本人验证码或授权数据服务。
- 所有评论/回复适配器继续标 `complete=false`，平台提示总数只是 hint。插件不读取用户 Cookie、令牌、登录态或 profile，不绕验证码，不开付费接口。
- REA/mitmproxy/APIReGen 只用于公开页面与自制模拟的 DOM、网络和接口结构证据；不能提供可用的用户会话，也不把捕获令牌写进包。
