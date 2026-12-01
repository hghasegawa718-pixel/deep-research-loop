# deep-research-loop 1.x 版本历史（从 1.6.395 入口文件迁出）

> 2.0.0 起入口 SKILL.md 只保留路由规则；以下为原入口逐字保存的历史段落，链接相对 references/ 需去掉前缀 references/。

## 版本与历史
1.6.385 视频号匿名预览 API：新增 research_wechat_channels_preview_api.py，实测匿名 get_feed_info 可取得作者、正文、计数与 openFinderView 交接参数；11 个猜测评论端点均无评论行，web feed 交接页是版本更新外壳，原生评论仍为登录态边界；[边界说明](./archive/wechat-channels-preview-api-boundary-1.6.385.md)。
1.6.386 视频号有评论目标复核：对 commentCountFmt=35 与 1.2万 的公开目标重跑 Scrapling 78 方法全量矩阵，三条入口均 gate_passed，但只有元数据/扫码遮罩或版本更新外壳；匿名页无 WeixinJSBridge/IlinkJSBridge/WXU，原生评论协议需要微信客户端桥接与 h5AuthToken。修正零评论目标误判，新增 target_has_no_comments_hint；[边界说明](./archive/wechat-channels-preview-api-boundary-1.6.386.md)。
1.6.387 视频号原生评论连续复核：新增有评论目标 AYtAz05zXv 的 Scrapling 78 方法关卡，并对 finder-preview 前缀做 9 个同源请求；仍无评论行。JS 确认原生评论需 WeixinJSBridge 的 finderH5Auth/h5AuthToken；DataXAPI 与 SocialToAI 官方页面提供不需平台 Cookie 的授权补全路线，默认只规划。[边界说明](./archive/wechat-channels-native-comment-boundary-1.6.387.md)。
1.6.394 GitHub 经验复核：creatorhub 等仓库确认评论走微信 PC 页 `finderH5ExtTransfer`/`pc_findergetcommentlist`，需客户端页面或登录/Key；直接 POST 两个 CGI 均 Cannot POST。[回执](./archive/wechat-channels-github-experience-1.6.394.md)。
1.6.393 视频号分享链与 MCP 候选复核：sph 短链在各 UA 下只跳 finder-preview 且不带 token/eid；SocialDataX MCP 公开列出评论工具但未带 Key 调用返回 missing_api_key。[回执](./archive/wechat-channels-share-and-mcp-boundary-1.6.393.md)。
1.6.392 视频号评论 API 候选复核：OneAPI/TikOmni/DataXAPI 无授权均 401 或 400，公开 Worker 分别为登录态过期与 401 凭据要求，HiSocial 无匿名端点；[回执](./archive/wechat-channels-comment-api-candidates-1.6.392.md)。
1.6.391 视频号新鲜入口复核：用当前 dynamicExportId 构造 /web/pages/feed 并跑 Scrapling 78 方法关卡，全部跳微信更新页；/finder-preview/pages/feed 显示无法播放；原生 CGI 路径直接 POST 返回 Cannot POST。[回执](./archive/wechat-channels-fresh-route-gate-1.6.391.md)。
1.6.390 视频号匿名 SDK 方法清单与元宝 token 复核：公开 SDK 仅 `getFeedInfo`/`getProfileInfo`，无评论方法；GET 误用导致的 401 已纠正，POST 可取元数据，10 种评论变体无评论行；元宝匿名解析在全新浏览器里仍 401/无请求。[边界说明](./archive/wechat-channels-anon-sdk-inventory-1.6.390.md)。
1.6.389 视频号匿名评论入口复核：公开预览 JS 将评论交给 `WeixinJSBridge.openFinderView`；桥接记录确认原生评论 CGI 依赖客户端 `h5AuthToken`。Anon API 与 Apify 未授权读取均 401，未找到匿名评论行；[边界说明](./archive/wechat-channels-anonymous-search-boundary-1.6.389.md)。
1.6.388 视频号客户端抓包与本地 API 路线：本机 MITM 在用户滚动评论后只看到 23 个头像和 1 个预览 HTML，评论 CGI 与评论行均为 0；开源 wx_channels_download 的 `/channels/feed_comment_list` 经客户端 hook 提供 `commentInfo`/`levelTwoComment`，但首次运行需用户授权安装根证书并改系统代理，本轮未执行。授权 API 与闭源工具单列，评论仍为空；[路线与边界](./archive/wechat-channels-client-mitm-and-wxdl-route-1.6.388.md)。

1.6.384 针对性信息获取缺口：新增 amap-rank / link-entity / wayback-cdx / oa-pdf 四个匿名适配器，分别补高德官方榜单、下载链接实体、历史快照与开放论文全文；[缺口适配器](./archive/acquisition-gap-adapters-1.6.384.md)。

1.6.383 十题障碍第三轮：新增标准库公开批量抓取器（原始字节+哈希回执），实测音轨 ASR 并保守标注，补齐 Q2 跨年日期、Q5 视频号替代入口、Q6 推荐流扩展、Q7 高德官方榜单与 Q9 IARP 原始调查页；[障碍账本与边界](./archive/ten-question-obstacle-round3-1.6.383.md)。

1.6.382 平台检索限流重试：RATE_LIMITED 时自动用更短查询重试一次并保留 first_error/retry 回执；同步 AWR 文档与版本登记。

1.6.381 多平台点名范围识别：题目点名有限平台列表时按列表收敛，不再退回全部 28 源；[Q7 边界](./q7-multiplatform-scope-1.6.381.md)。

1.6.380 Q6 复盘：新增闲鱼单品推荐流匿名发现适配器与边界回执；[Q6 突破](./archive/q6-xianyu-breakthrough-1.6.380.md)。

1.6.379 Q5 复盘：指定平台优先于常驻 28 源，新增 `question_scope` 与范围外动作拒绝；视频号入口发现与评论转述边界留证：[Q5 复盘](./archive/q5-retrospective-1.6.379.md)。

1.6.378 第 4 题复盘：修正 web_run/	ieba_aiotieba 的 enqueue 字段说明、aiotieba stdout warning 的解析口径；贴吧 74 主题与视频实读形成可核验二创清单，Qwen 仍无公开回稿并按常驻授权自写：[Q4 复盘](./q4-retrospective-1.6.378.md)。


1.6.376 第 1 题复盘：真实暴露的 12/28 平台口径、Qwen 登录与自写回退、v2 兼容校验问题均已在插件中修复：[复盘](./archive/q1-retrospective-1.6.376.md)。

1.6.376 修复 v2 研究中的 12 平台选择与新 28 源校验混用问题，旧研究可继续写入回退与交付记录。

1.6.375 用户授权实际 Qwen 不可用时的常驻自写回退：`session_self_write` 必须登记，Qwen 失败回执保留，自写稿不得冒充外部作者：[回退规则](./self-written-longform-fallback-1.6.375.md)。

1.6.374 修复 Qwen 访客适配器 `--headless` 布尔参数解析；清 Cookie 与一次重试边界保持不变。

1.6.373 常驻强制 28 源：16 个新增来源变为正式平台 ID，v3 consent 自动选中，覆盖检查与通用搜索路由同步更新；Qwen 登录提示先清本站 Cookie：[说明](./mandatory-28-sources-1.6.373.md)。

1.6.372 全账本状态审计：26 项中 1 项 complete、4 项作用域内闭合、21 项边界确认；微信公众号 Jina 入口也落在验证页：[状态审计](./archive/goal-status-audit-1.6.372.md)。

1.6.371 抖音回复树窗口闭合：50 条根评窗口内 17/17 个有回复父评论完整覆盖，39/39 节点，最大深度 4：[窗口闭合说明](./archive/douyin-tree-window-1.6.371.md)。

1.6.370 Tumblr 裸帖双排序复核：replies 与 conversation 的 desc/asc 都收敛到 508 notes / 240 replies，提示 282，仍非全量：[双排序说明](./archive/tumblr-two-sort-1.6.370.md)。

1.6.369 知乎问题慢速请求复核：修复 `--pause-seconds` 缺 `time` 导入；393 次请求、2 秒节流后仍是 842 条匿名评论：[慢速窗口说明](./archive/zhihu-slow-window-1.6.369.md)。

1.6.368 B站视频评论匿名窗口重测：四排序收敛 188 根 + 238 子 = 426/434，20 组参数变体无新增；视频已下载并直接查看画面/音轨：[窗口与媒体说明](./archive/bilibili-video-window-1.6.368.md)。

1.6.367 Reddit 账本帖子评论闭合：Arctic Shift 双向窗口读到 2/2 条唯一评论并停滞，官方 JSON 403 另留证：[闭合说明](./archive/reddit-realtime-closure-1.6.367.md)。

1.6.366 YouTube 账本视频评论边界：`Ke6XX8FHOHM` 匿名 Innertube 返回 0 条、无公开提示，而对照视频同出口能读到 27/806，证明不是适配器失效：[边界说明](./archive/youtube-ledger-video-boundary-1.6.366.md)。

1.6.365 微博深层评论重新实测：匿名访客会话读到 10,987 条唯一根评（提示 13,650），并用游标切换、5 次重铸会话、144 组参数组合和反向游标证明匿名窗口边界：[读数与边界](./archive/weibo-deep-window-1.6.365.md)。

1.6.364 未成功项目不再预选路线：Scrapling 必试关卡扩到 78 项，覆盖全部 MCP 工具、静态/异步/隐身/远程会话、选择器、爬虫模板、暂停恢复、四种导出与 CLI，并对 26 个未闭合项目逐项留证：[关卡说明](./scrapling-full-method-gate-1.6.364.md)。

1.6.363 微信公众号评论的空 token 槽位复核仍是 `ret=-3 no session`，bundle 扫描也没有匿名入口：[证据](./archive/wechat-comment-token-boundary-1.6.363.md)。

1.6.362 Instagram 新发现的子评论 operation 在登出态返回 1675002：[证据](./archive/instagram-child-docid-1.6.362.md)，子回复边界保持 `complete=false`。

1.6.361 知乎问题匿名语料在更大页预算下扩到 842 条唯一评论，根评游标到终点；加间隔的对照跑遇到 403，边界见 [知乎代理窗口](./archive/zhihu-proxy-window-1.6.361.md)。

1.6.360 Scrapling 必试关卡在 Windows 上自动选择带 `pywintypes` 的解释器，原先失败的系统 Python 重跑得到 26 方法全通过；Facebook 代理深挖仍是有界样本，见 [关卡运行时与 Facebook 复核](./archive/gate-runtime-and-facebook-1.6.360.md)。

1.6.359 Instagram 匿名出口复核：Relay 主评跑到真实游标终点 2484 条，IgWatcher 补 5 条子回复并集约 2516 节点，媒体实际下载读取；边界见 [Instagram 匿名恢复](./archive/instagram-proxy-recovery-1.6.359.md)。

1.6.358 直连超时或 DNS 失败时先跑匿名出口探测：[回执](./archive/public-egress-recovery-1.6.358.md) 记录本机代理下 Tumblr/YouTube/X 恢复 200、Reddit 主站仍 403、归档可读；四个目标均通过全方法关卡并读到真实内容，`complete=true` 只限当前出口状态。

1.6.357 快手作品 `3x939pzdn2kawvw` 在全方法关卡后重新闭合：[回执](./archive/kuaishou-comment-gate-closure-1.6.357.md) 记录提示 52 = 35 根行 + 17 子行、重复 ID 解释唯一差额、游标 `no_more`，`complete=true`；视频媒体沿用 1.6.252 实读回执。

1.6.356 抖音视频 `7387714210857372940` 的父评论 `7397955477126087459` 在全方法关卡后完成两层公开回复树闭合：[回执](./archive/douyin-parent-gate-closure-1.6.356.md) 记录 3/3 根回复、3 个下一层空窗、`complete=true`，仅限这棵树；视频媒体沿用 1.6.327 实读回执。

1.6.355 微博帖子 `5352434046339577` 深层评论在 26 方法全关卡与 15 组公开参数补测后仍是匿名边界：[回执](./archive/weibo-deep-param-gate-boundary-1.6.355.md) 显示 count/child/page/max_id_type/flow 变体均不超过 20 行、续页 `ok=-100`，公开镜像要密钥；视频已由 1.6.215 实读，`boundary_confirmed=true`、`complete=false`。

1.6.354 X 首页/关注时间线在全方法关卡后仍是匿名边界：[回执](./archive/x-timeline-gate-boundary-1.6.354.md) 记录公开阅读器加载 Turnstile 后才取时间线、FxTwitter 只给资料元数据、Nitter/镜像全部失败；`boundary_confirmed=true`、`complete=false`。

1.6.353 B站动态 `1256741885056122905` 在 26 方法 Scrapling 全关卡与 20 组参数/端点补测后仍是匿名边界：[回执](./archive/bilibili-dynamic-gate-boundary-1.6.353.md) 记录 `support_mode=[2,3]`、`mode/plat/pagination_str/seek_rpid/其他端点` 均不能扩窗；2125 与 1783 的 342 条差额不是子回复，而是服务端隐藏/删除状态，`boundary_confirmed=true`、`complete=false`。

1.6.352 微信视频号公开预览 `AFWYoXF5Bw` 在全方法关卡 `gate_passed=true` 后仍是匿名边界：[26 方法回执](./archive/wechat-channels-gate-boundary-1.6.352.md) 显示 9 个请求全是静态资源、评论交给微信客户端桥，`boundary_confirmed=true`、`complete=false`。

1.6.351 淘宝商品 `674682735129` 在全方法关卡 `gate_passed=true` 后仍是匿名边界：[26 方法回执](./archive/taobao-gate-boundary-1.6.351.md) 显示商品页落登录跳转壳，`boundary_confirmed=true`、`complete=false`；关卡新增 `--mcp-timeout`。

1.6.350 大众点评商户 `1000293082` 在全方法关卡 `gate_passed=true` 后仍是匿名边界：[26 方法回执](./archive/dianping-gate-boundary-1.6.350.md) 显示所有路径落 `verify.meituan.com` 的 `spiderindefence` 验证页，`boundary_confirmed=true`、`complete=false`。

1.6.349 微信公众号文章在全方法关卡 `gate_passed=true` 后仍为匿名边界：[26 方法回执](./archive/wechat-comment-gate-boundary-1.6.349.md) 显示正文可读、`getcomment` 为 `ret=-3 no session`，另有验证码重定向但不绕过，`boundary_confirmed=true`、`complete=false`。

1.6.348 京东 SKU `100012043978` 在全方法关卡 `gate_passed=true` 后仍是匿名边界：[26 方法回执](./archive/jd-review-gate-boundary-1.6.348.md) 显示移动页关闭评论地板、PC 跳频控页、公开评价端点 403/444，`boundary_confirmed=true`、`complete=false`。

1.6.347 高德 POI 在全方法关卡 `gate_passed=true` 后仍是匿名边界：[26 方法回执](./archive/amap-gate-boundary-1.6.347.md) 显示 SSR 外壳与 0 个评论请求，`boundary_confirmed=true`、`complete=false`。

1.6.346 把 [Scrapling 全方法必试关卡](./archive/scrapling-mandatory-gate-1.6.346.md) 设为每项平台研究的硬前置：17 个 MCP 工具 + 9 类运行时/CLI 方法逐项留状态，未取得 `gate_passed=true` 不得判定 complete 或 boundary。

当前入口为精简路由文件。逐版本历史在 `references/` 的同版本文档、已发布插件 ZIP 与 AWR `CHANGELOG.md` 中保留；旧入口巨型变更日志的 SHA-256 与替换理由见 [入口修复记录](./archive/entrypoint-repair-1.6.222.md)。不要把长历史重新追加到本文件。
1.6.240 刷新匿名窗口：Nitter [能力就绪与真实查询](./archive/anonymous-window-refresh-1.6.240.md) 显示 7 个 timeline、4 个 search 主机新鲜，`from:OpenAI` 有 26 条但自由词仍空/404；12 个新 Piped 实例 `usable=[]`；JD 签名评论端点仍 403/no access。
1.6.241 扩展匿名 X 搜索：[新增 80 条唯一状态](./archive/anonymous-window-increment-1.6.241.md)，25 份 Nitter 回执并集 1675 条；Reddit 直接 RSS 复核仍是 404/登录跳转/429 边界。
1.6.242 换主机重试匿名 X 搜索：[`from:SAP` 由 429 变为 20 条](./archive/nitter-host-retry-1.6.242.md)，28 份回执并集 1695 条；其余四个账号仍为 404。
1.6.243 打开 Nitter 时间线公开路由：[20 个账号新增 100 条唯一状态](./archive/nitter-timeline-window-1.6.243.md)，与搜索并集合并为 1795 条；404/限流回执保留。
1.6.244 打开 Nitter HTML 时间线分页：[13 份回执新增 1623 条](./archive/nitter-html-timeline-paging-1.6.244.md)，并集 3418 条；BOT_CHECK/NO_PUBLIC_ITEMS 保留为边界。
1.6.245 扩展 Nitter HTML 时间线：[6 个账号新增 1610 条](./archive/nitter-html-timeline-batch-1.6.245.md)，并集 5028 条；HTML 搜索分页与失败账号作为阴性证据保留。
1.6.246 读取 Nitter 单帖状态页与公开回复：[6 个帖子新增 925 条](./archive/nitter-status-replies-1.6.246.md)，并集 5953 条；END_OF_PUBLIC_WINDOW 不等于全量树。
1.6.247 按公开回复数挑 8 个高回复帖读状态页：[新增 2990 条](./archive/nitter-high-reply-status-1.6.247.md)，并集 8943 条；回复数仅用于挑帖，不代表全量。
1.6.248 真实下载并读取 X 公开视频：[画面审读与哈希回执](./archive/x-video-actual-read-1.6.248.md)，4 帧 + contact sheet 经 view_image 读取，音轨无可用语音。
1.6.249 实际下载并读取 NASA YouTube 公开视频：[画面与字幕审读](./archive/youtube-actual-media-read-1.6.249.md)，4 帧 + contact sheet + 3 份 VTT，完整粒度 complete=false。
1.6.325 提高匿名 Innertube 预算后，`LF9sd-2jCoY` 实际读到 [806/806 条评论](./archive/youtube-comment-closure-1.6.325.md)，689 根加 117 回复、0 失败页，匿名公开提示闭合标 `complete=true`；隐藏和删除评论仍排除。
1.6.326 百度地图公开 POI 的 30 个匿名排序窗口全部干净返回，28 条唯一评论与 `totalNum=28` 一致，[匿名公开语料闭合](./archive/baidu-map-comment-closure-1.6.326.md)标 `complete=true`；这只是高德的同类替代，不改写高德原始评论的边界。
1.6.327 抖音父评论的 6 条子回复全部读到，6 个下一层窗口都干净为空，[两层公开回复树闭合](./archive/douyin-reply-tree-closure-1.6.327.md)标 `complete=true`；同一视频的签名 mp4 也已实际下载并逐帧审读。
1.6.328 两篇 B站专栏文章评论达到提示数闭合：`7860869` 为 73/73 重新实测，`16246385` 为 70/70 干净历史窗口，[匿名公开语料闭合](./archive/bilibili-article-comment-closure-1.6.328.md)标 `complete=true`；后者本轮文章详情遇到 -509 限流，单独保留边界。
1.6.329 Reddit 帖子 `1khbx7l` 的 Arctic Shift 归档时间窗口双向停滞，42 条唯一评论达到 40 的公开提示，[归档匿名闭合](./archive/reddit-arctic-closure-1.6.329.md)标 `complete=true`；实时树仍不在范围。
1.6.330 B站 typed 文章评论 oid `10879485` 重新实测 4/4、原始回执干净，[匿名公开语料闭合](./archive/bilibili-typed-article-closure-1.6.330.md)标 `complete=true`。
1.6.331 抖音同一视频另一父评论 `7388519399630717723` 的两层公开回复树 9/9 且 9 个下一层窗口干净为空，[树闭合](./archive/douyin-reply-tree-l1-r9-1.6.331.md)标 `complete=true`；视频媒体复用既有实际审读回执。
1.6.332 快手作品 `3x939pzdn2kawvw` 的服务提示 51 行分解为 34 根行 + 17 子行，去重后 49 节点、2 个重复 ID 正好解释差额，双路游标耗尽且视频已实际下载审读，[提示数闭合](./archive/kuaishou-comment-hint-closure-1.6.332.md)标 `complete=true`。
1.6.333 B站 `av117629809328977` 四排序根集合相同、两种子游标和内嵌回复都用尽，434 提示与 426 可枚举节点的差额留下[匿名边界](./archive/bilibili-anonymous-comment-boundary-1.6.333.md)；`complete=false` 但 `boundary_confirmed=true`。
1.6.334 马蜂窝 POI `3474` 的 5 页分页上限、42 个类型/窗口无新增与实读点评图片共同确认[匿名边界](./archive/mafengwo-anonymous-comment-boundary-1.6.334.md)；150 条点评与 98 条内嵌回复为公开窗口，`complete=false`。 后由 1.6.343 从 wxapp 公开标签窗口突破，见下。
1.6.335 B站 `BV12VNceDE4R` 实时 XML 9600 条、分段第 25 段空窗、历史弹幕匿名返回 -101，且视频已下载并逐帧审读，10971 提示差额留下[弹幕边界](./archive/bilibili-danmaku-boundary-1.6.335.md)；`complete=false`。
1.6.336 微信公众号评论匿名请求全部返回「请在微信客户端打开链接」；Wayback 索引到匿名 getcomment URL 但快照 HTTP 404，Common Crawl 504，[评论边界](./archive/wechat-comment-wayback-boundary-1.6.336.md) `boundary_confirmed=true`、`complete=false`。
1.6.337 视频号公开预览页评论只交给 `WeixinJSBridge.openFinderView` 并弹扫码提示；高德公开 POI 页无内嵌评论、评论服务端点 404，[视频号边界](./archive/wechat-channels-comment-boundary-1.6.337.md)与[高德边界](./archive/amap-anonymous-comment-boundary-1.6.337.md)均 `boundary_confirmed=true`、`complete=false`。
1.6.338 知乎盐选匿名榜单目录（145 唯一 sku，提示 200/195）、单专栏章节清单（11/11）与免费音频轨实际下载及 ffprobe 读取已封装；[圈子/盐选/Ring 边界](./archive/zhihu-salt-circle-ring-1.6.338.md)记录圈子下线 404、Ring 跳登录和 OpenAPI 401、付费正文 403/404，`boundary_confirmed=true`、`complete=false`。
1.6.339 豆瓣两个公开小组话题的匿名评论树分别为 274+54=328 与 42+22=64，均与 `comments_count` 一致，[闭包证书](./archive/douban-topic-closure-1.6.339.md)判定 `complete=true`；87 张主题图片实际下载并查看，裸 topic 403 的边界单独留证。
1.6.340 大众点评/美团匿名点评边界复核：新 AJAX 路径 404、mapi 评论端点 403、`review_all` 响应体 `code=406` 验证，Jina 也落验证页；[边界](./archive/dianping-review-boundary-1.6.340.md)附独立工具调查，`boundary_confirmed=true`、`complete=false`。
1.6.341 京东/淘宝商品评价与问大家匿名边界：站点自签 `getRateList` 403、`comment_getCommentList`/`ware_qa` 业务码 601，淘宝商品页与旧评价接口均落登录墙；[边界](./archive/commerce-review-boundary-1.6.341.md)保留脱敏哈希回执，`boundary_confirmed=true`、`complete=false`。
1.6.342 飞猪公开商品评价匿名完整闭合：页面同源分页读到 197/197 条 `rateId`，11 张评论图片与 31 秒商品视频实际下载并读取画面、音轨与元数据；[闭合证明](./archive/fliggy-review-closure-1.6.342.md) 标 `complete=true`。
1.6.343 马蜂窝 POI `3474` 改走 `wxapp.mafengwo.cn/gonglve/poi` 公开 comment_list，11 个 tag 窗口全部 `next=false`，2230 条主评合并 pagelet 66 条独占主评与 98 条内嵌回复；4339 张配图下载并读 25 张联系表，[窗口闭合](./archive/mafengwo-wxapp-closure-1.6.343.md) 标 `complete=true`，11978 仅为服务计数。
1.6.344 打包 Scrapling 0.5.1 全功能运行时并用同步/异步 Fetcher、指纹模拟、Stealthy 浏览器、后台请求录制、Spider 与自适应解析复核；微信评论仍 `no session`，知乎落登录页/403，[全功能边界](./archive/scrapling-full-feature-boundary-1.6.344.md) 标 `boundary_confirmed=true`。
1.6.345 按 Scrapling 官方 33 页文档补齐全方法审计：MCP 17 工具、CLI、完整自适应 save/retrieve/relocate、截图/动作/网络详情、Spider 暂停恢复与 JSON/JSONL/CSV/XML 导出；微信评论三种路径仍 `ret=-3 no session`，[文档全方法审计](./archive/scrapling-doc-full-audit-1.6.345.md) 标 `boundary_confirmed=true`。
1.6.250 实际下载并读取 B站公开视频：[WBI 搜索到 BV 后取媒体](./archive/bilibili-actual-media-read-1.6.250.md)，4 帧 + contact sheet + 15 秒 ASR，字幕来自画面内嵌。
1.6.251 用保留字节重读抖音公开视频画面：[4 帧 + contact sheet](./archive/douyin-retained-video-read-1.6.251.md)，不读登录态，ASR 只作样本。
1.6.252 实际下载并读取快手公开视频：[4 帧 + contact sheet](./archive/kuaishou-actual-media-read-1.6.252.md)，ASR 空样本，字幕来自画面内嵌。
1.6.253 从公开 embed 实际下载并读取 Instagram 视频：[4 帧 + contact sheet](./archive/instagram-actual-media-read-1.6.253.md)，无登录/Cookie，ASR 空样本。
1.6.254 从 Tumblr 公开帖实际下载并读取 4 张图片：[画面记录](./archive/tumblr-actual-image-read-1.6.254.md)，仅规范路径，complete=false。
1.6.255 实际下载并读取 TikTok 公开视频：[4 帧 + 37 段自动字幕](./archive/tiktok-actual-media-read-1.6.255.md)，画面审读与哈希回执完整。
1.6.256 第二批高回复状态页：[新增 3047 条](./archive/nitter-status-batch-1.6.256.md)，X 并集 11990 条；END_OF_PUBLIC_WINDOW 不等于全量回复树。
1.6.257 Reddit 匿名时间窗复核：[1xtzyoo 并集 9073 条、1y10ss6 新增 2574 条](./archive/reddit-arctic-window-1.6.257.md)，归档快照与提示总数仍不相等。
1.6.258 [Anonymous interface boundary recheck](./archive/anonymous-boundary-1.6.258.md): raw HTTP receipts for Instagram/Facebook/Dianping/Reddit; all bounded.
1.6.259 [Instagram current comment doc ids](./archive/instagram-current-docids-1.6.259.md): live bundle Relay IDs, two bounded logged-out windows, three unauthorized alternates, child REST login boundary.
1.6.260 [X GraphQL hash discovery](./archive/x-gql-hash-1.6.260.md): current public operation ids and guest search boundary.
1.6.260 [Reddit shreddit boundary](./archive/reddit-shreddit-boundary-1.6.260.md): keyless partial probe and public-reader fallback.
1.6.261 [WeChat index body bridge](./archive/wechat-index-body-1.6.261.md): 搜狗元数据 + 百度规范链接读正文；评论仍为 no session 边界。
1.6.262 [WeChat JS audit](./archive/wechat-js-audit-1.6.262.md): getcommentreply/getappmsgext/preload 三条替代路线均匿名关闭。
1.6.263 [WeChat comment cache boundary](./archive/wechat-comment-cache-boundary-1.6.263.md): 公开镜像/缓存/归档逐项实测，仍未找到匿名评论正文路线。
1.6.264 [WeChat embedded media](./archive/wechat-embedded-media-1.6.264.md): 公开文章内嵌图片/音视频/附件 URL 入回执，媒体读取器实际下载并供模型直读。
1.6.265 [WeChat message digest](./archive/wechat-message-digest-1.6.265.md): 公开汇总文章里 7 篇读出 484 条读者留言与作者回复，评论接口仍未匿名开放。
1.6.266 [WeChat digest batch](./archive/wechat-message-digest-batch-1.6.266.md): 复用既有公开回执批量读 12 篇、484 条问答与 11 条引用短句。
1.6.267 [B站动态评论匿名窗口](./archive/bilibili-dynamic-anonymous-ceiling-1.6.267.md): 12 组公开端点探测与 107 页游标窗口，实测 1783 唯一 ID / 提示 2125，明确匿名边界。
1.6.268 [知乎问题 SSR 热评](./archive/zhihu-question-hot-comments-1.6.268.md): 从公开 initialData 读取问题热评；两题实测 2/1 条真实评论，评论 API 仍 need_login。
1.6.269 [豆瓣 rexxar 评论树](./archive/douban-rexxar-tree-1.6.269.md): 匿名分页读公开话题根评与回复；两题实测 258+49、40+21 节点。
1.6.270 [B站动态访客上限证据](./archive/bilibili-dynamic-guest-limit-1.6.270.md): 页面组件、同源接口 guest_limit 与穷尽游标共同确认匿名边界；提示 2125，实读 1783 唯一节点。
1.6.271 [B站专栏 WBI 评论树](./archive/bilibili-article-wbi-tree-1.6.271.md): 正文补站点参数，WBI 双排序根评+公开子回复；两篇实测 73/73、70/70 节点。
1.6.272 [B站弹幕多层并集](./archive/bilibili-all-layers-1.6.272.md): 自动发现 BAS 包并合并 XML、分段弹幕、互动命令与表情；三视频实测并集 1949/371/5683 条。
1.6.273 [X 匿名搜索路线恢复](./archive/x-nitter-search-recovery-1.6.273.md): 重新探测到 4 个 search 健康实例；中文/英文三查询并集 75 条真实状态。
1.6.274 [小红书评论匿名窗口边界](./archive/xhs-comment-boundary-1.6.274.md): SSR/API/浏览器三路回执确认 10 主评与登录墙；token 全脱敏。
1.6.275 [快手评论匿名上限复核](./archive/kuaishou-comment-ceiling-1.6.275.md): 两路匿名并集 49 节点 / 32 根，提示 51 根；请求 500 条仍不扩窗。
1.6.276 [Facebook 公开回复并集](./archive/facebook-reply-union-1.6.276.md): 合并 50 根评与两批移动回复窗口，去重后 15 条回复。
1.6.277 [TikTok 细游标评论并集](./archive/tiktok-fine-cursor-union-1.6.277.md): 10 步游标新增 145 根评，三回执并集 2810 节点。
1.6.278 [Reddit Arctic 深窗扩展](./archive/reddit-arctic-deep-1.6.278.md): 无自动重试的深度时间窗新增 998 条，并集 3572/提示 3961。
1.6.279 [微博匿名访客 cookie 边界](./archive/weibo-visitor-boundary-1.6.279.md): 站点访客会话首屏可读，三类续页均为 0 条；cookie 值不落盘。
1.6.281 [B站访客上限路线穷尽](./archive/bilibili-guest-limit-routes-1.6.281.md): type/搜索/plat/mode/非WBI 全部无法越过 2125 提示窗口，complete=false。
1.6.280 [Instagram GraphQL 并集修正](./archive/instagram-graphql-union-fix-1.6.280.md): 兼容 id/pk 计数，三源并集 2503 节点。
1.6.293 [B站弹幕全层语料与截断修复](./archive/bilibili-danmaku-corpus-1.6.293.md): XML 实际 9600 行，重建 7640 文本/14937 身份并集，删除错误的截断回执。
1.6.293 [B站视频实际下载与画面音轨直读](./bilibili-video-media-read-1.6.293.md): BV1FDWv6bEGe 下载、8 帧直读、AAC 音轨与内嵌字幕记录。
1.6.294 [B站动态评论访客上限复核](./bilibili-dynamic-guest-limit-recheck-1.6.294.md): guest_limit=true，两种排序与替代探测均收敛 1783/2125，按接口级证据关闭。

- 1.6.295 [B站动态评论匿名窗口最终边界](./archive/bilibili-dynamic-final-boundary-1.6.295.md): 两种游标走完、16 种新请求形状增量为 0，all_count 只是提示数。
- 1.6.296 [B站评论双游标并集](./archive/bilibili-dual-cursor-tree-1.6.296.md): 楼号游标与页码游标互补，av117629809328977 实测 425/428 节点；页游标会触发 -352 风控并如实记录。
- 1.6.297 [B站双游标双会话](./archive/bilibili-dual-cursor-tree-1.6.297.md): 楼号与页游标各用独立匿名会话，稳定 425/428，页游标独有 7 节点。
- 1.6.299 [B站缺口根补充边界](./archive/bilibili-gap-root-1.6.298.md): 站点声明共1条回复但匿名 detail 不返回，22 种请求形状全为 0 行或端点不存在。
- 1.6.300 [B站动态可见性复核](./archive/bilibili-dynamic-final-boundary-1.6.295.md): 同一动态当前匿名根评论归零，另一个动态仍可读，历史覆盖必须当轮复核。
- 1.6.301 [B站动态评论树完整子节点](./archive/bilibili-dynamic-tree-full-1.6.301.md): type=11 用页码游标，楼号游标返回 12089；可见动态读到 14/14 子节点。
- 1.6.302 [B站动态树多目标复核](./archive/bilibili-dynamic-tree-full-1.6.302.md): 第二目标 12/6/18 节点完整闭合，可见性需当轮探测。
- 1.6.303 [B站动态置顶评论合并](./archive/bilibili-dynamic-top-merge-1.6.303.md): top_replies 独立容器并入根，动态 415253806 提升到 26 节点。
- 1.6.304 [B站评论置顶容器核查](./archive/bilibili-all-comment-top-merge-1.6.304.md): 视频双游标适配器补并 top_replies，全部评论适配器已覆盖该容器。
- 1.6.305 [B站专栏置顶容器合并](./archive/bilibili-article-top-containers-1.6.305.md): 四个根容器都进入展开队列，文章 51021310 的置顶根不再漏读。
- 1.6.306 [B站根容器统一合并](./archive/bilibili-root-containers-1.6.306.md): 早期评论适配器统一合并 replies/top_replies/top/hots 四个根容器。
- 1.6.318 [知乎问题到回答评论匿名语料](./archive/zhihu-question-answer-corpus-1.6.318.md): SSR 热评暴露的回答 ID 继续读公开评论，2 条提升到 640 条有界样本。
- 1.6.317 [小红书匿名 DOM 深读与图片证据](./archive/xhs-dom-full-1.6.317.md): 一次性浏览器读到 10 根 + 10 回复 + 2 图，API 第 2 页 0 条确认根窗口到顶。
- 1.6.316 [Reddit 39/42 缺口闭合](./archive/reddit-arctic-window-closure-1.6.316.md): Arctic Shift 时间窗去重读到 42 条，补上 Redlib 缺的 3 条，仍是有界归档。
- 1.6.315 [X 多镜像搜索并集](./archive/x-nitter-search-union-1.6.315.md): 4 个健康镜像按 ID 去重；一批查询完全重复 52 条，另一批 74→77 条，仍有界。
- 1.6.314 [浏览器适配器代理传播审计](./archive/proxy-browser-audit-1.6.314.md): B站弹幕/全层与 Tumblr thread 补齐代理，仍有界。
- 1.6.313 [Reddit Redlib 代理传播](./archive/reddit-redlib-proxy-1.6.313.md): 三个公开前置站读到 39/42 条，官方 JSON 仍 403。
- 1.6.312 [Tumblr 回复窗口天花板](./archive/tumblr-reply-ceiling-1.6.312.md): reblog id 被忽略、手工游标无效，240/281 边界。
- 1.6.311 [Tumblr 浏览器 notes 代理传播](./archive/tumblr-proxy-notes-1.6.311.md): 显式代理进入页面内 apiFetch，notes 496→508、replies 230→240。
- 1.6.310 [B站锚点子回复边界](./archive/bilibili-seek-child-boundary-1.6.310.md): 官方组件请求、18 种形状与三根对照，缺口子节点不在匿名可读窗口。
- 1.6.309 [B站根评论类型与有界窗口复核](./archive/bilibili-root-types-window-recheck-1.6.309.md): 同 OID 两种类型并集，动态 ID 解析，缺口根浏览器边界。
- 1.6.308 [B站全层弹幕完整保留](./archive/bilibili-special-layer-retention-1.6.308.md): BAS 全量解码、互动命令不截断、表达式图片实读。
- 1.6.307 [B站视频本地重读](./archive/bilibili-local-media-reread-1.6.307.md): --local-file 直接读已保留媒体，不触发下载；实际读 contact sheet。



