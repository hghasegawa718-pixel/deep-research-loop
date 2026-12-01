# 障碍续攻（1.4.7）

本轮继续针对上一轮保留的三条限制实测，并把可复用的工具与边界写进插件。

## 1. Instagram 完整评论树：实测为登录边界

用四种独立方法交叉验证，结论一致：

1. yt-dlp 的 `_get_comments` 单次请求无分页；`extract_comments` 只是把生成器跑到
   StopIteration。12 条评论来自帖子页内嵌的 `comments_connection`，不是可翻页接口。
   `_download_json` 直接请求 `/api/v1/media/<pk>/comments/` 在本机返回 HTML 壳页。
2. 浏览器内 `fetch` 该 REST 端点也返回登录 HTML（413352 字节），不是 JSON。
3. REA `capture_browser_scenario` connect 模式（代理 Edge + service_workers=allow）抓到
   `ev_9a9dfd4ee744c2a44c081b76d03508eded8c5e6ad0a031cad6313ae37bfebe8f` 与
   `ev_67ff2ba3e318eaead60859b6da7659b29e49d3bc1b5f55dfb26a02287ff93aed`，
   页面自身使用 `POST https://www.instagram.com/api/graphql`。
4. 页面内 hook fetch/XHR 后重放，GraphQL 对评论类查询直接返回
   `{"errors":[{"message":"Unauthorized logged out query.","code":1675002}]}`；
   同时页面加载 `INSTAGRAM_FOR_WEB_LOGIN_INTERSTITIAL_QP` 登录提示。访客 DOM 有 12 条
   评论和「回复」文字，但没有可点击的「加载更多评论」控件。

修复：`research_video_ytdlp.py --mode comments` 移除了无效的
`--extractor-args instagram:comments=N`。yt-dlp 的 Instagram extractor 只接受
`app_id`，`comments=N` 是 YouTube 参数，对 Instagram 不生效。回执中的 limitation 明确
标注内嵌样本和 1675002 边界。

结论：Instagram 顶层正文、指标与有界评论样本可读；完整评论树在未登录状态不可用，
不再把无效参数当成可调上限。

## 2. 小红书评论树：匿名会话握手突破，评论落在验证码/风险边界

新增 `scripts/research_xhs_api.py`，并把 `xiaohongshu-cli 0.6.4`、`xhshow 0.2.0`、
`pycryptodome 4.5.0` 及依赖 wheel 封装进插件包。适配器只在本机生成匿名 `a1` 与
`webId`，调用站点自身的 `login/activate` 取得匿名 `web_session`，不读取任何用户 Cookie、
令牌或浏览器 profile。

实测：
- 仅 `a1`+`webId` 调 `/api/sns/web/v2/comment/page` 返回 `code -101 无登录信息`。
- 加入 `login/activate` 后 `get_note_detail` 可读，`note_card` 含标题、正文、作者、
  互动与图片；激活返回 `user_id` 与 `session`，并写入匿名 `acw_tc`/`web_session`。
- 评论和子评论在当前出口 IP 返回 HTTP 461/471 验证码；代理出口同样触发。适配器把
  461/471 分类为 `captcha_required`，300012 分类为 `ip_risk`，-101 分类为
  `session_required`，并把失败时的页数、根评论数与边界写进回执，不伪造评论。
- xiaohongshu-cli 本身提供 `get_all_comments`（cursor 自动翻页）与
  `get_sub_comments`（`root_comment_id` + `num`），在未被验证码拦截的网络上可继续取树。

浏览器侧同时复测：带代理和不带代理都跳 `error_code=300012 IP at risk`，这是当前出口
IP 的实时风控，不能据此断言站点永久不可读。此前已试过的点击展开、dispatchEvent、
滚动容器和 REA click 超时都不重复计入突破。

## 3. REA 代理场景与工具封装：已固化

REA launch 模式不读代理环境变量；`research_rea_proxy_capture.py` 启动临时 Edge 并暴露
CDP，REA 用 connect 模式接入，service worker 站点用 `environment.service_workers=allow`。
本轮 Instagram 再次验证该流程可用（见上）。所有运行时依赖以 wheel/归档形式放在插件
`assets/agent-reach`，不依赖用户主目录已安装的工具。

## 4. 登录态内容：仍是用户边界

X（ct0）、小红书/Instagram 原生会话、TikTok 当前地区、微博部分评论的访客验证、
Tumblr HTML 真人验证及平台完整回复树，凡需要用户登录态、验证码或账号身份的内容，
继续由用户在自己的浏览器会话中查看。插件只读取公开可见样本并如实登记边界。

