# 反墙手册 3.2（绕过验证 / 不可读 / 不可达）

本文件是 `deep-research-loop` 与 `agent-wholly-reach` 共用的一层：**遇墙先识别、再换路、全程留痕**。
墙上失败不是研究结论，只是"这一条路今天不通"。任何一级失败都必须产出机器可读的 `reason`，
否则下一次还会从同一条死路开始。

2026-12-10 23:43（Asia/Shanghai）在本机直连实测的矩阵见第 8 节。实测值会漂移，**矩阵要能自己刷新**：
`python scripts/drl.py websearch probe` / `python awr.py platforms --probe`。

---

## 1. 什么时候算"墙"

优先级从高到低，命中即停：

| 类别 | 判定 | 典型信号 |
|---|---|---|
| 配额 | `HTTP 402` / `insufficient_quota` | `Insufficient Balance` |
| 验证码 | 200/202 + 挑战页 | `antip=`、`SourceVerifyCode`、`选所有含…的方块`、`Verifying your browser` |
| CF 挑战 | 200 + 中间页 | `Just a moment`、`__cf_chl`、`cf-challenge` |
| 安全检测 | **200 但正文极短** + 检测文案 | `正在进行安全检测`、`访问验证`、`请完成验证` |
| 登录墙 | 200 + 登录提示 | `请登录后查看`、`sign in to continue` |
| JS 壳 | 200 + `<div id="root"></div>` / 无 `__NEXT_DATA__` / 可见文本 < 200 字 | 需脚本渲染 |
| 出口不可达 | 连接层失败 | `DNS_FAIL` / `CONNECT_REFUSED` / `TLS_ERROR` / `TIMEOUT` |
| 出口被风控 | 403/451 + 区域页 | 特定 ASN / 地区被封 |
| 改写结果 | 200 + 结果与 query 无关 | 搜索端把 query 换掉 |

**关键教训**：`36kr.com` 直连会返回 **HTTP 200**，正文却只有 56 个字符的"火山引擎 正在进行安全检测"。
只看状态码会把墙当成成功，然后拿这段文字去写报告。判定必须同时看 `status + 可见文本长度 + 指纹`。

---

## 2. 搜索层：不许只有一个后端

调度顺序（`research_search_backends.py`，两者共用同一套 provider 语义）：

1. `last_good`（上次成功的 provider，缓存于 `--cache-dir`）
2. `ddg_lite` → `ddg_html` → `bing_cn` → `baidu` → `so360`
3. RSS / API 类（稳定、无验证码）：`bing_news_rss`、`google_news_rss`、`hn_algolia`、`arxiv`、`github`
4. 轮换实例类：`searxng`（**实例级淘汰**，单个实例被挑战不影响 provider）
5. 兜底：`yandex`、`brave`、`marginalia`、`wiki_api`

失败模式与处理：

- `HTTP_402_BALANCE` → 该后端整段禁用（会话内），换下一个
- `CAPTCHA` / `CF_CHALLENGE` → 换后端；同一后端 30 分钟内不再重试
- `IRRELEVANT`（结果与 query 无 token 重叠）→ 视为失败，换后端（防"改写结果"）
- `RATE_LIMIT` → 退避 2 次（0.6s / 1.5s + 抖动）后换后端
- `PARSE_FAIL` / `EMPTY` → 记录，换后端

输出必须带 `attempts[]` 与 `provider_health`，否则无法解释"为什么这轮没找到"。

---

## 3. 内容层：正文取不到时的固定顺序

`fetch(url)` 逐级尝试，成功即停，`via` 写清第几级：

1. **`direct`**：浏览器 UA + `Accept-Language: zh-CN` + 对应 `Referer` + gzip
2. **`json_state`**：从 HTML 里直接挖
   `window.__INITIAL_STATE__`、`__NEXT_DATA__`、`__NUXT__`、`application/ld+json`，
   以及 Next.js App Router 的 **flight 流**（`self.__next_f.push([1,"…"])` 多段拼接后再抽数字）
   —— 即梦 / 可灵那类定价页的价格若在状态块里，这一步就是不消耗网络的解
3. **`jina_reader`**：`https://r.jina.ai/<原始URL>`（实测对 36kr / 腾讯云文档 / 火山引擎文档 5/5 可用）
4. **`wayback`**：`http://archive.org/wayback/available?url=` → `https://web.archive.org/web/2025/<url>`
5. **`cors_proxies`**：`api.codetabs.com` / `api.allorigins.win` / `corsproxy.io`
   —— 实测三个当前全不可用（`corsproxy` 返回 `keyless_legacy_url`），排最后
6. **`browser_render`**：本地无头浏览器（playwright / patchright + chromium 已在 `vendor/scrapling-runtime`
   与 `%LOCALAPPDATA%\ms-playwright`）。**这是唯一会执行页面自身 JS 的一级**：
   CSR 定价页、需要前端签名、以及"HTML 里根本没有数据"的页面只有这一级能解。

### 签名墙：让页面自己签（不要复刻算法）

抖音 `a_bogus`、小红书 `x-s / x-t / x-s-common`、知乎 `x-zse-96` 都是页面 JS 现算的。
用 Python 复刻一遍，平台一改前端就全废。可行的做只有一种：**在本地浏览器里让页面自己签、自己发、我们截响应**。

```
sign_replay.available()                      # 引擎与 chromium 版本是否匹配
sign_replay.capture_api(page_url, pattern)   # 打开页面，截匹配 pattern 的 XHR JSON
sign_replay.sign_headers("xiaohongshu", page_url)   # 调 window._webmsxyw 现铸 X-s/X-t
```

实测结论（2026-12-11）：

| 平台 | 结果 |
|---|---|
| 抖音 | ✅ 视频页自己发 `/aweme/v1/web/comment/list/`（URL 里自带 `a_bogus`+`msToken`），截到 **5 条真评论** —— 我们一个字节都没参与签名 |
| 小红书 | ✅ `window._webmsxyw` 是 `function`，调用约定 `(path, body_string)`；自铸的 `X-s/X-t` 被真接口接受（`/api/sns/web/v1/system/config` → 200 `code:0`）。`/api/sns/web/v1/feed` 仍 406，因为缺真实 `note_id + xsec_token`（业务前置，不是签名问题） |
| 知乎 | ❌ 匿名访问被 302 到 `/account/unhuman`，页面 title「安全验证 - 知乎」，**XHR 根本不发出** —— 机制没问题，卡在会话 |

三个实现细节（踩过才知道）：
- 小红书相对路径必须发到 `edith.xiaohongshu.com`；发到 `www.xiaohongshu.com` 同路径返回 `500 create invoker failed`。
- `200` 也可能是 404 HTML 页（`/404/sec_v…?redirectPath=…`）——`ok` 必须要求 **200 且 JSON**。
- capture 只能拿到"页面自己愿意请求的东西"：匿名 explore 首页只发 `system/config`（`-101`），不会发 homefeed。

所以 `awr get` 的 `--sign-replay auto` 只在**其它路由全空**时才开浏览器；`sign_replay.productive:false`
表示截到了响应但没有正文行，别把它当成"拿到了"。

### `--prefer price`：镜像"成功"可能是假成功

实测：即梦定价页经 jina 返回 18k 字，看着成功，实际是跳到 `/ai-tool/home` 的营销外壳，**零价格**。
所以取数字时必须用质量闸而不是状态码：

```bash
python scripts/drl.py fetch "https://jimeng.jianying.com/ai-tool/pricing" --prefer price
# attempts: direct ✗ → json_state ✗ → jina_reader ✗(no_prices_in_mirror_text)
#           → wayback ✗ → cors ✗ → browser_render ✓
# prices: 0.08 / 0.15 / 4.2折 / 6.05万积分
```

规则：`--prefer price` 时，任何一级返回的文本里 `extract_prices()` 为空就不算成功，继续往下降。
`--prefer text`（默认）只看"有没有正文"。

### 浏览器级什么时候自动触发

`--browser auto`（默认）只在两种情况下渲染，避免每次调用都付 2–10 秒：
* 直连是 **SPA 壳**（200 但可见文本 < 150 字，或命中 `js_shell`）
* 调用方要求 `--prefer price`

`--browser on` 强制；`--browser off` 关闭。渲染默认 `block_assets=False`——实测屏蔽 CSS/字体后
即梦的 `innerText` 直接变成 0 字符（初始态靠样式表控制），所以"为了快而屏蔽资源"在这类页面上是自欺。

---

## 4. 平台层：把"封禁/登录"翻译成"换路"

先量一次，再谈"读不到"：

```bash
python scripts/drl.py platforms --format table            # 可达性（快，缓存 1h）
python scripts/drl.py platforms --deep --query "AI 副业"   # + 每平台一次 site: 检索
python awr.py platforms --probe all                       # AWR 侧 38 平台实测矩阵
```

`--deep` 的 `readable_with_results` 才是"真能读"的证据；`reachable` 只说明域名通
（知乎首页 501 字是登录页，网络全通但匿名读不到内容）。

**软墙阈值**：`captcha / cf_challenge / security_check / js_shell` 只有在**可见正文 < 600 字**时才算墙。
理由：bilibili 首页 780 字里就带着登录弹窗的验证码文案，早先版本把它误判成 `ssrf_proxy`/`captcha` 墙；
zhihu 首页的"验证码登录"按钮同样被 `captcha` 这个裸词误伤。判定看的是"有没有正文"，不是"有没有这几个字"。

| 平台 | 匿名链（有序） | 卡点 |
|---|---|---|
| 公众号 | 正文直取 → `research_wechat_mp_article` → `research_wechat_search_baidu` → `research_sogou_wechat` → `research_wechat_index_body` | 评论需会话/客户端桥 |
| 微博 | `m.weibo.cn` 移动端 → `research_weibo_public` → `research_weibo_search`（visitor cookie）→ `research_weibo_jina_hotflow` | 深度翻页会 `LOGIN_REQUIRED` |
| 知乎 | `research_zhihu_question_answer_corpus` / `research_zhihu_tardis` → jina → 公开 API | 盐选/私密 |
| 小红书 | `research_xhs_notes` / `research_xhs_ssr_state`（SSR `__INITIAL_STATE__`）→ `research_xhs_dom_full` | 需 `xsec_token` + `xsec_source` |
| 抖音 | `research_douyin_video` → `research_douyin_abogus`（`a_bogus`）→ 分享页 `iesdouyin.com/share/video/<id>` | 分享页免签但字段少 |
| B站 | `research_bilibili_wbi_search` → `research_bilibili_wbi_comments` → `research_bilibili_article_wbi_tree`；字幕走 `player/v2` 的 `subtitle.subtitle_url` | 无字幕时退弹幕/简介 |
| 快手/贴吧/豆瓣 | 各自 `research_*` 适配器 → jina → wayback | 部分需 cookie |

`PLATFORM_BLOCKED` / `LOGIN_REQUIRED` 之后必须给出 `fallback_chain`（下一批可试的路由），
而不是一句错误就结束——用户的原话是"只剩 bilibili 真正可用"，这正是没有 fallback 链的后果。

**端点表（实测，不是清单文学）**：`agent_wholly_reach/platform_endpoints.py` 收录 10 平台 60 级真实端点，
每级标注 `confidence`：

| 平台 | verified（当天真打通看到数据） | 卡在哪 |
|---|---|---|
| 微博 | 7 级：`genvisitor2`→`incarnate` 拿 `SUB/SUBP`；`container/getIndex` 10 条卡；`comments/hotflow` 20 条评论；`ajax/statuses/search` | `container` 匿名**只有第一页**（`page=2`/`since_id` 一律 `ok:-100`），深翻只能走 search 或会话 |
| B站 | 6/6 全通：`nav`→WBI→`wbi/search/type` 20 条→`x/v2/reply/wbi/main` 20 条根评→`player/v2` 字幕→unsigned 兜底 | `pagination_str` 必须一起签名 |
| X | 3 级：`syndication`→`fxtwitter`→`vxtwitter` | `api.twitter.com` 需真 Bearer；`TweetDetail` queryId 会轮换 |
| Reddit | 3 级：`arctic-shift` posts/ids/comments | **必须 ~5s 节流**（否则 422）；官方 `.json` 403/TLS EOF |
| 抖音 | 2 级：`v.douyin.com` 短链 302、`iesdouyin` 热榜 | `aweme/detail` 403 `ArgusSecurityPlugin`；share 页是 `video_layout:null` 壳 |
| 公众号 | 2 级：`/s/{short_id}` 4.9 MB 正文（`js_content` 在字节 1183688） | 评论需 `pass_ticket`；搜狗微信是 **0 字节 antip 空响应** |
| 知乎 | 0 | IP 级 `unhuman` 墙（HTML 与 API 都 40362，jina 也落到 `/account/unhuman`）→ 只能住宅代理或浏览器签名重放 |
| 小红书 | 0 | `feed` 406 在 token 前先验 `x-s`；SSR 壳 `noteDetailMap=0` |
| Instagram | 0 | `web_profile_info` 404 login 壳；需真 `doc_id`（从 `/static/bundles/*.js` 搜 operationName 旁的数字） |
| TikTok | 0 | `item_list` 空 body、`comment/list` `status_code:5`、oembed 退化成 542 B 壳 |

`hypothesis` 26 级就是"还没证据说它能用"。别把假设当能力。

**不可达 vs 被封**要分开记：DNS/TLS/超时/出口风控属本机网络侧，
`doctor` / `boundaries` 必须能区分 `UNREACHABLE_*` 与 `PLATFORM_BLOCKED`。

**匿名到顶后自动升级**（`awr get`）：`L0 anonymous` → `L1 anon_cookie`（自己拿访客 cookie 重放，仍算匿名）→
`L2 browser_profile`（读本机浏览器已有会话，改记 `authorized_session`、不计入匿名覆盖）→ `L3 authorized` → `L4 client_bridge` → `L5 human`。
实测：L1 能拿到 weibo 的 `XSRF-TOKEN`、x 的 `guest_id/ct0`、xhs 的 `abRequestId`、bilibili 的 `buvid3`，
但**拿到 cookie ≠ 拿到内容**——weibo 仍回 19 字 "Sina Visitor System"（缺 `genvisitor` 握手），
所以升级成败要按"有没有数据"判，不按"有没有 cookie"判。

---

## 5. 检索质量：引流内容不是噪声，是污染

B 站搜"AI副业 亏钱 劝退"会返回"林豹一站式变现平台，每天日入上千""用手机听歌一天 650""看广告赚米"
外加可疑外链 `fk.m3xm.cn`。这不是排序差，是有人在做 SEO 收割。

`score_junk(item)` 打分维度（≥0.6 默认丢弃，`--filter-junk auto`）：

- 引流话术：`日入`、`日赚`、`月入过万`、`看广告赚米`、`免费带`、`私我`、`加V`、`一站式变现`、`招收学员`
- 可疑外链：非白名单域名 + 短链/推广形态（`fk.*`、`t.cn`、`?ref=`、`?invite`）
- 刷量指纹：同标题重复 ≥2 次、标题 emoji/感叹号堆叠、`【…】` 钩子模板

被过滤的条目要保留在 `quality.examples` 里，证明"我看到了但判为污染"，而不是悄悄删掉。

---

## 6. 审计层：证据分层，软硬分离

原来的规则把"摘要级来源"逼成二选一：标 `reviewed=false` 削弱结论，或者不入账丢信息。
现在的规则：

| 层级 | access 取值 | 作为 reviewed 边的条件 |
|---|---|---|
| `full_text` | `opened`、`fulltext_via_search` | `content=valid` + `locator` |
| `snippet` | `snippet_verified`、`snippet_only` | 额外必须 `quote`（≤500 字摘要原文）+ `about`（这段摘要支持哪个判断） |
| `metadata` | `metadata_only` | 只能用于 `relation=context`；用于 `supports` 直接报错 |
| `none` | `inaccessible` | 不可作为证据 |

- `hard_pass`：只由**硬缺陷**决定 —— 悬空引用、未引用高风险句、不可访问来源、口径冲突
- `strict_pass`：在 `hard_pass` 之上再要求 `snippet_level_citations == 0`（= 旧语义）
- `summary.full_text_ratio` 与 `evidence_mix` 必须报出来，让读者知道全文覆盖率
- claim 的 `evidence_grade`：全全文=A，含摘要=B，仅元数据=C，无审阅边=D；
  B/C 必须在正文里写明残余风险

**这不是放宽标准**：摘要级要付 `quote + about + 残余风险` 三项代价，而不是随手标一个 true。

---

## 7. 研究层：同一事实的三家转述不算三条证据

`info_gain` 原来按 `origin_family` 字符串算新颖度，于是"每家媒体转述同一事实"每轮都重置计数器，
"连续 N 轮无新证据"永远触发不了。

现在以 **事实身份** 为准，两级判定：

1. **显式 `fact_key`（语义级，优先）**：来源写了 `{"fact_key": "rate_2026q4_usdcny"}` 就按它判。
   "一手报道 / 转述A1 / 转述A2"标题完全不同，机器看不出是一件事——标同一个 key 即一条事实。
2. **`sha1(归一标题 + 数字集合 + 3-gram)`（字符串级，兜底）**：能自动吃掉"只差媒体名"的转载
   （` - 36氪` / `_新浪财经` / `| TechCrunch`），自动化，但**不猜语义**。

- 同身份 → `duplicate_transcriptions`，不计入 `new_fact_signatures`，转载带来的新家族字符串进 `syndicated_*`
- `stagnant` = 窗口内 `new_fact_signatures == 0` 且 origin/measurement 家族与反证均无新增
- 出现大量转载时给 `de_duplicate_syndication` 建议：换证据谱系，不是换关键词
- `--ignore-duplicates` 回到旧的纯字符串计数（对照诊断用）

签名的碰撞边界（会误判成同一事实）：模板化标题只换日期、标题极短/为空、`32%` 与 `32 亿` 数字集相同。
规避办法是**标题写长、区分词（"辟谣"/"上修"/主体全称）放标题前部、期次写进标题**，并用 `fact_key` 兜住语义。

计算侧同步收紧：`calc` 的 `source_id` 现在做**主题一致性**校验
（input 名/单位/locator 与 source 的 title+locator+note 的 2-gram Jaccard，默认阈值 0.15）。
把汇率绑到 B 站评论分析会直接报 `weak_topic`，不再是 `all_inputs_grounded: true`。

---

## 8. 实测矩阵（2026-12-10 23:4x – 2026-12-11 00:1x，本机直连/系统代理）

### 搜索后端（18 provider，`drl.py websearch probe`）

可用 10：`ddg_html`、`bing_cn`（中文 query 正常采纳）、`baidu`、`so360`、`bing_news_rss`、`google_news_rss`、`hn_algolia`、`wiki_api`（补 `origin=*` + `Api-User-Agent` 后由 429 转可用）、`github_api`、`baidu_news`。

不可用 8：`ddg_lite`（**在 200 与 202 鸭子页之间来回翻**——正因如此才不能单点）、`searxng`（实例级 "Verifying your browser"）、`sogou`（`SourceVerifyCode`）、`yandex`（CAPTCHA）、`brave`（RATE_LIMIT）、`marginalia`（IRRELEVANT）、`arxiv_api`（查中文 `EMPTY`，查英文正常）、`mojeek`（TIMEOUT）。

### 内容镜像（对一批"被墙"页面）

| 页面 | direct | jina_reader | wayback | CORS 三件套 |
|---|---|---|---|---|
| 36kr 首页 | 200 但 54 字 + 安全检测 → 墙 | ✅ 23–31k 字 | 快照**本身是墙页** → 判失败 | 全废 |
| 腾讯云文档 | 200 + captcha 关键字 → 墙 | ✅ 46k 字 | 快照带安全检测 → 判失败 | 全废 |
| 火山引擎文档 | ✅ 200 + 7k 字 | 备用可用 | ✅ 1.2k 字 | 全废 |
| 即梦 `/ai-tool/pricing` | 200 + 14 字 `js_shell` | ⚠️ 18k 字但跳到首页，**价目拿不到** | 无快照 | 全废 |
| 可灵 `/cn/pricing` | 200 + 68 字 `js_shell` | ⚠️ 17k 字但跳到营销页 | 无快照 | 全废 |

结论：**`r.jina.ai` 是唯一稳定过墙的镜像（5/5 文本）**，但它对 CSR 页面只给外壳；
wayback 只有"快照存在且快照不是墙页"时有用；三个公开 CORS 代理匿名全废（`corsproxy` 返回
`keyless_legacy_url`），因此排最后。

### 浏览器渲染（新增第 6 级，直击"HTML 里根本没有数据"）

本机已有 playwright / patchright / chromium（`%LOCALAPPDATA%\ms-playwright\chromium-1255` 等 3 个版本，
`vendor\scrapling-runtime` 已带库）。实测两页定价：

| 页面 | HTTP 侧结果 | 渲染后 |
|---|---|---|
| 即梦 `/ai-tool/pricing` | 200 + **2.9 MB** HTML，`__next_f`/`__INITIAL_STATE__`/ld+json **全 0 次**，正文 0 字 | ✅ 1.3–2.2k 字，价格 `￥0.08/秒`、`￥0.15/秒`、`4.2折`、`6.05万积分/席位/月` |
| 可灵 `/cn/pricing` | 200 + 139 KB，2 个 ld+json 但无价格，唯一线索是 `/api/user/profile_and_features` | ✅ 1.1k 字，`会员低至 ￥5.99` |

两条硬经验：

1. **必须允许加载 CSS/字体**：`block_assets=True` 时即梦 `innerText` 为 **0 字符**（初始态由样式表控制）。
   为省时间屏蔽资源在这类页面上等于自欺，渲染级默认改为不屏蔽。
2. **镜像"成功"可能是假成功**：jina 对即梦返回 18k 字（跳到 `/ai-tool/home` 的营销页）却零价格。
   取数字必须用 `--prefer price`（无 `prices` 即继续下降），不能看状态码。

### 平台（36 个注册平台实测，缓存 `%LOCALAPPDATA%\agent-wholly-reach\platform-matrix.json`，TTL 1h）

20 可读 / 6 empty / 5 degraded；`tieba` → `403 EGRESS_BLOCKED`、`wikipedia` → `429 WALL_SECURITY_CHECK`（已回退 REST 端点）、
`qq_channel` → `WALL_JS_SHELL`、`boss` → `WALL_CAPTCHA`。期间 `github`/`tumblr`/`instagram` 偶发 TLS 失败被正确标成
`UNREACHABLE_TLS` 而不是平台封禁——这就是"不可达 vs 被封"必须分开的意义。

`find --platforms wechat,weibo` 原先 0 结果（`PLATFORM_BLOCKED`/`LOGIN_REQUIRED`），现在经 jina 渲染的
`site:` 检索分别拿到 5+5 条真实链接（公众号文章、微博原帖）。

矩阵会变。跑一次 `probe` 比相信本表更可靠。

---

## 9. 全部失败时的诚实出口

允许失败的结论是"这条链今天过不去"，不允许的结论是"这个东西不存在"。
失败要写成：

```
S0xx  access=snippet_only  content=valid  locator=<检索工具返回的摘要位置>
      quote=<摘要原文，≤500 字>  about=<它支持哪个判断>
```

并在正文该处标注"摘要级证据，未能取得全文"，claim 标 `evidence_grade=B`。
把不可读伪装成已读，比读不到严重得多。

---

## 10. Windows 执行约定（工具链摩擦已内建处理）

- **heredoc 不存在**：JSON 走 `--payload -`（stdin）或 `--payload-file`，不要写 `<<'PY'`
- **中文乱码**：用 `.\drl.ps1` / `.\awr.ps1` 启动器（内部 `chcp 65001` + `PYTHONUTF8=1` + `PYTHONIOENCODING=utf-8`）
- **`Out-File` 默认 UTF-16 会毒化 `json.load`**：文件一律由 Python 写（内部 `encoding="utf-8"`），
  或 PowerShell 用 `[System.IO.File]::WriteAllText($p,$t,(New-Object System.Text.UTF8Encoding($false)))`
- 手工编辑脚本时注意 BOM：用编辑器/Python 写，别用 `Set-Content -Encoding UTF8`（PS 5.1 会加 BOM）
