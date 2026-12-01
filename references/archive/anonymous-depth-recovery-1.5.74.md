# 1.5.74 Instagram 公开匿名子回复

Instagram 登出页的 `PolarisLoggedOutDesktopWWWPostChildComments_comment` 只包含 `child_comment_count`，点击「View all replies」只弹登录意图框。同一公开站点的访客组件另有公开的只读接口：`/api/post-full?code=...` 返回媒体 ID，`/wp-json/igw/v1/comments?media_id=...` 返回带 `reply_count` 提示的主评与游标，`/api/comment-replies?media_id=...&comment_id=...` 返回真实子回复及游标。

请求只带访客组件自己发放的短时公开页面令牌计算的 `X-IGW-Sig`，并如实发送 `X-IGW-TS=e=noload`。没有登录、用户 Cookie、浏览器 profile、验证码或 Turnstile 通过值；令牌与签名只在内存中，不写回执。

实测公开帖 `DfajF1zvsbl`：主评游标连续 16 页读到 229 个唯一评论；两条带回复提示的评论分别取到 4/8 与 1/4 条子回复，证明匿名公开回复确实存在。随后短时间密集探测触发服务 HTTP 403，适配器按真实回执停止，不轮换身份或重试绕过。结果全部有界，`complete=false`，提示数只作线索。

证据：`work/social-platform-audit-20261118/igwatcher-replies-1819/`、`igwatcher-replies-1819b/`、`igwatcher-adapter-1574c/instagram-igwatcher-replies-result.json`。
