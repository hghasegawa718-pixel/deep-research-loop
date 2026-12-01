# 1.4.2 平台障碍深挖与微博子回复突破

本页记录 2026-11-17 在 1.4.1 之后用 REA、mitmproxy、APIReGen 与 Agent Reach 对剩余障碍的继续复核。范围限公开、只读内容；不保存 Cookie、令牌、Cookie 文件或浏览器配置，不绕验证码、不轮换身份、不绕过地区限制。每条结论只对应实际取得的回执，网络未通就记为未通。

## 本版真实突破：微博完整子回复路径

- REA：`capture_browser_scenario` 点击“展开子回复”定位到访客流程，保留证据 ID `ev_70dff9ad4182528a83f861a097ffcbd35cefa72ae884d5a3d77abdf4e5e9485c`；证据包 `work/social-v130/deep-reverse-142/rea/evidence-bundle-1.4.2.json`（589,326 字节，2 条记录，0 个未知项）。
- mitmproxy：抓取 `captures/weibo-child3.flows`（2,435,536 字节，99 条 flow），脱敏副本 `weibo-child3.sanitized.flows`，HAR `weibo-child3.har`（3,291,765 字节，99 条 entry）。日志原文含 `GET https://m.weibo.cn/comments/hotFlowChild?cid=5366154000 HTTP/2.0`。
- APIReGen：解析该 HAR 得到 `apiregen/recon.txt` 与 `apiregen/model-output.txt`，其中列出 `path_template: "/comments/hotFlowChild"` 与 `path_template: "/comments/hotflow"` 及访客端点。
- 适配器：`scripts/research_weibo_comments.py` 新增 `HOTFLOW_CHILD`、`--include-replies` 下的 `--max-child-roots`，输出 `child_comments` 与 `child_requests`，子回复上限沿用 `--reply-limit`。子请求失败单独记账，不影响根评论结果；Cookie 仅存进程内存，结果中 `cookie_values_persisted: false`。
- 线上实测：`work/social-v130/deep-reverse-142/live-weibo-child/weibo-comments-result.json`，`status=ok`、20 条根评论、4 条内嵌回复、5 条子回复、2 次子请求全部成功、`anonymous_visitor_used=false`。这是有界子回复，不声称完整树。

## 其他平台的本轮实测

- 小红书：REA 搜索场景保留证据 ID `ev_878e337a69da1d225bac1a5160337e2769f40b7311493350d1585234eb5eae8a`，200 条事件保留、135 条因上限丢弃。DOM 是搜索外壳并含验证码脚本，没有可读笔记正文。Agent Reach 搜索返回 `login_required` / `NEED_LOGIN`（登录墙）。结论：原生会话仍受阻，不冒充已读。
- X：REA 导航 `x.com/search` 与 `/home` 均为 `net::ERR_NAME_NOT_RESOLVED`，发生在初始状态采集前，未产生保留证据 ID，不能当作 REA 能力失败。Agent Reach 搜索返回 `NEED_LOGIN`（缺少 `ct0`）。单帖公共 syndication 元数据后备仍保留，但原生搜索与主页时间线未通。
- Instagram：REA 导航 `explore/tags/ai` 为 `net::ERR_CONNECTION_TIMED_OUT`，无保留证据。Agent Reach 搜索 45 秒 `TIMEOUT`。原生会话与搜索仍受阻。
- TikTok：REA 导航 `search?q=AI` 为 `net::ERR_CONNECTION_TIMED_OUT`；端口探测可达，但此前 REA 与公开 oEmbed 都复现同一视频跳转地区说明页。当前地区限制未解除，不把媒体接口当作站内搜索或评论覆盖。
- Tumblr：REA 导航 `search/AI` 为 `net::ERR_CONNECTION_TIMED_OUT`；HTML 真人验证此前已确认。第一方 `/rss` 仍是有边界后备，`research_tumblr_public.py` 保留。
- 微博访客验证：本轮子回复实测无需匿名访客引导；`--visitor auto` 仅在遇到访客拦截时启用匿名引导，不读用户凭据。
- 完整回复树：微博、B站、YouTube 已分别有有界子回复参数；其余平台的展开回复未在本轮取得完整证据，仍按部分覆盖登记。

## 工具使用与边界

- REA：2 个保留场景（微博子回复点击、小红书搜索），证据包见上；失败的导航只有部分观察，不虚构证据 ID。
- mitmproxy：99 条 flow 的抓取、脱敏与 HAR 导出，原始抓取与 HAR 只在本地工作目录，不进入插件包。
- APIReGen：从该 HAR 生成端点目录，用于确认 `hotFlowChild` 路径，不把端点发现等同于内容已读。
- Agent Reach：X、小红书、Instagram 三次线上搜索区分 `login_required` 与 `TIMEOUT`，不自动重试、不登录、不绕过。
- 网络复测：x.com、www.instagram.com、www.tumblr.com 443 不可达；www.tiktok.com、www.xiaohongshu.com、m.weibo.cn 443 可达但会话/地区状态如上。

## 离线验收

`tests/test_reply_depth_142.py` 用合成响应覆盖：仅 `--include-replies` 才请求 `hotFlowChild`；`data` 为列表与 `{"data": [...]}` 两种形状；`--max-child-roots` 限制请求数；子请求失败记账且根评论保留；结果不持久化 Cookie 或令牌。全部 58 个候选测试通过，其中本版新增 5 个。
