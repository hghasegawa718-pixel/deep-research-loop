# 1.6.52 16 类信息源终审

## 新路线的联网搜索依据

B站分段弹幕适配器依据公开的 [bilibili-api-collect / protobuf 弹幕文档](https://github.com/Jk969/bilibili-API-collect/blob/HEAD/docs/danmaku/danmaku_proto.md)：`x/v2/dm/web/seg.so` 以 6 分钟为一段返回 `DmSegMobileReply` protobuf，`segment_index` 从 1 开始，`content` 是 `DanmakuElem` 的字符串字段；认证是半匿名，部分视频在无 SESSDATA 时只返回部分弹幕。另一份 [DeepWiki 整理](https://deepwiki.com/afiuh/bilibili-api-collect/8.1-danmaku-retrieval-and-formats)同样记录每段上限 6000。该依据与线上读数一致，因此结果保留 `complete=false`。

## 逐类最终判定

| 类别 | 已得到的最佳范围 | 仍未得到的精确原因 |
| --- | --- | --- |
| 微信公众号+搜一搜 | 已知 `mp.weixin.qq.com/s/<id>` 正文 30711 字；搜狗索引每页 10 条标题/摘要/账号/时间 | 四个评论接口真实浏览器下均 `base_resp.ret=-3 no session`；签名链接落验证页 |
| 微信视频号 | finder-preview 描述 176 字、作者、计数、封面和媒体元数据 | 评论交给 `WeixinJSBridge.openFinderView`，匿名网页无评论列表端点 |
| 快手+评论区 | H5 作品元数据与媒体地址；公开页 DOM 评论 0–16 条 | `visionCommentList` 页内请求 400002 验证码；移动短链 404；子回复无匿名端点 |
| B站动态 | 4 页 36 条动态；动态评论样本 3 根/43 子 | 页面自带评论请求 `is_end=true`，1192 只是提示；完整树不在匿名窗口 |
| B站专栏 | 正文 1558 字、3 条回复 | 有界公开样本，隐藏/删除未证 |
| B站弹幕 | 分段接口 6 个真实段 1824 条消息、1345 条唯一正文 | 半匿名接口只返回部分弹幕；BAS/互动弹幕不在该端点 |
| 知乎 | 答案正文 2148 字、回答评论 6/6；文章正文 | 问题/文章评论 403 或 200 空数据；圈子、盐选需登录 |
| 豆瓣小组 | 公开话题正文、337 条回复等有界样本 | 裸 topic 403；私密小组与超大回复树未证 |
| QQ频道 | feed 10 条、正文 637 字、13 根+12 条内嵌回复 | 第二页空批、四种 rankingType 同集；totalNum 不是完整评论数 |
| 大众点评/美团 | 携程美食 9 条点评作为替代路线 | 大众点评 PC 验证壳、移动扫码登录；原始评论不可读 |
| 高德地图 | 无原始评论；百度地图 28/28 作为同类替代 | `/place/<POI>` 302 到 SSR 外壳并请求 `service/checklogin` |
| 闲鱼 | MTOP 商品标题、描述、价格、9 图 | 聊天会话是交易双方私信，匿名不可读 |
| 淘宝/京东 | 商品元数据与页面占位 | 淘宝 MTOP 旧 API 下线、新 API RGV587；京东 601/403/444 |
| 什么值得买 | 835/835 根评、68/68 回复 | 隐藏/删除评论和完整服务端父子树未证 |
| 携程/马蜂窝 | 携程问答 20 askId、2/2 回答、10 景点点评、9 美食点评；马蜂窝短笔记正文与可见评论 | 马蜂窝 POI 评论页 WAF；完整游记评论树未证 |
| 飞猪 | 1.6.52 匿名读到公开商品详情：可选套餐、行程、费用包含/不含、退改规则；评价提示 203、20 个评论节点中读到真实正文与 2 条商家回复，页面显示 11 页分页 | 重复访问同一详情页出现「验证码拦截」；未自动翻完 11 页，完整评论树、隐藏/删除评论不在匿名窗口；complete=false |

所有条目均 `complete=false`。全程未登录，未读取或索要 Cookie、令牌、浏览器 profile，未绕验证码或轮换身份；站点自签匿名参数仅在内存使用。失败项保留接口级回执和 SHA-256，成功项保留原始响应与 SHA-256。


## 1.6.53 新增匿名接口级证据（2026-11-20）

本轮重新联网搜索并实测四个此前只有旧结论的类别。所有回执原件及 SHA-256 见 `assets/probe-receipts-1.6.53/`；没有登录、没有读取 Cookie 或令牌、没有绕验证码。

| 类别 | 本轮新请求 | 回执事实 | 判定 |
| --- | --- | --- | --- |
| 淘宝/天猫 | `rate.taobao.com/feedRateList.htm`、`detailRateList.htm` | HTTP 200，5203/5209 字节，正文是 `x5referer`、`login.taobao.com/member/login.jhtml`、`_____tmd_____/page/login_jump` 登录跳转壳，无评价正文 | 匿名评价仍不可读 |
| 淘宝/天猫 | 匿名浏览器打开 `h5.m.taobao.com/awp/core/detail.htm?id=653634624381`、`item.taobao.com/item.htm?id=...` | H5 标题仅「商品详情页」、正文 19 字；PC 直接跳「登录」；网络捕获中无评价响应 | 匿名浏览器路线未给出评价 |
| 京东 | `api.m.jd.com/client.action` 的 `getLegoWareDetailComment`、`getCommentList`（appid `item-v3`/`jdmall`） | `item-v3` 403；其余 HTTP 200、31 字节、`{"code":"1","echo":"no access"}` | 匿名评论接口仍拒绝 |
| 京东 | 匿名浏览器打开 `item.m.jd.com/product/100012043978.html` 并滚到「商品评价」，以及 `item.jd.com/...` | 移动页可读标题、价格、问答「暂无提问信息」，滚到评价后仍无评论响应；PC 页标题为「PC频控页 -京东商城」 | 匿名页面路线未给出评论 |
| 高德地图 | `ditu.amap.com/service/poiInfo?query_type=TQUERY...` | HTTP 200，84921 字节，返回 `punish`/`qrcode.min.js` 处罚页外壳而非 POI JSON | 与 `/place/<POI>` 302 到 `checklogin` 的结论一致 |
| 大众点评 | `dianping.com/search/keyword/2/0_火锅`、`/review/402375939`、`m.dianping.com/review/447860154` | 搜索页只有扫码登录文案；PC 评论跳 `verify.meituan.com/v2/app/general_page`；移动评论跳 `account.dianping.com/pclogin` | 原始点评仍不可读 |
| 飞猪 | 匿名浏览器再次打开 `traveldetail.fliggy.com/item.htm?id=19913996656` | 标题「验证码拦截」，正文 97 字；此前一次成功详情和 20 条评论仍保留，未自动重试或绕验证 | 成功回执有效，重复访问受验证码限制 |

联网搜索依据：Bing 检索京东评论接口时，结果指向京东开放平台的 `jingdong.ware.comment.get`/联盟 `jd.union.open.goods.comment.query`，均要求开放平台资质与应用权限；这解释了匿名 `api.m.jd.com` 的 `no access`，也不能替代真实匿名回执。其余类别的新判定完全来自本轮实际请求。


## 1.6.54 新增签名入口实测（2026-11-20）

本轮继续联网搜索公开项目与站点自身脚本，并在匿名浏览器里按站点签名形状重放请求；没有登录、没有读取用户 Cookie/令牌、没有绕验证码。

| 类别 | 新路线 | 实测回执 | 判定 |
| --- | --- | --- | --- |
| 京东 | GitHub 老项目指向的 `sclub.jd.com/comment/productPageComments.action`，带 `score/sortType/page/pageSize/isShadowSku/rid/fold` | HTTP 404，155 字节 `No message available` | 旧公开端点已下线 |
| 京东 | 匿名页面脚本 `ParamsSign`（appId `e4256`）按站点自身 `sign` 形状给 `comment_getCommentList` 签名，请求 `api.m.jd.com/ware/comment/getCommentList` | HTTP 200，JSONP `code=601`，`msg=活动太火爆了…请返回上一页重新尝试下` | 签名正确但匿名仍被业务风控拒绝 |
| 淘宝 | `h5api.m.taobao.com/h5/mtop.taobao.rate.detaillist.get/1.0/`，匿名握手后用站点自签参数 | HTTP 200，`RGV587_ERROR::SM::哎哟喂,被挤爆啦,请稍后重试!`，`data.url` 指向 `login.taobao.com`；握手未返回可用 token | 匿名评价仍不可读 |

公开项目依据：`LeapYa/taobao-review-crawler` 的 README 明确说明全量评价依赖登录 cookie 与 RGV587 退避；`2274900/JD_comment_spider` 的 `jdspider.py` 使用已经 404 的 sclub 端点。这些只解释路线，不替代本轮回执。原始文件及 SHA-256 见 `assets/probe-receipts-1.6.54/`。


## 1.6.55 新增页面级边界（2026-11-20）

| 类别 | 本轮入口 | 实测 | 判定 |
| --- | --- | --- | --- |
| 高德地图 | 匿名浏览器打开 `www.amap.com` 并观察页面自身请求 | 页面落到 `/ssr/search`，DOM 只有手机号和验证码输入框，`service`/`poi` 网络响应为 0；未输入、未绕验证 | 匿名 POI 与评论入口仍未出现 |
| 微信公众号搜一搜 | `weixin.sogou.com/weixin?type=2&query=人工智能&page=1` | HTTP 200、5566 字节，正文为 `antispider.min.js`/`verify.css` 验证页，解析 0 行 | 搜狗索引本次被反爬页面替换；保留此前成功读数，不把本次算作新突破 |

原始文件与 SHA-256 见 `assets/probe-receipts-1.6.55/`；所有类别仍 `complete=false`。


## 1.6.56 快手匿名页面边界（2026-11-20）

匿名浏览器打开公开短视频页与站内搜索页，两次均直接返回 `{"result":2,"error_msg":null,"request_id":"..."}`，没有评论网络响应；此前无签名重放评论接口得 `result=2` 的结果在新页面请求中再次出现。没有登录、没有绕验证码。原始回执与 SHA-256 见 `assets/probe-receipts-1.6.56/`。本轮没有新的快手评论内容，类别仍 `complete=false`。


## 1.6.57 B站非 WBI 主接口扩大匿名窗口

联网依据：[bilibili-API-collect 评论区文档](https://github.com/Jk969/bilibili-API-collect/blob/HEAD/docs/comment/list.md) 将 `/x/v2/reply/main` 标为 deprecated 并指向 WBI 版本。本轮实测该旧接口在同一视频 av117629809328977 仍返回数据：三种排序各得 187 个唯一根，合并后请求 61 个子回复页，得到 237 个子节点，共 **424 节点**，服务提示 `all_count=428`。这是比此前 376/378 更高的绝对节点数，但仍 `complete=false`。原始回执见 `assets/bilibili-main-roots-1.6.57/`。

新适配器 `scripts/research_bilibili_main_roots.py` 的离线行为测试 2 项通过；封装后再次在线冒烟时接口返回 `code=-412 request was banned`，已停止重试，不把临时限流说成路线失效或把旧成功回执算成新轮次结果。


## 1.6.58 适配器适用范围与新增边界

`research_bilibili_main_roots.py` 增加 `--oid` 与 `--type 1|11|12`，把已实测的非 WBI 排序并集能力显式扩展到视频、图文动态和专栏评论区；离线行为测试 2 项通过。指定 11/12 时仍需新的一手在线读数，不能继承视频 av117629809328977 的成绩。

本轮尝试用 `research_tumblr_notes.py --pages 50` 扩大 Tumblr notes 窗口，匿名浏览器 `page.goto` 对 `https://www.tumblr.com/safety/832558375726366720` 返回 `net::ERR_CONNECTION_TIMED_OUT`，未得到 notes；保留此前 496 notes / 230 replies 的读数，不把超时当作新结果。原始回执在 `work/probe-20261120/tumblr-notes-pages50/`。所有类别仍 `complete=false`。


## 1.6.59 B站 WBI typed 评论突破与新增匿名边界

联网依据仍是公开的 [bilibili-API-collect 评论列表文档](https://github.com/Jk969/bilibili-API-collect/blob/HEAD/docs/comment/list.md)，本轮用站点自身公开的 nav 密钥给 `/x/v2/reply/wbi/main` 签名，并把 `type` 设为 11（图文动态）或 12（专栏）。

| 类别 | 本轮新请求 | 实测回执 | 判定 |
| --- | --- | --- | --- |
| B站动态 | `type=11 oid=415253806`，mode 2/3 最多 20 页，公共子回复端点 | 两个排序各 163 个唯一根，合并 163 根 + 75 子 = 238 节点，提示 all_count=243；原始 JSON 与 SHA-256 在 `assets/bilibili-typed-wbi-1.6.59/dynamic/` | 比旧 3 根/43 子显著提升；仍 `complete=false`，5 个提示节点未解释，隐藏/删除和更深链未证 |
| B站专栏 | `type=12 oid=10879485`，mode 2/3 | 4 根，提示 4，回复 0；回执在 `assets/bilibili-typed-wbi-1.6.59/article/` | 提示范围内读完，仍 `complete=false` |
| B站动态（重复深跑） | 同 oid 子回复页扩大到 20 页 | 根集合仍 163，但子回复端点返回 `code=-352`，0 子；回执在 `assets/bilibili-typed-wbi-1.6.59/dynamic-rate-limited/` | 记录限流边界；不重试、不放宽为完整树 |
| 搜狗微信 / 公众号搜一搜 | `r.jina.ai` 公共阅读器取搜狗微信索引 | 5 次均 ConnectTimeout；原始回复在 `assets/probe-receipts-1.6.59/` | 公共阅读器路线当前出口不可达，旧验证码边界保留 |
| 知乎 / 大众点评 / 快手 | `r.jina.ai` 公共阅读器取公开页 | 同样 ConnectTimeout | 本轮没有新内容，旧结论保留 |
| 高德地图 | `ditu.amap.com/detail/get/detail?id=B00155E0Y2` | HTTP 200，84931 字节，仍是处罚页/验证码脚本外壳 | 匿名 POI 详情仍不可读 |
| 淘宝 / 京东 | 匿名搜索 SSR | 淘宝返回 34331 字节搜索壳；京东返回「京东验证」2704 字节 | 搜索页没有直接给出评价正文 |

全程未登录，未读取或索要 Cookie、令牌、浏览器 profile，未绕验证码或轮换身份。所有条目仍 `complete=false`。


## 1.6.60 快手 amagi H5 匿名签名评论路线

联网与源码依据：`@ikenxuan/amagi` 7.0.0-beta.11 的公开 tgz 和 [GitHub 仓库](https://github.com/ikenxuan/amagi) 声明 `kuaishou.comments` → `fetchWorkComments`，使用 H5 `photo/comment/list` POST、站点自身 hxfalcon 签名和自己生成的 did；源码说明 PC GraphQL 的评论回复需要激活过的 did，H5 路由不暴露自由 `pcursor`，而由 `number` 自动翻页。tgz 与 README 本轮均实际下载成功，解包后的类型定义与实现逐条核对。插件包内只放 dist 和运行依赖，LICENSE 与 README 一并保留；没有使用登录 Cookie。

| 类别 | 本轮新请求 | 实测回执 | 判定 |
| --- | --- | --- | --- |
| 快手评论 | `fetchVideoWork({photoId})`、`fetchWorkComments({photoId, number:100})` | 公开作品 `3x5pf8ia4zc76tc` 返回 `success=true`，首轮取到 40 条真实根评论正文和作者/地区/时间/点赞字段，提示 `commentCount=4187`、下一游标非空，且 `meta.incomplete.kind=rate_limit` | 匿名 H5 签名路线确实读出正文，比旧 DOM 0–16 条显著扩大；提示 4187 与已读 40 差距很大，仍 `complete=false` |
| 快手子回复 | 两个真实根评论 id 调 `fetchCommentReplies` | 均 `success=true`，`visionSubCommentList.subComments` 与 `subCommentsV2` 为空；第二个根返回 `pcursorV2=no_more` | 子回复仍不可读；不把空数组解释成没有回复 |
| 快手再次请求 | 用封装后的适配器两次请求同一作品 | 两次均 HTTP 200、`success=false`、`RATE_LIMITED`；停止后续请求 | 速率边界如实记录，不重试绕过 |

原始回执及 SHA-256 见 `assets/kuaishou-amagi-1.6.60/manifest.json`。`research_kuaishou_amagi_comments.py` 默认只请求一次、把站点自签参数留在内存、保存原始响应、按 id 去重根与子回复、始终输出 `complete=false`、`cookies_read=false`、`captcha_solved=false`。其余 15 类本轮没有新读数，仍按 1.6.59 终审和此前接口级回执判定。


## 1.6.61 微信公众号搜一搜的公开索引回退

联网依据：Sogou 微信索引本轮仍可能返回 antispider 页面；百度公开搜索支持 `site:mp.weixin.qq.com <关键词>`。本轮用普通匿名 HTTP 实际请求两页，解析 20 条结果，重定向解析后得到 10 个唯一的规范 `mp.weixin.qq.com/s?...` 文章 URL，10 篇都读到 `#js_content` 正文（样本 2131、10138、2991 字符）。第二页与第一页的规范 URL 重复，因此按 URL 去重后是 10 篇，不把 20 条搜索结果说成 20 篇不同文章。

原始搜索 HTML 与文章 HTML 共 12 份，逐份 SHA-256 见 `assets/wechat-search-baidu-1.6.61/manifest.json`。本路线绕开的是**已失败的搜狗索引入口**，不是登录、Cookie、令牌或验证码；公众号评论接口仍 `base_resp.ret=-3 no session`，视频号评论仍由 `WeixinJSBridge.openFinderView` 掌控。两类均仍 `complete=false`。


## 1.6.62 新增匿名边界与适配器防护

| 类别 | 本轮新请求 | 实测回执 | 判定 |
| --- | --- | --- | --- |
| 知乎问题发现 | 百度 `site:zhihu.com/question 人工智能` | HTTP 200，2689 字节，正文是「百度安全验证」；解析 0 条 | 不把验证页当结果，也不绕验证；此前按已知 ID 读答案正文的结论保留 |
| 大众点评 | 百度 `site:dianping.com/review 火锅 北京` | 同样 2689 字节安全验证页，0 条 | 公开搜索索引当前出口不可用，原始点评仍不可读 |
| 大众点评 | 搜狗 `site:dianping.com/review 火锅 北京` | HTTP 200，301217 字节，页面自述约 0 条相关结果 | 站内查询没有返回点评，保留此前 PC 验证与移动扫码登录边界 |
| B站弹幕 | amagi `fetchVideoDanmaku` 扫 cid 137649199 | 第 1 段 1404 条，第 2 段 `success=false` 平台错误；此前 6 段 1824 条的读数更高 | amagi 没有扩大弹幕窗口；保留旧成功回执，把新失败单独登记 |
| B站动态/专栏评论 | amagi `fetchComments` 双排序 | 动态 163 根/提示 243、专栏 4 根/提示 4，与专用 WBI 适配器相同 | 没有新增覆盖；确认是匿名窗口边界，不是排序选错 |
| B站动态详情 | amagi `fetchDynamicDetail` | `-352` 平台拒绝 | 记录边界，不重试 |

`research_wechat_search_baidu.py` 现在显式识别安全验证页，标记 `status=blocked`、`blocked_pages`，立即停止后续页请求，避免把验证页解析成空结果或继续请求。所有新回执的 SHA-256 见 `assets/boundary-receipts-1.6.62/manifest.json`。16 类仍全部 `complete=false`。


## 1.6.63 逐类重新判定（2026-11-20 本地时间新请求）

本轮不是复述历史结论：16 类均重新发起匿名请求，原始回执与 SHA-256 见 `assets/live-receipts-1.6.63/manifest.json`。小预算重跑读数低于此前深跑时，以“本轮读数”和“既往最佳读数”分别记录，不能把本轮重新判定说成覆盖度提升。

| 类别 | 本轮实测 | 已得到的最佳范围（保留历史回执） | 仍未得到的精确原因 |
| --- | --- | --- | --- |
| 微信公众号 + 搜一搜 | 已知文章正文 30711 字；修复 UA 后搜狗两页 20 条真实结果；Baidu 索引在另一请求中又出现验证页 | 百度 site: 索引 20 条→10 篇唯一文章、10 篇正文；搜狗标题/摘要/账号/时间 | 搜狗 `/link` 仍 302 到 antispider；评论接口 `base_resp.ret=-3 no session` |
| 微信视频号 | finder-preview 描述 176 字、作者、计数；REA 场景只观察到 `feed/get_feed_info` 一次 POST | 同本轮 | 匿名 H5 没有评论列表请求，评论交给 `WeixinJSBridge.openFinderView` |
| 快手 + 评论 | amagi 对同一公开作品返回 `unavailable/no_roots`，视频回执 16255 字节、评论回执 794 字节 | 40 条真实根评论，提示 4187 | 子回复端点空数组或超时；再次请求进入 RATE_LIMITED；页面提示互动需登录 |
| B站动态/专栏/弹幕 | 动态 3 页 92 根 + 55 子，提示 243；此前深跑 163 根 + 75 子 | 视频 187 根 + 237 子/提示 428；动态 163 根 + 75 子；专栏 4/4；弹幕 6 段 1824 条 | 匿名窗口外节点与隐藏/删除不可证；多排序集合相同；分段弹幕半匿名 |
| 知乎 | 答案评论 6/6；问题评论端点 403 `need_login redirect=/signin`；圈子/付费栏 404 | 答案正文、回答评论 6/6、文章正文 | 问题评论需登录；圈子接口已下线；盐选是付费内容 |
| 豆瓣小组 | 从公开 explore 进入 5 个主题、177 条回复；直接裸 topic URL 404/403 | 8 个主题、337 条回复 | 裸链接缺站点查询参数会失败；私密组与完整深树不在匿名窗口 |
| QQ频道 | 公开 RPC 14 根 + 3 条内嵌回复，提示 30，`isFinish=1` | 13 根 + 12 条内嵌回复 | 第二页空、排序同集；隐藏/删除未证 |
| 大众点评/美团 | 搜索页 200、17824 字节，正文为扫码登录墙；候选仓库 README 明确登录扫码后才有全量评论 | 携程美食 9 条替代 | 评论 need login；`mtgsig` 由站点 JS 签名且 token 会话绑定；仓库路线要求扫码登录，不封装 |
| 高德/百度地图 | 高德 `poiInfo` 200、363 字节后跳 `_____tmd_____/punish`，处罚页 84760 字节 | 百度地图 28/28 替代 | 高德反自动化挑战；不绕验证码 |
| 闲鱼 | goofish 首页 11466 字节 SSR；旧 MTOP 只读到商品元数据 | 商品标题、描述、价格、图片 | 聊天区是交易双方私信，匿名不可读 |
| 淘宝/京东 | 淘宝评价 5203 字节登录跳转壳；京东 `wareBusiness` 31 字节 `no access` | 京东商品元数据与边界回执；淘宝旧 API 回执 | 淘宝 RGV587/登录，京东 601/403/444，旧 `sclub` 端点 404 |
| 什么值得买 | 5 页 100 根 + 65 回复，提示 835/65 | 835/835 根评、68/68 回复 | 隐藏/删除评论和真实服务端父子树未证；本轮小预算读数不作为新上限 |
| 携程/马蜂窝/飞猪 | 携程 ask 与马蜂窝 weng 两次显式新尝试均 URLError；马蜂窝 POI 202 探针壳；飞猪详情 22203 字节、20 条评论、2 条商家回复 | 携程问答/点评、马蜂窝短笔记、飞猪 20 节点 | 当前出口对这两个域名不可达；飞猪提示 203、重复访问验证码 |
| 其余 12 平台 | 沿用 1.6.62 以前的公开样本回执 | 各平台公开正文与有界评论 | 关注流/原生会话/深层回复仍需登录或干净出口；不在本轮 16 类新请求范围内 |

所有条目仍 `complete=false`。本轮没有登录、没有读取 Cookie/令牌/浏览器 profile、没有绕验证码、没有轮换身份；站点自签参数只在内存使用。


## 1.6.64 新增接口级边界证据（2026-11-20）

本轮继续对 1.6.63 留下的具体缺口发起新请求，原始文件与 SHA-256 见 `assets/live-receipts-1.6.64/manifest.json`。没有登录、没有读取 Cookie/令牌值、没有绕验证码或轮换身份。

| 类别 | 本轮新请求 | 实测回执 | 判定 |
| --- | --- | --- | --- |
| 知乎问题评论 | 同一匿名会话先打开问题页再请求 `questions/19550225/comments` | 预热页 403；评论端点仍 403 `need_login` | 匿名会话不产生可用评论态；此前 Tardis referer 变体同样 403 |
| 知乎问题 Tardis 镜像 | `/tardis/zm/question/<id>` 与 `/tardis/landing/zm/question/<id>` | 均 200 但跳到 `tardis/error?status=500` 页面 | Tardis 只镜像答案/文章，没有问题评论镜像 |
| 大众点评 | 移动评论页与 `ugcdetail` | 前者 20363 字节扫码登录墙；后者 596 字节 `code=406` 并返回 `verifyPageUrl` | 评论正文与单篇 UGC 都在登录/验证之后 |
| 高德地图 | `ditu.amap.com/detail/get/detail` 与移动详情 | 分别 84931/84798 字节处罚/脚本外壳，无可解析正文 | 匿名 POI 与评论仍不可读 |
| 携程问答 | PC、移动、`.html` 三种 ask 路由 | 均 200、7435 字节「携程旅行验证 请完成下面的验证测试」；另有 `gs.ctrip.com` 路由 404 | 本轮从 URLError 变成明确验证页；不绕验证 |
| 马蜂窝 | 笔记与 weng 的 www/m 四种路由 | 全部 202、209 字节探针壳 | 当前出口仍被探针挑战挡住 |
| 公共阅读器 | Jina 读携程 ask 与马蜂窝 weng | 两次均 ConnectTimeout | 备用公共阅读器当前出口不可达 |
| QQ频道分页 | 抓取站点自身 `GetFeedComments` 请求体；用响应中的 `attchInfo` 在页面同源重放 | 在线帖子首屏 2/2；第二页 HTTP 200、`retcode=150`、`[oidb] no privilege` | 游标存在，但翻页权限属于登录态，匿名窗口就是首屏 |
| QQ频道旧测试帖 | 再次打开此前 14 根/提示 30 的帖子 | 页面显示「帖子被删除」；评论区 RPC 仍返回历史快照 | 14 与 30 的差异不能再说成“漏读”，该帖已删除 |

所有 16 类仍 `complete=false`。本轮没有新的内容突破；价值在于把若干模糊缺口改成精确的接口级原因。


## 1.6.65 携程问答的真实浏览器突破

此前 `research_ctrip_ask.py` 的纯 HTTP 路线在本轮得到明确验证页；新适配器 `research_ctrip_ask_browser.py` 用全新非持久匿名浏览器上下文打开同一个公开 ask URL，站点自身的 JavaScript 验证在普通浏览器中完成后，页面渲染出问题标题、提问人与时间、全部 2 条回答、每条有用数和 11 条相关问题。适配器只投影当前 DOM，保存渲染结果和网络原件与 SHA-256；没有人工验证码操作、登录、Cookie 值、令牌、浏览器 profile 或身份轮换，结果仍 `complete=false`。

同一轮里马蜂窝没有同样突破：www/m、`/i/<id>`、weng 详情和旧 pagelet/ajax 端点分别返回 202 探针壳或 `ret=2 failed`；普通浏览器等待 15 秒后正文仍为空。本机 127.0.0.1:7890 代理存在，但经该出口的携程仍跳 `verify.ctrip.com`、马蜂窝仍 202 探针壳，Jina 公共阅读器经该出口 SSLError。GitHub 上两个候选仓库的 README 进一步确认：大众点评更多评论需要 cookie 池和登录，马蜂窝旧爬虫依赖 2017 年的 pagelet 接口。

新增回执见 `assets/live-receipts-1.6.65/manifest.json`。16 类仍全部 `complete=false`；本轮只有携程问答子表面从“不可读”改为“可读到当前渲染答案样本”。


## 1.6.66 浏览器路线复核与豆瓣深读

沿用携程问答成功的思路，在全新匿名浏览器中复核另外三类 HTTP 受限入口：知乎问题页直接返回 `code=40362` 的异常请求 JSON；京东商品页跳转 `pc-frequent-pro.pf.jd.com` 频控页；闲鱼首页显示“非法访问，请使用正常浏览器访问闲鱼”。这些不是本工具可自动完成的正常验证，按边界保留，不尝试绕过。

豆瓣公开话题 `506062472` 用 `comments?start/count` 深读到 34 根、提示 34，以及 10 条回复、提示 10；这比早期有界样本更完整，但隐藏/删除内容仍不可证，结果继续 `complete=false`。原始回执见 `assets/live-receipts-1.6.66/manifest.json`。16 类仍全部 `complete=false`。


## 1.6.67 微博与高德浏览器复核

全新匿名浏览器打开 `m.weibo.cn/detail/5352434046339577` 能渲染主帖、转发/评论/赞提示和首屏若干根评论及内联回复；但继续滚动 15 次后页面从 21 个卡片变为 88 字符的空壳，不能据此宣称更深层回复可读。现有 API 适配器已有的 213 根/46 回复/15 子回复仍是最佳范围，提示 13646 仍未达到。

高德 `www.amap.com/place/<POI>` 与 `ditu.amap.com/place/<POI>` 都跳到 `/ssr/search` 首页，正文为扫码登录与短信登录提示，没有 POI 评论或问答。新回执见 `assets/live-receipts-1.6.67/manifest.json`。16 类仍全部 `complete=false`。


## 1.6.68 视频号与 QQ 频道回复复核

两个公开视频号 `sph` 短链在匿名浏览器中只能看到描述、作者、地点、日期和四个计数；本次样本的评论计数为 0，没有评论面板。另一个链接显示“此内容暂时无法播放”。因此视频号评论仍不能通过公开分享页读取。

QQ 频道在线帖子的“回复”入口在匿名浏览器中点击后弹出“腾讯频道登录”，网络只出现原有的 `GetFeedComments` 首屏请求，没有子回复 RPC。结合上一轮 `attchInfo` 重放的 `retcode=150 no privilege`，完整回复树的障碍已精确定位为登录态。新回执见 `assets/live-receipts-1.6.68/manifest.json`，16 类仍全部 `complete=false`。
