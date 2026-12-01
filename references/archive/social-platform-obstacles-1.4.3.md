# 1.4.3 X 公开 API 突破：搜索、时间线、单帖、thread 与回复树

本版用 REA、mitmproxy、APIReGen 三条工具链复核并落地 X 的公开只读路线。此前 X 原生搜索与主页时间线因 Agent Reach 缺少 ct0 返回 NEED_LOGIN，单帖 syndication 连接被重置；本版通过 FxTwitter 的公开 v2 API 取得真实正文，全程匿名、无凭据、无 Cookie。

## 真实突破

- 线上实测（2026-11-17，`work/social-v130/deep-reverse-142/live-x-public/`）：
  - `/2/search?q=OpenAI GPT&feed=latest`：code=200，10 条真实推文正文、作者、指标、日期、媒体计数与分页 cursor。
  - `/2/profile/OpenAI/statuses`：code=200，19 条主页时间线推文。
  - `/2/conversation/<id>?ranking_mode=recency`：code=200，含 status、thread 与 1 条回复，带 cursor。
  - `/2/search/users?q=OpenAI`：code=200，30 个公开用户资料。
  - `/2/trends?count=5`：code=200，5 条趋势。
  - `/2/status/<id>` 与 `/2/thread/<id>` 也在探测中返回 code=200。
- 适配器 `scripts/research_x_public.py`：`--mode` 支持 search/timeline/status/thread/conversation/users/trends；有界 count（1–100）、可选 cursor 分页；输出正文、作者、指标与回执；上游 code 非 200 分类为 failed；输出目录 marker 防重放；不读取或保存凭据、Cookie 或浏览器配置。
- 覆盖面：这是第三方公开镜像，搜索为尽力而为、窄查询可能为空；conversation 回复受服务 cursor 与排序限制，是有界回复树，不声称完整树。它补足了原生搜索、主页时间线和公开回复树，仍不等于登录态的 X 全部内容。

## 三条工具链证据

- REA：`capture_browser_scenario` 打开 `/2/search`，保留证据 ID `ev_53ee1dc21008f603ddbca9df34022f3a502a1abcc5606f1a9b18444e981fbcf8`，DOM 网络响应含真实推文正文。
- mitmproxy：`captures/fx-public.flows`（182,267 字节），经代理实际发起 5 类请求；转出 `fx-public.har`。
- APIReGen：`apiregen/fx-public-project/model-output.txt` 从 5 条公开 JSON 请求生成端点目录，含 `/2/search`、`/2/conversation`、`/2/profile/.../statuses` 等路径模板。原始抓取和 HAR 只在本地工作目录，不进插件包。

## 其余平台本轮复核

- 小红书：`edith.xiaohongshu.com/api/sns/web/v1/search/notes` 直连返回 404 page not found（缺签名与会话）；`www.xiaohongshu.com/explore` 返回 200 HTML，仍由既有公开浏览器路线处理。原生搜索会话仍未突破，不冒充已读。
- Instagram：embed 页、Tumblr oEmbed、TikTok embed 与 api.tumblr.com 在本机网络出口分别超时或被拒绝，未取得正文；保持既有受阻登记。
- 完整回复树：X conversation 为有界树；微博、B站、YouTube 保持各自有界子回复参数；其余平台本轮未取得完整树证据。

## 离线验收

`tests/test_x_public_143.py` 7 项离线测试覆盖 search/timeline/status/conversation/users/trends、分页 cursor、上游失败分类、输入校验与无凭据持久化。