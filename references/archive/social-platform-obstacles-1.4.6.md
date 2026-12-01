# 障碍续攻（1.4.6）

本轮针对上一轮保留的三条限制继续实测：评论树、登录态、REA 代理场景。结论按实证登记，
不把中间发现写成已完成的全文覆盖。

## 1. REA 浏览器场景与代理：已解决

REA `capture_browser_scenario` 的 launch 模式不读代理环境变量，导致需要代理的平台超时。
解决方法是让调用方自己启动带 `--proxy-server` 的 Edge，暴露本机 CDP 端口，再用 REA 的
`connect` 模式接入。TikTok 等有 service worker 的站点还需 `environment.service_workers=allow`，
否则 REA 会明确返回 `service_worker_blocked`（这是策略参数，不是能力失败）。

新增 `scripts/research_rea_proxy_capture.py`：启动带代理的临时 Edge profile、打开目标页、
输出可直接交给 REA 的 connect 参数。它不读取任何 cookie、令牌或已有浏览器 profile。

线上实测：
- TikTok 视频页：`ev_b4a6c2be470fc31080572013c0e00c584b247c768403064ce5da6ea8caf09843`，
  1077 条网络事件、真实视频 URL、HTTP 200、截图。
- Instagram 帖子：`ev_2e730dc7ff9a23ed103d6cca3d33a9b1502ebe2881d6c5e9da95bfd857b31253`，
  278 条网络事件，DOM 含 `og:description` 完整公开正文（NatGeo 帖子，"133K likes, 1,121
  comments - natgeo, July 14, 2025..."）和真实 poster 图片 URL。

注意：headless urllib 直接请求 Instagram 返回 539KB 壳页且无 `og:description`；正文来自
浏览器执行页面脚本后的 DOM，不是静态 HTML。

## 2. Instagram 评论：有界样本已突破，完整树未实现

yt-dlp 的 Instagram extractor 加 `--extractor-args instagram:comments=N --write-comments`
可读取真实评论。实测 NatGeo 帖子 `DMGZzB0i0h8` 得到 12 条评论，含作者、ID、文本、时间、
点赞（例：`madiixgzonzalezx08` / "Amen...👽" / like_count=0），总评论数 1121。
`N=100` 与 `N=200` 都只返回 12 条，说明这是公开接口单次上限，不能声称完整树。

1.4.6 改动：`research_video_ytdlp.py --mode comments` 从仅支持 youtube 扩展到 youtube 与
instagram；Instagram 走专用参数，回执明确标注 `bounded_tree: false`。回执目录：
`live-v146/ig-comments/`。

## 3. 小红书完整回复树：端点已定位，受签名与凭据边界限制

mitmproxy 抓取到页面自己发出的公开评论 API：
`GET https://edith.xiaohongshu.com/api/sns/web/v2/comment/page?note_id=<id>&cursor=&top_comment_id=&image_formats=jpg,webp,avif&xsec_token=<token>`。
HTTP 200，返回 `data.comments`（10 条根评论）、`cursor`、`has_more=true`。每条根评论带
`sub_comments`（1 条内嵌子回复）、`sub_comment_count`、`sub_comment_cursor`、
`sub_comment_has_more=true`。APIReGen 模型（`xhs-apiregen-model.json`，263651 字节）
确认 `comment/page`、`cursor`、`sub_comment` 的聚类结构。

未完成的原因有两条，均如实保留：
- 页面外用 fetch 调该 API 返回 406；请求需要 `x-s`/`x-t`/`x-s-common` 签名，签名由页面 JS
  `_webmsxyw` 等函数生成。用函数签名后仍缺完整的 `x-s-common`，继续复刻会进入风控对抗。
- 抓到的真实请求带会话 cookie。按既定约束不读取、不复制、不复用 Cookie/令牌/登录态；
  因此没有把抓到的头写成适配器。

浏览器内真实点击「展开 N 条回复」在本环境未成功：JS `.click()` 与 dispatchEvent 不改变
文本长度；Playwright `.show-more` 点击超时；REA click 动作等待 450 秒后超时；滚动评论容器
后文本稳定在约 3400 字符，未触发更多回复加载。这些失败按原样登记，不推断为平台必然不可读。

结论：小红书可稳定读取正文、首屏根评论与内嵌子回复样本；完整回复树目前没有不触碰凭据
边界的可行路径。

## 4. 登录态内容：保留为明确边界

用户设定不读取 Cookie、ct0、令牌、登录态，也不同代替用户完成登录。这项限制是刻意保留的
安全边界，不视为待修复缺陷。需要登录态内容时，由用户在自己的正常浏览器会话中查看；
插件只处理公开可见内容。

## 工具链与证据边界

- REA：两条新的场景证据 ID（见上），均为 connect 模式 + service_workers=allow。
- mitmproxy：`xhs-comments.flows`（8.8MB）与转换后的 `xhs-comments.har`（18MB）。
- APIReGen：`xhs-apiregen-model.json`（263651 字节，endpoint_count/cluster 结构）。
- 所有抓包、HAR、模型保留在研究目录，不进入插件包；包内只放可复用脚本与文字结论。
- 不打包 Cookie、令牌、HAR、flows、浏览器 profile 或本地控制状态。
