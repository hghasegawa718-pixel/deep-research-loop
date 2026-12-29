# 平台专项路由笔记（1.6.395 入口迁出）

匿名路线的逐平台经验。链接已改为同目录相对路径。

微信公众号文章评论若出现 `no session`，先确认页面里的 `pass_ticket`/`appmsg_token` 是否为空槽位并试普通 getcomment 查询形状；仍返回 `ret=-3` 时记录匿名边界，不写令牌值、不绕验证。

Instagram 子回复若发现新 Relay operation，先分别做直接执行和页内匿名会话重放；两者都返回 1675002 时记录匿名权限边界，不把它写成请求参数错误。

知乎问题评论复用 `research_zhihu_question_answer_corpus.py`，根评按 `paging.next` 翻到 `is_end`；遇到连续 403 不自动重试，可用 `--pause-seconds` 另起新目录做一次有意对照，仍失败就记录边界。

平台项的强制 Scrapling 关卡若因 `pywintypes` 缺失导致 MCP 启动失败，先升级到本版自动选解释器的 `research_scrapling_gate.py`，不得把工具环境故障写成平台边界。

Instagram 匿名读取先把 `research_instagram_anon_comments.py --max-pages` 加到 `CURSOR_EXHAUSTED`，再用 `research_instagram_igwatcher_replies.py` 补子回复，最后用 `research_instagram_comment_union.py` 去重；代理只作出口配置，端点不持久化，样本始终 `complete=false`。详见 [Instagram 匿名恢复](./archive/instagram-proxy-recovery-1.6.359.md)。

直连超时或 DNS 失败时，先运行 `scripts/runtime/research_public_egress_route.py --url <URL> --proxy <本机匿名出口>` 判断匿名出口是否可达；只有 `selected_route=proxy` 才把同一个代理传给已有平台适配器。代理只是出口配置，不读取 Cookie/令牌/profile、不绕验证码、不轮换身份；不可达时记录边界。详见 [匿名出口恢复](./archive/public-egress-recovery-1.6.358.md)。
X 的 Nitter 路线用 [按能力就绪探测](./archive/nitter-capability-readiness-1.6.223.md) 分别检查 timeline、search、status：RSS 用公开 feed-reader UA 与新鲜度 canary，挑战页记 `BOT_CHECK`，不能把时间线可用的主机当成搜索可用。
多查询搜索 RSS 同样使用 search 能力选路，并把已保存窗口做离线并集；[本轮并集](./archive/nitter-search-capability-union-1.6.224.md) 的 160 个状态仍是 `complete=false`。
Tumblr 裸 `/post/<id>` 用 [嵌入外壳边界](./archive/tumblr-bare-embed-boundary-1.6.225.md) 记录：外壳和 oEmbed 可读，正文不可读；令牌字段去敏保存且不作为凭据使用。
Facebook 公开视频已能匿名下载并读取[画面、字幕与音轨](./archive/facebook-video-media-1.6.226.md)；纯帖子页失败单独留证，结果保持 `complete=false`。
Reddit 视频绕开要求登录的站点 JSON/yt-dlp，由 Arctic Shift 公开归档定位 `v.redd.it` 媒体，再[实际下载并读取画面与音轨](./reddit-video-media-1.6.227.md)；签名值去敏，结果保持 `complete=false`。
文本回执中的公开图片也进入[强制媒体读取闭环](./zhihu-answer-images-1.6.228.md)；知乎 5 张图片已逐张查看，非 JSON 回执解析 bug 已修复。
本地生活与游记图片的 CDN 来源页已补齐，豆瓣 418 后[重跑成功并逐张查看](./local-life-images-1.6.229.md)。
大众点评榜单图与京东商品页视频也进入[强制媒体发现与读取](./commerce-media-1.6.230.md)，视频含音轨、抽帧与本地 ASR。
X/Nitter 回执中的公开图片与视频也完成[逐张查看](./x-nitter-media-1.6.231.md)，重复视频和无音轨边界均保留。
微信公众号正文图片的 `wx_fmt` CDN 路径也已[识别并实际下载查看](./wechat-mp-images-1.6.232.md)，失败阶段单独留证。
X 的公开检索新增 [XCrap 免密钥接口](./x-xcrap-1.6.233.md)：中文搜索、直接回复、时间线与线程均可匿名取得有界样本，检索到的视频实际下载并查看；UnifAPI 脚本端点 HTTP 402 的付费边界单独留证。
抖音子回复通过 [v2 端点与免密钥签名](./douyin-child-replies-sfkj-1.6.234.md) 匿名读到一层完整子回复；v1 空正文与更深层 0 条均单独留证。
TikTok 新增 [匿名签名评论/回复路线](./tiktok-signed-comments-1.6.235.md)：随包 MIT 签名器加一个固定代理，实测 431 条根评和 76 条回复，比旧回执多 14 条真实回复；直连超时与匿名窗口边界单独留证。
同一签名源新增 [视频与字幕强制读取](./tiktok-signed-media-1.6.236.md)：实际下载 540p MP4，读取 H.264/AAC、6 帧与 contact sheet、本地 ASR 和 37 段站内字幕，模型直接看帧后留语义观察；本地描述 URL 与单清晰度边界保留。
TikTok 评论接口在 `has_more=false` 后仍能接受显式 cursor，[固定游标扫描](./tiktok-cursor-sweep-1.6.237.md) 在测试视频读到 2483 条根评，比旧公开回执多 88 条；连续空窗才停，`--no-sweep` 保留旧行为。
Instagram 匿名 GraphQL 评论窗口不再被适配器的固定 30 页预算截断，[显式页预算](./archive/instagram-deep-cursor-1.6.238.md) 实测 146 页、2474 条唯一评论；TikTok [20 步游标边界](./archive/tiktok-step20-boundary-1.6.238.md) 确认零新增且不再重复该实验。
1.6.239 修正 Instagram 限制描述：`child_comment_count` 字段存在但在 2474 个节点中全部为 `null`，匿名 [子评论 REST 探测](./archive/instagram-child-anon-1.6.239.md) 302 到登录页；B站 [PN 尾部探测](./archive/bilibili-pn-tail-1.6.239.md) 在显式 PN 85–160 上零新增。
Instagram 访客页点击回复只触发动态对话/登录插页，[接口级边界](./archive/instagram-loggedout-reply-expansion-1.6.226.md) 说明子回复为何仍不可读；站点生成的匿名标识已去敏。
QQ 频道[匿名子回复分页](./archive/qq-channel-next-page-replies-1.6.282.md)用官网公开字段和 guest service_type=1 翻完可见根的回复。后续[覆盖闭合](./archive/qq-channel-coverage-1.6.319.md)确认 `totalNum` 统计根评加全部回复：两篇公开帖的 13+52=65 与 3+4=7 都与提示相等，每个根的 `replyCount` 也对齐，适配器输出 `coverage_closed`，逐项对齐的帖子标 `complete=true`，不推断隐藏或未展示内容。
什么值得买公开评论接口按游标翻到尽头后，835 根评与 68 条回复闭合服务提示的 903 个节点；[全量闭合](./archive/smzdm-full-tree-1.6.320.md)新增 `coverage_closed`，空文章不会误报；逐项对齐的文章标 `complete=true`。
携程评论先用星级、排序、折叠和 sourceType 分区把 4489 条提升到 6288 条；[公开语料闭合](./archive/ctrip-public-archive-closure-1.6.324.md)再合并同一资源的公开快照，新增 988 个根评论和 41 个回复 ID，根评论并集 7276 条并超过 6831 的未分区公开提示，匿名公开可达语料标 `complete=true`。站点全站计数、隐藏评论和登录树仍排除；whaleguard 与 SSR 变体回执保留实际边界。

