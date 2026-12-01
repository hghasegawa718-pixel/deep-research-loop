# 1.4.4 代理出口突破与 Tumblr 正文恢复

本版把「显式代理出口」加入公开读取路线，解决了此前多条障碍的真实根因：本机直连出口对 Tumblr、Instagram 等域名超时或被拒，而用户已配置本地代理（127.0.0.1:7890）但系统代理开关处于关闭状态，适配器又不支持代理参数，导致已开的代理无法被研究工具使用。

## 真实突破

- Tumblr：此前 REA 直连导航超时、HTML 触发真人验证。经显式 `--proxy http://127.0.0.1:7890` 后：
  - `research_tumblr_public.py --blog staff --proxy ...` 线上返回 `status=ok`、`proxy_used=true`、HTTP 200、428,344 字节、20 篇真实正文（含 "AO3 is down: a few safety tips"、"Premium just got better" 等），回执在 `deep-reverse-142/live-vpn/tumblr-rss/`。
  - 普通 HTML `https://www.tumblr.com/staff` 也返回 200，不再是验证页；`staff/tumblr/theverge` 多个博客第一方 RSS 均返回正文。
- 实现：`research_public_text.py` 的 `read_tumblr_public_rss(blog, proxy=None)` 用 `urllib.request.ProxyHandler`；`research_tumblr_public.py` 暴露 `--proxy` 并把 `proxy_used` 写入回执；`research_public_browser.py` 暴露 `--proxy` 并传给浏览器桥；`research_x_public.py` 已支持 `--proxy`。
- 浏览器桥 `assets/browser-bridge/pw.mjs` 支持 task.proxy，持久化与普通上下文都能用显式代理。

## 仍是真实障碍（不是工具问题）

- TikTok：`--proxy` 生效后浏览器确实连上 TikTok，但出口落在印度，视频页跳转 `/in/about` 并显示 2020 年印度封禁公告，`redirected_or_region_limited=true`。地区限制真实存在，不换出口地区就不读、不绕过。回执在 `live-vpn/tiktok-browser/`。
- 小红书：REA 在浏览器场景里被导向 `website-login/error` 且 `error_code=300012 IP at risk`。这是出口 IP 风险拦截，属访问限制，不使用轮换身份或 Cookie 绕过。
- Instagram：代理出口下 `www.instagram.com/?__a=1` 返回 201 空正文，原生会话仍未取得正文。
- X：本版代理能力与 1.4.3 的 FxTwitter v2 公开路线独立；X 的搜索、时间线、回复树仍由 `research_x_public.py` 提供。

## 工具链证据

- 直连与代理连通性对比：直连 `www.tumblr.com`、`www.instagram.com`、`www.tiktok.com` 超时，`api.tumblr.com` 连接被拒；经 7890 代理后 Tumblr HTML/RSS、TikTok 页面、Instagram 均可建立连接。
- 代理使用完全由用户显式提供，不读取系统 Cookie、登录态或凭据；每条回执带 `proxy_used` 便于审计。

## 离线验收

`tests/test_proxy_144.py` 3 项测试覆盖：代理 URL 校验与 ProxyHandler 注入、默认无代理行为、CLI 把 proxy_used 写入汇总。