# 1.4.1 社交平台障碍复核

本页记录 2026-11-17 用 REA、mitmproxy 与 APIReGen 对剩余障碍的实际复核。范围限公开、只读内容；不保存 Cookie、令牌、Cookie 文件或浏览器配置，不绕验证码、不轮换身份、不绕过地区限制。

## 工具链证据

- REA：10 个 `capture_browser_scenario` 场景，证据包 18,387,029 字节、10 条记录。证据 ID：`ev_03a19b4c37049f1c755dac0f9ed946c8a4ed3d0784e924f9bb03ff0842981354`（TikTok）、`ev_2b2310cada8ec4edb03622aedfce1a2664a22e65ac7659ac9accd31792d81d0f`（微博）、`ev_46ec050f74f344732a10f7de04d149fdee5ad89ca6a592f02eb0be0796547b27`（X/Reddit 批次）、`ev_7fb8fd358f4e69150da64e3e518e194843074f6d02a2902306fd821befaf60e6`（小红书）、`ev_845d31ac16bb544cbbfbfa09ab8bb8e9b0d1299a608ec7bc1744a90f67b17dbf`（YouTube）、`ev_a876c7edc09eebdd2307caded841ac402e376560216341e41daa57cab16ecbf4`（Tumblr）、`ev_caf69ccbc37dff4064435faca2e2e202fcc5ab76061dae659681511d957bdd9a`（B站）、`ev_fc3a4094d3eceaa249c1c45f47720fa2208a248604e846025b313a5273073357`（Instagram）。
- mitmproxy：519 条 flow，脱敏后导出 HAR；Cookie、Authorization、代理认证、CSRF 和令牌值已删除。
- APIReGen：519 条来源、52 个域名、318 个端点簇。

## 本版真实突破

- 微博评论：`m.weibo.cn/comments/hotflow` 配移动端公开头实测 HTTP 200，返回 632 条总数首屏 20 条，`comments` 字段带内嵌子回复；已由 `research_weibo_comments.py` 有界读取，ookies 不落盘。匿名访客引导只在访客拦截时启用且仅存内存。
- B站子回复：未签名 `x/v2/reply/reply` 实测 HTTP 200 且取到 3 条子回复；`research_bilibili_comments.py --expand-replies` 有界展开根评论的子回复。WBI 重签在本环境返回 -403，保留为受限路线，不冒充成功。
- YouTube 回复：`research_video_ytdlp.py` 按 yt-dlp 官方 `max_comments=total,parents,replies,replies_per_thread` 与 `max_comment_depth` 增加有界参数；本环境 yt-dlp 网络超时，参数由离线测试验收，线上状态如实记为未验证。
- Tumblr RSS：`research_tumblr_public.py` 暴露第一方 `/rss` 读取；本环境直连和浏览器桥均网络超时，REA 场景此前已验证 RSS 可读。CLI 在网络可用环境可直接验收。
- Reddit：`research_reddit_public.py` 对普通帖子 `.json` 做一次有界尝试并明确分类 `NETWORK_SECURITY_CHALLENGE`、`VISITOR_REDIRECT`、`PLATFORM_BLOCKED` 或 `RATE_LIMITED`；不挑战、不登录、不绕过。

## 仍受限

X 原生搜索与主页时间线、小红书与 Instagram 原生会话、TikTok 当前地区限制、Tumblr HTML 真人验证、Reddit 网络安全挑战、部分平台完整回复树，均需用户本人正常登录、官方 API 审批或地区网络条件。这些状态在工作台与结果 JSON 中分开登记，公开索引、RSS、单帖元数据和浏览器可见页作为有边界的后备。
