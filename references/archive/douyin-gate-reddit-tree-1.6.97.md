# 抖音回复门与 Reddit 公开树（1.6.97）

本轮新增两条匿名接口级证据，不登录、不读取 Cookie/令牌/profile、不绕验证码、不轮换身份。

## 抖音：回复展开按钮不发匿名回复请求

回执：`work/evidence/douyin-reply-gate-1697/douyin-reply-gate-result.json`，SHA-256 `608a510d849d532f18bd7716de6165ceb53bba6d20f5c4dc08707d2dd1ef4ccb`。目标为公开视频 `https://www.douyin.com/video/7387714210857372940`。

全新匿名浏览器里页面检测到 4 个 `button.comment-reply-expand-btn`，可见“展开5条回复”等按钮，同时存在登录互动层。普通桥接点击在 45 秒后超时，页面仍显示登录层；随后用 DOM `click()` 触发同一按钮，也没有产生任何 `/aweme/v1/web/comment/list/reply/` 请求。观察到的 3 个请求全部是公开主评论 `/aweme/v1/web/comment/list/`。展开按钮数从 4 增到 9 是主评论继续加载的结果，不是回复树展开。

适配器只保存请求路径、计数与路径摘要；`msToken`、`webid`、`uifid`、`s_v_web_id` 等查询值和请求头值都不落盘。结论仅适用于当前匿名页面：子回复公开内容没有可触发的匿名 RPC，结果 `complete=false`，不把主评论内嵌的少量子回复写成完整树。

## Reddit：当前出口下 Redlib 匿名树可读

回执：`work/evidence/reddit-redlib-1697/reddit-redlib-jina-result.json`，SHA-256 `f0d5f43ebd13314d3c141322b1b02beb0798f7dc48a74058ed4c97d8a6fbc66b`。目标 `/r/AskReddit/comments/1y0p9m9/`，经官方实例列表选中 `https://redlib.zanity.net`，通过公共 Jina Reader 读取匿名页面。

页面提示 78 条评论，解析到 73 个唯一节点、32 条父子边、最大深度 5。其余实例多数返回真人验证或空页，`redlib.r4fo.com` 返回 422。73 与 78 的差额没有匿名证据解释，不能据此声称全量；结果仍标 `complete=false`，提示数只作覆盖线索。

复用命令：`research_reddit_redlib_jina.py --path /r/<sub>/comments/<id>/ --output-dir <目录> --proxy http://127.0.0.1:7890`。实例可用性随社区镜像变化，每次都要读取当前实例列表并保留原始回执。
