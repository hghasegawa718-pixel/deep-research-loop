<h1 align="center">🔬 Deep Research Loop (v3.2.0)</h1>

<p align="center">
  <strong>极高强度证据驱动深度研究 Agent Skill：4 大专精模式 · 红队盲审 · ACH 竞争假说 · 逐句溯源 · 全量评论定量 · 计算沙盒 · 全球一手信源与 30+ 社媒取证</strong>
</p>

<p align="center">
  <a href="https://github.com/hghasegawa718-pixel/deep-research-loop/actions/workflows/ci.yml"><img src="https://github.com/hghasegawa718-pixel/deep-research-loop/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/hghasegawa718-pixel/deep-research-loop/releases"><img src="https://img.shields.io/github/v/release/hghasegawa718-pixel/deep-research-loop?style=flat-square" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square" alt="MIT License"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?style=flat-square" alt="Python 3.10+"></a>
  <a href="SKILL.md"><img src="https://img.shields.io/badge/Agent_Skill-v3.2.0-10B981.svg?style=flat-square" alt="Agent Skill 3.2.0"></a>
</p>

`deep-research-loop` 是面向复杂综述、商业尽调、学术技术深潜、事实核查与舆情定量分析的**证据驱动研究循环技能（Agent Skill）**。每轮研究只推进能真正改变结论的证据缺口：用原始一手资料补齐、用可复现计算沙盒测算、用 ACH 竞争假说与独立红队盲审反证，最终输出绑定回执与证伪触发器的深度报告及零依赖交互式证据图谱 HTML。

> **⚠️ 给新会话与路由器的高优先级提示（2026-12-22 事故补丁）**<br>
> Agent 在未调用 `skill` 工具前，通常只能看到技能的 `name` 与 frontmatter `description`，看不到本 README 或 SKILL 正文。因此强制启动门已同时写入 `SKILL.md` 的 `description` 与 `plugin.json` 的 `description`：**只要任务匹配深度研究、事实核查、溯源、尽调、综述、舆情分析，先把“调用 skill 后第一件事是问用户选模式”作为入口规则；未得到模式选择，不得搜索、抓取、初始化、抽帧或输出研究结论。** `detective` 可用于公开信息调查/失传媒体溯源，也可与 `forensic` 组合。正文与 README 都有规则仍被漏掉，属于主代理执行失败，不是用户没选或规则未写；新会话更必须在首条回复就补上这个问题。

> **架构定位（2026-12-21）**：`agent-wholly-reach`（AWR）是**平台获取层**；`deep-research-loop`（DRL）内置同一套完整平台获取层（`awr.py` / `awr.ps1` / `agent_wholly_reach/` / 全平台适配器 / `assets/wmn-data.json`），再叠加 ACH、审计、计算、证据图谱、侦探与写作等研究能力。只取数时两套等效；DRL 可直接 `python awr.py get ...`，无需另装 AWR。AWR 是 DRL 获取层的子集，不包含 DRL-only 的研究/写作工具。

> **🚦 工具调度事故补丁（2026-12-26）：不是“二选一”，而是并发搜索＋反爬分层升级。**<br>
> 修正 12-23 过度串行化的写法：**检索阶段，通用 `web_search` 与各目标平台的专用搜索（AWR `find/route/get/analyze/search/run` 或平台专用 adapter）必须同时并发、互补去重**，不得全程只用通用搜索，也不得把二者写成“先 AWR 后搜索”的串行替代。**遇反爬/风控（403、验证码、登录墙、JS 壳）时，先按当前平台找并尝试该平台专用适配器/原生通道（`awr route/boundaries/walls`、B站WBI、贴吧aiotieba、Nico/YouTube API 等），确实解决不了才升级 Scrapling、CloakBrowser 等通用反爬/渲染工具**（如 `research_scrapling.py --mode stealth --solve-cloudflare`、`research_cloakbrowser.py --wait-ms 30000 --timeout 150`），并记录 `platform_adapter_attempt → generic_antibot_tier → status → fallback_reason`。详表见 SKILL.md「工具调度硬闸门」。

> **📚 当前版本与职责导航（2026-12-27，先看）**
> - **规模**：DRL **347** / AWR **333** 个自有脚本；runtime **42**；通用爬虫栈 **8/8 OK**；无付费/API-key 脚本（已删除 18 个）。
> - **职责顺序**：①平台专用适配器 `scripts/adapters/<平台>/`（首选；原生 API/SSR/专用解析）→ ②公开 HTTP/正文解析 `research_fetch_shim.py` / `research_fetch_fallback.py` / `research_extract.py` / `research_mdream.py` → ③TLS/HTTP2 指纹 `research_scraptool.py` / `research_curl_impersonate.py` / `research_scrapling.py --mode fast` → ④无头 JS `research_browser_render.py` / `research_crawl4ai.py` → ⑤隐身浏览器 **`research_cloakbrowser.py` 仅作最后公开页后备** → ⑥结构化批量 `research_scrapy.py` / `research_crawlee.py` → ⑦文档/媒体 `research_markitdown.py` / `research_pdf_*` / `research_media_full_read.py`。完整职责/禁用条件见 [`docs/adapter-audit/ROLES.md`](docs/adapter-audit/ROLES.md)。
> - **CloakBrowser 职务**：只在“平台专用适配器已试且失败 + 普通 HTTP/TLS/无头渲染仍不可读 + 目标为公开页且确实需要 stealth Chromium 指纹/JS + 无登录/CAPTCHA/付费要求 + 有约 16s/页预算”时调用；默认不是首选；不用于静态页/JSON/RSS/文档/批量抓取/登录墙/CAPTCHA/付费墙。调用写 `--output-dir`（无 `--json`）并保留回执；先查 `research_browser_render.py --check`、`research_crawl4ai.py --health`。
> - **搜索兜底**：`research_xhs_search.py` / `research_douyin_search.py` / `research_zhihu_search.py` / `research_so360_ecommerce.py` 在 360 公共索引为空时自动调用共享 `scripts/runtime/research_yahoo_index.py`，统一标注 `source/index_fallback=yahoo_public_index`，不冒充平台原生搜索。
> - **文档导航**：[ROLES.md](docs/adapter-audit/ROLES.md) · [RUNTIME_CRAWLER_GUIDE.md](docs/adapter-audit/RUNTIME_CRAWLER_GUIDE.md) · [PLATFORM_LIVE_MATRIX.md](docs/adapter-audit/PLATFORM_LIVE_MATRIX.md) · [CAPABILITY_MATRIX.md](docs/adapter-audit/CAPABILITY_MATRIX.md) · [ANTI_MISTAKES.md](docs/adapter-audit/ANTI_MISTAKES.md) · [CATALOG.md](docs/adapter-audit/CATALOG.md) · [VERIFICATION_GAPS.md](docs/adapter-audit/VERIFICATION_GAPS.md) · 逐脚本 `docs/adapter-audit/groups/`。
> - **清理/实测摘要**：已删付费/API-key/凭据 18；8 个此前误删的平台适配器已恢复。已修复/重测：Facebook permalink 110 评论、TikTok meta（tt raw/TikWM 兜底）、Amap search/review（poiInfoPlan/cohz-amap 兜底，20 条评论）、QQ comments/replies（headed browser，旧帖 13 根/52 回复 complete=true）；Douban group_topic 代码已加 rexxar 回退；机房出口 403 风控，切换手机热点 223.104.87.46 后实测 status=ok、标题《冬季俄罗斯 跨年十日大成功！》、67 条回复（via=mobile_rexxar_api）；平台真实回归见平台矩阵；`mdream` 复测成功；Camoufox health ok 但 live 曾挂起；写门禁/隐私门禁实测见 `VERIFICATION_GAPS.md`。

## 豆瓣 IP 风控与小组读取（重要，2026-12-27）

> 豆瓣小组话题/评论接口对出口 IP 极敏感。**不要把 403 `need_permission` 当成脚本失效、空结果或普通验证码，也不要连续重试。** 先验证当前出口；风控可能表现为“需要登录”，也可能只是该出口 IP 被限流。

### 实测对照（同一脚本/同一 topic）

| 出口 | `www.douban.com/group/topic/...` | `m.douban.com/rexxar/api/v2/group/topic/...` | 结果 |
|---|---|---|---|
| 机房/VPN `154.64.226.183` | `403` → `sec.douban.com`（“有异常请求从你的 IP 发出，请登录使用豆瓣”） | `403 need_permission`（“访问方式有点像机器人程序，请登录”） | 失败；但同出口签名 Frodo `/api/v2/book/1084336` 仍 200，说明是小组接口/出口风控 |
| 手机热点 `223.104.87.46` | 可访问 | `200`，返回 `title/content` | `research_douban_group_topic.py`：**`status=ok, topics_returned=1, replies_returned=67, via=mobile_rexxar_api`**（`rexxar_topic` 74687B / `rexxar_comments` 84428B） |

- 外部资料：`gooliu/douban-mini` README 记录 `need_permission` 应归为“需要登录”，RSSHub #23277 要求 `DOUBAN_COOKIE`；但 RSSHub #24327（2026-12-23）也证实同一移动 API 在干净 IP 上可直接读取 60 个 topic，随后该测试 IP 被豆瓣封控。**因此先换出口验证；干净住宅/热点 IP 仍 403 时再考虑登录态。**
- 当前脚本行为：`research_douban_group_topic.py` 先读 HTML，失败后自动回退移动 **rexxar v2 API**（`/rexxar/api/v2/group/topic/{id}` + `/comments`）；`research_douban_comment_replies.py`、`research_douban_rexxar_tree.py` 同属 rexxar 路线。**当前豆瓣适配器均为匿名读取，不读取 Cookie/Token**；需要登录态时须另配授权会话，不能靠改 UA/CloakBrowser 解决。
- 使用建议：
  1. 先验证当前出口（见下方命令），返回 `HTTP:200` 且 JSON 有 `title`/`content` 才运行；
  2. 遇 403：**停止连续重试**，切手机热点/住宅宽带/干净代理（`--proxy http://HOST:PORT`，脚本只接受无认证的 `http://host:port`；或先建本地 SSH 转发端口）；
  3. 不要用机房/VPS、免费代理或高频批量；RSSHub 实测连续读取 60 篇后 IP 被封；同一 topic 取到后缓存结果，批次间留间隔；
  4. 风控可能持续数十分钟到数小时；换出口后先小流量验证。记录 403/404/验证页回执，**不能把 403 写成“0 条评论”**。
- 快速验证当前出口：

```powershell
curl.exe -sS -m 20 -A "Mozilla/5.0" `
  -H "Referer: https://m.douban.com/" `
  -w "`nHTTP:%{http_code}`n" `
  "https://m.douban.com/rexxar/api/v2/group/topic/506062472"
```

- 干净出口验证通过后：
```powershell
python scripts/adapters/douban/research_douban_group_topic.py `
  --topic-url "https://www.douban.com/group/topic/506062472/" `
  --output-dir out/douban
```

## 开工闸门（DRL强制）：先问用户选模式；换线必须再确认

**任何任务开始前（先于初始化、检索、取数、抽帧、写报告），Agent 必须先向用户问一句并等待选择：**

> “这次要用 DRL 的哪种研究模式：`forensic` 法证/事实核查、`academic-tech` 学术/技术深潜、`due-diligence` 商业/投研尽调、`opinion-quant` 舆情/社媒定量（可单选或组合）？如果这是公开信息调查/失传媒体溯源，也可加/改走 `detective` 侦探工作线。你希望选哪种？”

- 用户明确选定前不按默认模式开工；若用户本次请求里已经明确指定了模式，可复述确认，不必重复追问。
- 确认后写下：本轮模式（或组合）、选择理由、启用的工具链与交付门槛；再进入初始化/研究。
- **换线前先报告并让用户决定**：任务推进中出现新证据、题型变化、当前工具链不适用、需要增加组合或风险/口径改变时，不要静默切换。先向用户说明：①当前模式与已完成工作；②触发换线的事实/证据；③建议换/加哪条模式及原因、将启用哪些工具/提高哪些门槛、哪些既有结论需重核；④其他可选路线与代价；然后问“下一步你决定换哪条模式？”。
- 用户确认前保留当前模式，并在回复/案卷记 `模式变更待确认`；未经确认不得把旧模式产出按新模式门槛结案。
- 所有模式都可叠加上述“B站视频逐帧+音频转写”硬规则；模式决定的是研究工具链/证据门槛，不是跳过取证的理由。

## 视频平台取证：候选视频必须尽可能下载 + 逐帧画面 + 独立音轨转写（DRL/AWR 同一硬规则）

> 适用于 **B站、YouTube、抖音、快手、TikTok、Instagram Reel/视频帖、X 视频、微信视频号、微博视频、Tumblr 等一切视频平台**，以及本地视频/录屏/转载/合集。**候选视频不能只停留在标题、封面、简介、评论、字幕或平台摘要：必须尽可能把可访问的原视频/音频实际下载到隔离目录（记录 URL、大小、SHA-256、分辨率/时长/编码），再做画面 + 音轨 + 元数据 + 字幕/评论交叉核验。** 只拿到标题、简介、字幕、评论、ASR 文本或几张代表帧，都不算读完视频；音乐/无旁白/纯字幕视频也要抽帧细看并检查音轨静音/环境声/音乐。

1. **候选筛选与下载（先下载，再判断）**：从搜索/列表/评论/推荐/合集/账号时间线发现的候选视频，先保存候选 manifest（平台、URL/ID、标题、作者、时长、封面、发现来源/时间）；对**所有进入最终候选、拟引用或拟以“同源/排除”为由处理的公开视频，尽可能实际下载本体**，不要只看标题/封面/评论就排除或下结论。下载优先用随包 `research_video_ytdlp.py --mode video ...` 或 `research_media_full_read.py --url ... --output-dir ...`（具体参数按脚本 `--help`；支持有界大小/时长/本地文件）；保留原文件/哈希/大小/时长/分辨率/编码。优先原清晰度；受大小/地区/登录/DRM 限制时记录降级/缺口，**下载失败必须有回执**（URL/ID、平台、错误、尝试过的工具/通道、是否找到镜像/复用本地文件/录屏）；不能悄悄用搜索摘要/评论替代视频本体，也不能把“未下载”写成“已看完”。
2. **先保存元数据与可得字幕**：`python awr.py get "<视频URL>" --format json --full --save meta.json`（或平台专用适配器）记下平台/ID/作者/标题/发布时间/时长/字幕状态；这些只是索引，不替代原画面与原声。
3. **画面通道（逐帧截图细看）**：下载公开视频后，用 `ffmpeg` 抽取每个时间点的原始截图（常规至少 **1 fps**；字幕切换、道具、手部动作、快速剪辑、疑点区间用 **2–5 fps 或逐帧**），保留 `frames/<timestamp>_<index>.jpg` 与帧号；先看 contact sheet 定位事件，再用宿主看图工具逐张读原帧。**禁止只看封面/少量代表帧/OCR 文本**；OCR、自动字幕只是辅助，需与实际画面核对。
4. **音频通道（独立转写）**：从同一视频提取音轨（如 `ffmpeg -i video -vn -ac 1 -ar 16000 audio.wav`），用 ASR 生成带时间码的逐字稿；关键台词、专名、数字、年份用更高精度模型、人耳或原始字幕复核。`faster-whisper tiny` 只作初稿；无旁白也要确认静音/音乐/音效情况。
5. **对齐与留证**：每条重要发现写成 `时间码/帧文件名 + 画面实际所见 + 口播/音轨转写 + 两者是否一致 + 置信度`。口播与字幕冲突、广告/植入、二创错配、删帧/拼接都要记录。禁止只凭转写写“视频讲了什么”，也禁止只凭截图猜声音和语境。
6. **推荐工具链**：`scripts/runtime/research_media_full_read.py` 可做下载（有界）/抽帧/联系表/音轨草稿；`research_video_ytdlp.py` 可按需下载/搜索/读取元数据；默认代表帧不够时，必须用 `ffmpeg` 加密抽帧并**逐张人工看图**，同时独立转写音轨。不要用 OCR 结果冒充“看过画面”。
7. **入库与覆盖记录**：把候选 manifest、原视频/哈希、帧图路径、音频转写文件、时间码对照表、下载失败/降级回执写入案卷/报告；写清“候选 N 个 / 实际下载 M 个 / 未下载原因”；结论只引实际逐帧看过、实际听过/转写核对过的片段。

## ⚠️ 真实失败警示：红队 `pass` 不等于事实已被证明（2026-12-22《涅槃》案）

**事故摘要**：主代理先把中文B站/贴吧当成主要语料，得出“没有可靠一手证据证明作者自杀、所谓友人原话没有原帖、现实生死 unknown”；r21 给旧稿 `pass`（0 BLOCKER/MODERATE/NIT），主代理随后宣布“最终交付完成”。用户坚持继续查，才发现仅隔一层：日文 Niconico 评论早在2011年就有死亡说；YouTube评论直接回忆“作者官网BBS有自称朋友的人发帖”；最终红队在 **`6210.teacup.com/mad/bbs`**  Wayback存档中找到2011-08-09署名与官方脚本credit一致的Azathoth第一人称死亡申告全文。旧 `pass` 随之作废。

**为什么会错——给后来者的七条警告**：

1. **`pass` 只表示“本轮审到的稿子与它所依据的语料未发现缺陷”，不证明语料覆盖了真相。** 共同的盲区不会因为多审几轮就变成已排除；红队若只能审给出的材料，只是“对有限语料的一致性复核”。不得把它写成“已完成/已证实”。
2. **先查源平台，再查二手传播。** 日系题材必须先查官网、原发行页、Niconico（含大百科外链、评论区）、旧留言板、5ch、日文博客；B站/贴吧只能证明中文圈怎样传。把最顺手的下游语料当核心，会把“我没找到”错写成“没有”。
3. **“未找到/不可得”是高危否定，必须有反证式检索。** 旧站存档里的一个失效URL不等于原帖不存在；要追按钮目标、URL重定向、旧平台迁移（tcup→teacup）、原生百科外链、多轮存档与不同时段快照。本案红队正是沿Niconico大百科的关联链接找到了“已恢复”的BBS全文。
4. **不要用元数据检索代替内容取证。** 扫标题/简介/标签零命中，不代表评论弹幕、视频口述没有；仅看自动字幕只算线索，关键处须下载、抽帧、独立音轨核听。评论中一句“自称朋友在官网留过言”必须继续追到原帖，不能因第一轮URL查不到就结案。
5. **结论强度必须和证据等级同步重写，不能“标题已定稿、细节慢慢补”。** 新证据出现后，要重开摘要、主结论、置信表、联合假说与红队，旧 `pass` 立即冻结；不得拿旧轮次继续背书。本案从 `unknown/无一手证据` 到2011年原始死亡申告，是中心结论级变更，不是补脚注。
6. **管好红队的可用工具与独立性。** 派红队应明确授权其使用 DRL 目录内所有只读平台检索/抓取/转写/复算工具和原始回执，不只让它读主代理整理后的摘要；开放问题不等于开放取证范围。主代理还要主动给反证方向：去跑源平台、查旧平台迁移、核对存档重定向。
7. **警惕“流程完成感”的诱惑。** 多轮零缺陷、JSON漂亮、哈希齐全，很容易制造“已经真相大白”的错觉。真正交付前再问三句：*我的核心否定是否依赖过窄的搜索范围？最强的来源平台/旧站/评论/口述我是否真的追到底？新证据会不会让当前中心句反转？*

**制度补丁**：本仓已加入「源平台优先原则」与「红队与子agent的源平台复核工具授权」，红队角色必须检查原生源平台覆盖。**以后任何 `pass` 都标为暂定；一旦出现未审的原生源、新原件或中心级反例，立即失效并重开全轮。** 此案永远留在 README 作为反例：不是“没有证据”，而是“在最容易找到原始证据的地方之前就停了”。

## 源平台优先原则（Origin-Platform First，DRL强制）

> 信息先在自己的原生语言、原生平台、原作者/社团所在社群出现，中文B站/贴吧/知乎/公众号通常是下游翻译、转述或再加工。**调查从源头平台走，不从最顺手的二手搬运站走。**

1. **先判源平台**：日系游戏/同人/亚文化先查作者官网、Vector/发行页、DLSite、Ci-en、Pixiv百科、Niconico、YouTube、2ch/5ch旧档、旧个人BBS、日文博客；英文话题先查YouTube/Reddit/X/官方论坛/原论文；国内政策/行业先查原机构。作品名同时搜原文写法、罗马字、英文名、社团名、作者笔名、商品号。
2. **原生入口先穷尽主要面**：官方/作者自述→原平台发布页→原平台视频简介/字幕/评论/弹幕→作者/参与者账号历史→原生语言论坛；之后才用中文B站、贴吧、百科当“线索索引”。二手平台能证明“中文圈这样传”，不能替代原生平台的一手核查。
3. **不要停在搜索摘要/标题**：Niconico/YouTube等视频是证据时，必须进一步扫完整简介、评论、字幕与口述；关键片段下载视频、抽帧看图+独立音轨转写复核，不能只看标题或一段自动字幕。评论中的“自称朋友/官网BBS留言”是重要线索但仍是线索，必须追原帖/原件。
4. **回译去找源头**：把中文说法翻回日文/英文等原生表达（如“友人”“作者”“亡くなった”“失踪”“掲示板”）在源平台搜索；同时查称呼变体、旧站外链、作者官网的BBS/Guestbook/日志。
5. **分层记账**：证据卡标 `native_primary`（原生一手）/`native_secondary`（原语言二手）/`translation_secondary`（翻译/跨语言转述）；核心结论若只靠下游二手而源平台未做主要检索，不得 high/confirmed。报告必须显示“源平台查了什么、得到什么、哪些镜像只在本地圈流传”。

### 红队与子agent的源平台复核工具授权

红队、事实核查子agent、调查子agent**可以使用 DRL 目录内已有的只读平台获取、检索、抓取、转写与复算工具**（包括平台路由/CLI、agent-reach 等可用能力，以及任务 `repro/`、`audit_*_sources/` 中保存的回执），用于独立读取原帖、旧留言板、Niconico、YouTube、B站、论坛、Wayback、API、字幕/评论等来源。不要只读主代理摘要或本地二次整理；能回源就回源核验。主代理派红队时的 prompt 应明确写出这一授权，并给出原始入口与任务目录。工具仅作只读取证；不得改原件或代写主稿。

## 最终交付长文闸门（DRL强制）：没有成稿就不准叫最终交付；红队审的是整篇长文的证据链

> **最终交付物是一篇可直接交给人阅读的完整长文（final long-form article/report），不是 `red-team-packet.json`、审计 JSON、证据卡清单、聊天摘要或几条 bullets。** 没有 managed manuscript 的成稿，不得声称最终交付，也不得叫红队来审 packet。

### 1. 成稿要求（用 `scripts/tools/research_manuscript.py` 管理）
- 初始化/提交章节用 `research_manuscript.py --dir manuscript init/commit ...`，装配用 `assemble`，最后 `check`；最终正文是 `drafts/vNNNN/article.md`（保留 result.json/版本快照）。深度任务默认结构：**开篇/结论先行 + 范围与材料边界 + 方法/证据口径 + 至少3个分析章节 + 竞争假说与反证 + 综合结论/置信度/证伪条件 + 未解与参考文献**；默认规划目标约 3,000 Han 或 1,200 Latin words（用户明确长度优先；短任务也可缩短，但须标明 partial/限制，不得伪装完整证实）。
- **是连贯长文，不是取证日志**：必须围绕用户问题提出中心论点，按背景→证据→推理→反证→结论组织段落；核心判断用自然语言解释“为什么这些证据足以/不足以支持此结论”。内部回执表、抓取日志、审计细节放附录或链接，主文不能被 JSON 术语和逐条维修记录淹没。
- **证据链环环相扣**：每个核心论断有唯一 claim ID；claim → 证据卡/原件哈希/URL+locator → 证据等级 → 推理规则（直接陈述/多源独立/计算/反证排除）→ 竞争解释 → 置信度/证伪条件；章节论点由下一级证据支撑、最终结论由章节论点支撑。不得有悬空核心主张，不得把不在链条上的材料堆进正文；每个高风险数字/日期/主体判断在文中带可定位引用，文末参考文献可跳回原件。
- **主体与口径一致**：按“实体解析/别名桥闸门”区分作品、社团、笔名、账号、现实人；每一段明确谈的是哪个节点；未证明同一性不得用“他/作者”滑动合并。区分 published/updated、文件日期/首发日期、个人/团队、sample/全网。
- **结论先行且可行动**：摘要/结论直接回答用户原问题，分 confirmed / high-confidence / plausible but unverified / refuted / unknown；列出仍未知、为何未知、需要什么证据，以及给读者的准确表述。

### 2. 红队对象：整篇最终长文，而不是 packet 的几句话
- **主审对象是装配后的最终长文（全文从头读到参考文献）+ 必要附录/原件。** `red-team-packet.json` 只是定位索引/元数据附件，不能限定审查范围；packet 没列到的段落、隐含前提、章节间推理跳跃、摘要与正文冲突都在必审范围。主稿未成文、只有 memo/outline/数据包 → 红队直接判 `not_ready_for_redteam`（先写长文）。
- 红队模拟**挑剔的领域审稿人/反方专家**：先独立复述全文的核心问题、中心论点、每个章节如何支撑它（论证图），再抓：①论点与证据不匹配/循环论证/幸存者偏差；②关键前提缺失（实体同一性、因果倒置、样本代表、口径漂移）；③反驳与替代解释被漏掉；④摘要/结论超过正文证据；⑤引用漂移/数字方向错；⑥长文结构是否服务读者（是否只是材料堆、重复、断裂、无关日志）。
- 每条 finding 要指到**章节/段落/句子**并解释逻辑断点：为什么这环支撑不了下一环、需要补什么证据或如何改写论证。只抓数字/回执小错而漏掉整篇推理链断裂，视为红队失职；不得用“packet内未列”为漏审辩护。
- 红队 `pass` 只绑定本轮完整长文的路径/revision/SHA-256；输出 `manuscript_audit`（逐章覆盖、论证图、关键桥、open logical gaps）。每轮后主代理要**重写/升级整篇长文**（不仅是改句子/append 日志），再开新红队轮次，直到全文论证链无 open BLOCKER/MODERATE/NIT。最终回复应交付长文文件，不要把审计 JSON 当最终报告。

### 3. 派红队的 prompt 最小化：别把考点和怀疑清单喂给它

> 错误实例：多轮只发“请核 F01–F07 / 重点检查 RSS updated、日期、star_count、回执 / 只读 packet”，结果红队变成逐项打勾的QA，没有重新思考整篇文章，漏掉“同名不等于同一人”的核心身份断链。**限制审查方向＝替红队关掉它最该发现的问题。**

正确做法：**只给角色、最终长文路径、原始证据入口和交付格式；不列主代理怀疑点，不给上一轮 finding 清单当边界，不指定“只核哪几项”。**
```
你是独立红队审稿人。请通读这份最终长文，独立判断它的证据链是否严谨、环环相扣，能否支撑中心论点和各重要结论。原始证据在 <证据目录/链接>。怎么审、核什么由你决定，不受任何清单限制；请找出所有逻辑漏洞、未证实前提、反证遗漏、过度结论和无法复核之处。把完整审查写入 <路径>，给出 verdict 与具体修改/补证要求。
```
- 多轮重审时给**新版完整长文 + 新版证据包**，让新红队从头通读整篇、自己决定核查路线；上一轮审计只作为历史档案可选附上，不能变成限定考点。
- 可以给输出 JSON 结构要求，但不能在 prompt 里替红队决定“主要审什么”。真正需要提醒的盲区写进通用方法论/红队角色说明，不写给某一个案件的提前答案。

## 实体解析/别名桥闸门（DRL强制）：撞名是默认假说，别名链不许跳桥

> 触发教训：同名笔名同时出现在早期游戏作者与后期音乐账号；红队只验证了“两个音乐账号互链”，主代理与多轮红队却把它当成“游戏作者到2018仍活跃”，直到用户问“就不能是撞名吗？”才纠正。**别名不是身份，账号互链不是项目归属。**

凡涉及人物、创作者、品牌、公司、项目、账号、笔名的研究，开工即建 `identity-map.json`（或报告内同等表）：
- **节点**：游戏/作品、社团、每个署名、每个平台账号、URL、现实主体（未知就写unknown节点）。不要把不同节点先合成一个人。
- **边**：每条身份连接单列 `{from,to,evidence_type,url/quote/date,strength}`；只写直接证据。
- **可作桥接**：官方站直接链接该账号；账号本人自述/置顶/简介明确承认作品；同站同账号可信交叉发布并明确自述；官方账号可验证归属；同一作品发布记录同时带两标识等。仅靠同昵称/头像/画风、都用克苏鲁神名、同语言/同年代/同题材/时间前后衔接、A平台链B平台，都不算跨项目同一人。
- **传递性必须逐跳证明**：Niconico↔YouTube成立，只证明这两个音乐账号同一；不能推出它们=2001–2005游戏作者。缺少 bridge 的结论只能用 `same-person hypothesis` / `collision hypothesis` 并列，核心强度不得写 high/confirmed；把结论限定到证据所属节点。
- **红队强制反证**：每轮先审实体桥（见 `agents/red-team-auditor.md`“先审主体身份”），主动构造同名/易主/共用笔名/粉丝转载/团队多人解释；攻击核心身份前提即 BLOCKER，不因它没写进 packet 的高风险句而豁免。**红队 pass 只绑定本轮 packet 的实体映射与修订；用户/新证据指出未审的桥，自动重开调查轮，不得拿旧 pass 结案。**

## 红队闭环闸门（DRL强制）：证据够了才准开红队；红队→再调查→再红队，直到无可挑剔

> 红队不是用来问“下一步查什么”的头脑风暴，也不是给初稿做礼貌润色。**只有取证足够、准备对外交付的初稿，才准生成 `red-team-packet.json` 并派独立红队。** 红队报告是下一轮调查的输入，不是结案。

### 1. 开红队前：数据充分性闸门（未过闸不准叫红队）
必须全部满足并把回执打包进 packet：
- [ ] **原件已固定**：原始图片/包/网页/API/PDF等已下载或截取，记录 URL、时间、大小、SHA-256/行号或可复核路径；不能只有二手转述或摘要。
- [ ] **主张可溯源**：每条核心主张已绑定来源与证据等级，高风险数字/日期/主体判断有逐句引用；未确认处已写 unknown，不把 medium 写成实锤。
- [ ] **该拿的一手材料已拿**：官方包/原站存档/发行页/原始API/原文/权利要求等能拿到的优先拿；拿不到要有失败回执、访问边界和已试通道，不能把“还没查”当 negative。
- [ ] **竞争假说已展开**：至少列3个互斥假说（含最顺耳的假说能否被反证），写清证伪条件、替代解释（同名/易主/多笔名/版本差异/时间混淆）。
- [ ] **反证已主动找过**：做过独立来源/原始记录/后续更正/撤稿/反例检索；负面的检索范围、条件、命中数写明。
- [ ] **机械质检已跑**：`research_grounding_audit.py` / `research_ledger.py check --delivery --process`（或其等价审计）已运行并留回执；只有真正的现实未知，不是漏查/漏证。
- [ ] **packet完整且盲审隔离**：`red-team-packet.json` 含问题、当前修订号、核心主张、高风险句、来源、原始文件路径、需要攻击的关键假设；不塞主代理未经验证的推理。
> 任一不满足：继续调查或补回执，不能派红队当免费研究员。若误派，红队可判 `not_ready_for_redteam`，主代理回到取证阶段。

### 2. 红队后的强制循环（不是“改完直接结案”）
1. **消化本轮审计**：BLOCKER/MODERATE/NIT 是硬待办。主代理不能“我觉得没问题”压掉；必须先核对原文、补证据或撤回/降级主张，并把每项处理写进新报告。
2. **开启新一轮调查 R+1（必须）**：不是只润色措辞。按红队指出的事实缺口/替代解释回到来源：补下载原包、查存档、核直接API、做对照/计算/反向检索、取相反来源；新增/修订原始回执、哈希、证据卡。若某质疑经核实不成立，写出真实反证与核验记录，供下一轮红队裁决。
3. **生成新修订与全新红队轮次**：报告升版 rN+1、更新 packet（保留旧版和旧审计）、写成新的 `red-team-audit-r{N+1}.json`（不覆盖上一轮）。优先换一个未经上一轮锚定的新红队实例；至少必须只给新修订版 packet 并重新独立核验，不能只要求原红队“快速通过”。
4. **直到红队无可挑剔**：继续“调查→修订→再红队”，直到最终红队给出 **`verdict: pass` 且没有未解决的 BLOCKER/MODERATE/NIT**（只有 VERIFIED/已确认修复）。有任一硬伤就仍是 `revise_required`/`major_rework`，不能称最终通过。
5. **结案闸门**：正式交付/标任务完成前，最后一份红队审计必须是 `pass`，且附审计文件路径、修订号、轮次数。没有红队可用/额度失败/待补证：状态写 `red_team_pending` 或 `blocked`，绝不能自签“通过”，也不能称达最终证实。

## 先读：互联网侦探 AI Agent 防呆（《互联网大冒险》蒸馏）

> 这一节写给执行侦探任务的 AI Agent。侦探能力的核心不是“能打开多少网站”，而是原作者黑八即幽默的取证顺序：**把口碑降级为假说，把平台标签降级为线索，用物证锚定时间与载体，用档案补全谱系，用独立的现实资料交叉验证，最后明确结案**。`detective sources` 的资源地图只是“可以去哪查”的记忆，不是结论本身。

**读序**：本段 → [`references/internet-detective-playbook.md`](references/internet-detective-playbook.md)（方法论/七案/平台实测）→ `SKILL.md` 的“互联网侦探”段 → 运行 `detective sources --query <关键词>`。若工作区有研读全文，先读 `bili-detective/互联网大冒险-侦探方法研读.md` §2“横向蒸馏”。

### 0. 三条总则（先于任何工具调用）

1. **先固定物证，再听故事**：先保存当前最好/最原始的样本，算 MD5/SHA-256、记字节数与元数据，下载/解包只写新目录，不覆盖原件。
2. **平台标签、百科、AI 回答、评论区都可能是二手污染**：把它们当线索；要追问字段最早是谁写的、原始载体是什么。
3. **找不到也要写成“有范围的否定回执”**：查了什么库/站/指纹/时间窗、命中多少、为什么停、下一步要谁或什么条件；别把“没搜到”写成“不存在”，也别把“换道找到替代品”写成“原线复现”。

### 1. 按题型选起手式（原作者第一动作）

| 谜题长相 | 第一动作 | 原型案例 |
|---|---|---|
| 一首歌/一段配乐出处不明 | 核实已有署名 → 找未二压版 → 看编码器/采样率/声道 → 做音色与乐理统计 | SCARSONG、广告小曲 |
| 一张网图/表情包出处不明 | 找最早可信帖 → 同图 MD5 → 追最高清母本 → 读 EXIF/色深/压缩/物理伪影 | 三男生惊讶脸、木屋女鬼 |
| “隐藏内容/不存在的怪/彩蛋” | 拿官方原包并核哈希 → 资产清单 + 数据表 + 代码逻辑 → 像素/字节级验证 | 《3D鬼打墙》The Maze |
| “禁曲/都市传说” | 找最早文本 → 看错别字/机翻/拼凑 → 全球数据库证空 → 找作者本人辟谣 | 三大禁曲 |
| “谁最早/谁开创” | 先定比较维度 → 每个候选钉最早可验证时间 → 原帖原图 → 区分再创作/版权改编 | 熊猫头 |

### 2. 原作者九条铁律（最容易翻车处）

1. **元数据会撒谎，且常是二手的**：平台标题/歌手/百科/AI 摘要可能是转抄、误读或改名重传；先找字段的最初来源。
2. **先证伪最顺耳的假说**：列出至少 3 个互斥假说，每个写“若为真应看到什么、若为假会被什么杀死”。
3. **母本优先**：二手转码/缩放/压缩会销毁证据；用哈希确认候选是否同字节，别拿“看着像”当同源。
4. **物理属性是时间戳与身份证**：8.3 截断名、编码器版本/采样率/声道、字节数、MD5、EXIF/快门/PS 保存时间、GIF 色数等；但**编码器版本只能给工具时间窗，不等于创作时间**。
5. **上传者 ≠ 作者 ≠ 版权方**：闪吧是搬运站、贴吧楼主是发图人、鬼故事作者可能只是抓了张网图；每换一层载体都要重新问角色。
6. **五类时间必须分开**：作品创作时间 / 上传时间 / 编码器或文件修改时间 / 成为梗的时间 / 你找到它的时间。
7. **交叉验证必须独立**：同一来源的多次转述、同一归档的多个镜像不算两条独立证据；≥2 条独立可靠来源同向才升“高置信”。
8. **评论/记忆是线索不是证据**：评论区有一手知情人，也有循环错误答案；每条都要回到原帖/原物/原文。
9. **找不到就诚实结案并留复现链**：负面证据与已证伪同样入账；有新证据就改答案、换源、承认绕远路。

### 3. 必须跑完的调查循环（R0–R7）

```text
R0 立项：把谜题写成 3–6 个可检验问题；列已知时间锚点（最早出现、载体发布日、不可能早于/晚于）
R1 现场固定：保存最好样本；哈希+元数据+快照；原件只读
R2 假说树：至少 3 个互斥假说 + 每个的证伪条件
R3 找母本：沿载体向上游找未被二次处理的版本；用尺寸/采样率/体积/哈希预测去搜
R4 六路取证：物证 / 档案 / 谱系 / 现实世界 / 人 / 否定证据（并行）
R5 交叉验证：同向证据才升级；反例必须解释或改假说
R6 结案：已确认 / 高置信 / 仍未知 / 已排除 / 数据已灭失；失败也是结论
R7 纠错：新证据到来时复核并修改，不护旧结论
```

六路取证的速记：**物证**看字节/魔数/EXIF/编码器/资产；**档案**看 Wayback/CDX/旧站/旧报/旧评论；**谱系**看相似作品是否逐音/逐像素一致；**现实**看地理/建筑/植被/影视/报纸；**人**找作者/亲历者/管理员/原作者辟谣；**否定**写清 0 命中的范围。

### 4. 置信度与措辞（报告只能这样写）

| 等级 | 判定标准 | 写法 |
|---|---|---|
| `confirmed` | 一手实物/原始页面直接证明，且可复现（带哈希/路径/URL） | “已确认：……” |
| `high` | ≥2 条**独立**可靠来源或实物+独立资料一致 | “高置信：……” |
| `medium` | 单一可靠来源或强间接推断（如编码器时间窗） | “中置信/推断：……” |
| `low` | 听写不确定专名、匿名评论、记忆 | “线索/待复核：……” |
| `negative` | 查过但未命中（必须带范围） | “在 X 库按 Y 条件查 Z 次，0 命中” |
| `refuted` | 被一手证据/时间线证伪 | “已排除：……” |

**禁止**：把 `medium` 写成“实锤”；把 `negative` 写成“不存在”；把 `status=ok`/`HTTP 200` 直接写成“内容有效”；把 `near_duplicate` 写成“同一文件”；把“替代源可读”写成“原线复现”。

### 5. AI Agent 十条防呆（高频错误）

1. **HTTP 200 / exit 0 ≠ 拿到真内容**：Cloudflare 挑战页也会 200。必须看 `title`、`text_chars`、正文/摘要；`请稍候…`、`Just a moment...`、`正在进行安全验证`、`安全验证` 都是挑战页，把状态记为 CAPTCHA/阻断，不是成功。
2. **先读产物再下结论**：`detective inspect/compare/wayback/sources` 返回 JSON；先核对字段、哈希、状态码、标题、时间，不要只截一行输出。
3. **资源地图不是真理**：`RESOURCE_MAP`（2026-12-20 为 59 条）是记忆；每条都有 `access`/`caveat`，站点会变，引用前要注明“实测日期/结果”，拿不准就重测并回填。
4. **站内/搜索摘要不是正文**：搜索能返回某标题只证明索引存在；对正文/原图/原文件做出断言前，拿到原始页面或文件。
5. **图片/音频比对先字节后感知**：先 `compare` 看 `byte_identical`；dHash/aHash 只是线索，镜像/裁切/旋转/重压会改变距离；不得拿相似度当作者证据。
6. **下载/解包只读**：第三方 APK、ZIP、IPA、EXE、宏、快捷方式只做 `zipfile`/魔数/哈希清点，不执行、不安装；样本存到 `repro/` 等隔离目录并记录 MD5/SHA-256。
7. **访问失败要有具体回执再停**：记录 URL、状态码或异常、是否重试、尝试的通道（直连/API/Jina/AWR get/Scrapling/CloakBrowser/存档）；不得只写“打不开”就换话题。
8. **验证码/滑块不硬撞**：CloakBrowser 的 `--wait-ms 30000` 可过部分 CF 挑战；优酷滑块用 CDP/CloakBrowser 合成拖拽已实测失败（`zfqzRk`、`WCPNk`），再改 JS 抖动也是空转。遇到付费墙/401/需账号 key/人工滑块，记录缺什么凭据，不再无休止重试。
9. **分层回退，不越权造假**：抓取顺序通常是 直连 requests → 官方公开 API → AWR `get`/Jina 阅读 → Scrapling 隐身（`--mode stealth --solve-cloudflare`）→ CloakBrowser（`--wait-ms 30000`）→ Wayback/Common Crawl → 搜索引擎摘要 → 人工/账号凭据。每层结果分开记，别把后备信源冒充原始信源。
10. **交付要可复核**：写清原始 URL/样本哈希/命令/参数/日期/未解决条件；用 `detective add` 入账、`detective report` 出稿；结尾列出“已确认/高置信/仍未知/负面/下一步找谁”。没有复核过的结论不写成 ✅。

### 6. 工具怎么叫（两边入口不同，功能同源）

```bash
# DRL（平台获取+研究超集；Windows 可用 .\drl.ps1 detective ...）
python scripts/drl.py detective version
python scripts/drl.py detective inspect SAMPLE [SAMPLE2 ...]
python scripts/drl.py detective compare MASTER CANDIDATE
python scripts/drl.py detective wayback "https://example.org/old/" --prefix --from 2000 --to 2012 --limit 500 --out wb.json
python scripts/drl.py detective add --evidence case/evidence.jsonl --kind archive --confidence high \
  --claim "旧站快照含原始母本下载链接" --source "https://web.archive.org/..." --method "detective wayback" --notes "下一步核哈希"
python scripts/drl.py detective report --evidence case/evidence.jsonl --out case/report.md --title "某某案"
python scripts/drl.py detective sources --query wayback
python scripts/drl.py detective sources --category audio_id_api

# AWR（平台获取子集；该入口/脚本已内置于 DRL，同一套参数）
python awr.py run detective <同上子命令>
```

- `inspect`：哈希三件套/魔数/EXIF/GIF 帧与调色板/ffprobe/ZIP 目录/字符串 signals；`mtime` 不是创作时间。
- `compare`：`identical`/`near_duplicate`/`related_candidate`/`different`；只有 `identical` 能说“字节相同”。
- `wayback`：CDX 时间线 + digest 内容版本簇；脚本有 429/5xx 重试，批量请求请降速（Wayback 约 1 req/s；串行 2–3s 更稳），拿到清单后分批扫，别用 10 并发猛冲。
- `sources`：按类别/关键词找历史上的平台与实测回退（`archive`、`audio_id_api`、`fallback_reader` 等）；输出里的 `access`/`caveat` 是经验，不是当前保证。
- `add`/`report`：一条证据一张卡；负面证据也要 `--confidence negative` 入账；报告按置信刻度聚合。

### 6.1 贴吧访问实测（2026-12-20）：别拿 `/f?kw=` 当入口，用 aiotieba 适配器

- `awr.py get "https://tieba.baidu.com/f?kw=失传媒体吧"`、`kw=失传媒体`、`/f/search/res?...` 都返回 `ok=false / stop_reason=WALL_CAPTCHA`；说明页面层仍被验证码挡。
- 具体帖子页 `https://tieba.baidu.com/p/<tid>` 多数可用 `awr.py get <URL> --format json --budget 120 --max 250 --full --no-cache --save out.json` 读到（返回 `root_comment`/`reply` 条目；不保证每个 tid 都成功）。
- **列吧首页/吧内搜索**走随 skill 自带的 aiotieba 适配器（4.8.4，运行时 Python 自动 reexec）：
  ```bash
  # 失传媒体吧首页线程列表（19 条/页，默认按最后回复排序）
  python scripts/adapters/baidu/research_tieba_aiotieba.py --action threads --forum 失传媒体 --page 1 --limit 20 --output-dir repro/tieba_threads
  # 吧内搜索（用吧名限定，不要用 /f/search/res）
  python scripts/adapters/baidu/research_tieba_aiotieba.py --action search --forum 失传媒体 --input "求" --page 1 --limit 30 --output-dir repro/tieba_search
  ```
  结果看 `tieba-aiotieba-result.json` 的 `status/error/items[]`：`threads` 的 `tid/title/reply_count/last_reply_at`；`search` 的 `tid/title/text`。拿到 `tid` 后用上面的 `awr.py get https://tieba.baidu.com/p/<tid>` 读楼层；两者是互补层：aiotieba 客户端接口负责“找帖子”，AWR 负责“读帖子”。
- **判读**：`status=ok` 只表示经客户端接口拿到列表或搜索候选，不表示该帖已解决；搜索页按关键词可能只有几条/被分词；不要伪造“已浏览全吧”。不要把游客无 cookie 的网页抓取失败当成整个贴吧不可读；也不要把适配器可用说成贴吧反爬“完全解决”（页面层仍会 WALL_CAPTCHA）。

### 6.2 搜狐视频作者 feed 与滑块墙（2026-12-20 实测，AWR 新适配器）

- 账号主页 `https://tv.sohu.com/s/follow/authorHome.html?uid=300622406` 的 feed 不是静态 HTML，而是 XHR：
  - `https://hd-pc.my.tv.sohu.com/feed/public/pc/v1/home/list?lastId=&userId=<uid>&num=10`
  - 可用 CloakBrowser 打开作者页时捕获首个响应；`data.feeds` 有 `feedTime / title / content.content_video.{vid,video_name,clips_duration_original,hor_big_pic}`，`data.hasmore/lastId` 可翻页。
  - 普通 requests 直连返回 `{"name":"滑块验证","code":1}`；仅带浏览器页 cookie 或 XHR 头仍过不了。
- 新增适配器：`scripts/adapters/sohu/research_sohu_author_feed.py`
  - `--uid 300622406 --output-dir DIR --max-pages 2 --attempts 3 --wait-ms 10000`
  - 成功：写 `sohu-author-feed-result.json`，`status=ok`、`items[]` 带 title/vid/publish_time/lastId；
  - 捕获不到 feed：`status=blocked, stop_reason=WALL_SLIDER`（不伪造数据）。
- 实测：作者页一次成功抓到首屏 JSON（`sohu_feed_first.json`，82,403B、10条、hasmore=true、lastId=1755158400,11684827），但后续 CloakBrowser 未能稳定复现、直连和普通 cookie 都返回滑块；要翻到2017旧视频需同浏览器会话通过滑块并沿 lastId 分页。AWR 已同步复制该适配器。


- **2026-12-20 后续实测（滑块已实际打通）**：滚动作者主页触发的弹窗是 `tianai-captcha`（`#tianai-captcha-slider-bg-img` 600×360、`#tianai-captcha-slider-move-img` 110×360 RGBA、`#tianai-captcha-slider-move-btn`）。把滑块按 alpha bbox 紧裁、合成白底后，系统 Python 的 `ddddocr.DdddOcr(det=False,ocr=False).slide_match(..., simple_target=True)` 估缺口 x，再在 CloakBrowser 里分30步拖动；失败会换图，重试可多次通过。实测成功翻过多次滑块一路滚到公开 feed 底部：`sohu_dom_2018.txt` 40,824字符，页面显示“没有更多内容了”；最老条目只有 2017-08-14《头发居然是肥皂泡？乐乐天使之泡泡美人鱼娃娃！》，其间从2025-10倒序到2021-10后直接落到2017-08-14一条。全文关键词无《超大甜甜圈的攻击》/“贝尔公主”/“甜甜圈树”（仅2025-08-21有一条扭扭棒甜甜圈手工）。结论：**当前公开搜狐作者 feed 全量已翻到底且无目标；滑块不是当前主要障碍，旧集应是被删除/迁移，不能再把 WALL_SLIDER 当作未翻页理由。**
### 6.3 爱奇艺旧专辑分集 avlistinfo（2026-12-20 实测）

- iQ.com 专辑页（例 `https://www.iq.com/album/小伶玩具2020-2020-19rrhwph45?lang=en_us`）的 `__NEXT_DATA__` 有 `albumInfo.albumId`（此处 251589001），但前端可能显示 total=0/Coming Soon；不代表旧 API 无数据。
- 公开分集 API：`https://pcw-api.iqiyi.com/albums/album/avlistinfo?aid=251589001&page=1&size=100` 返回 `data.total=390`、`data.epsodelist[].name/vid/tvId/playUrl/publishTime`。
- 分页有可用性缺口：size=100 的 page1-4 返回90/87/92/75个，共344个唯一标题，`hasMore` 字段不可靠；要按固定页号请求并记录缺口数。344/390可用标题全文扫描：只命中第321集白雪公主包包、333集白雪演奏、372集植物大战僵尸豌豆攻击，无超大甜甜圈/贝尔公主/甜甜圈树。
- `www.iq.com/search?query=小伶玩具&lang=zh_cn` 的 `__NEXT_DATA__.props.initialState.search.result.videos` 可读，但本次地区返回误召回；不能把搜索结果想当然当完整旧片单。

### 6.4 抖音公开评论分页（2026-12-27 实测；先读再判，别用 0 评论视频判死）

> **常见误判**：拿一个本就 `comment_count=0` 或评论不可用的视频跑 `research_douyin_comments.py` 得到 `no_comments`，就断言“适配器没用/匿名评论拿不到”。`no_comments` 只说明该视频该次匿名窗口没有返回主评；先换一个有公开评论的视频验证。已有适配器本身支持 `--cursor` 分页与 `--count`（最大 50）。

- **单窗读取（第一步）**：
  ```bash
  python scripts/adapters/douyin/research_douyin_comments.py \
    --url "https://www.douyin.com/video/7694940173372575014" \
    --cursor 0 --count 50 --output-dir repro/douyin-p0 --timeout 80
  ```
  看 `douyin-comments-result.json`：`status`、`comments[]`（`cid/text/author/create_time/digg_count/reply_count/embedded_replies`）、`pagination.total_hint`、`pagination.has_more`、`pagination.cursor`。
- **继续下一页**：把上一次返回的 `pagination.cursor` 原样传给 `--cursor`（例如 `--cursor 50`），不要自己猜偏移；直到 `has_more=0`、cursor 不前进或返回空窗。
- **自动多窗合并**（推荐）：
  ```bash
  python scripts/adapters/douyin/research_douyin_comments_pages.py \
    --url "https://www.douyin.com/video/7694940173372575014" \
    --count 50 --max-pages 6 --output-dir repro/douyin-pages --timeout 75
  ```
  看 `douyin-comments-pages-result.json`：`status`、`pages_fetched`、`total_hint`、`unique_comments`、`stop_reason`、`pages[]`、`comments[]`（按 `cid` 去重）。
- **实测基准（2026-12-27）**：视频 `7694940173372575014`，`total_hint=106`；`--count 50` 两窗（cursor 0→50→100）分别返回 51/52 行，按 `cid` 去重后 **79 条**，`has_more=0`、`stop_reason=HAS_MORE_FALSE`。窗口会重叠，`total_hint` 是平台提示而非“应得唯一评论数”；不能把 79 说成 106，也不能说完整评论树。
- **能力与边界**：这是匿名公开主评窗口（web `comment/list` 的 cursor/has_more + 旧 H5 可读正文合并、按 cid 去重；全新匿名浏览器上下文、不读用户 Cookie）。需要 Node/Playwright 浏览器桥运行时可用；若浏览器依赖缺失会报错，不会伪装成空结果。仅主评 + 内嵌回复预览；完整子回复树另走 `research_douyin_child_replies_sfkj.py` 等专项适配器；**抖音关键词搜索是另一条线，匿名仍被 `status_code=2483` 拦，不要拿评论适配器冒充搜索**。

### 6.5 Instagram 评论多路线（2026-12-27 全量审计实测）

> **常见误判**：只跑一次 SSR/免费首屏就断言 Instagram 评论只能付费。现有匿名路线不止一条，且结果都是有界样本。

- 审计中拿到业务数据的路线：`instagram_anon_pagination.mjs`（14 条 GraphQL + 9 条 SSR，doc_id 29066632289630283，has_next_page=true）；`research_instagram_http_comments.py`（9 条）；`research_instagram_adlicio.py`（98 条评论 + 38 条回复，total_hint=15363）；`research_instagram_embed.py` 可用。
- `research_instagram_loggedout_comments.py --post <shortcode> --limit 500` 源码沿 `page_info.end_cursor` 循环并逐页写 receipts；本轮审计未留它的 LIVE 回执（只作为源码确认的候选，不写成已实测全量）。需要验证时再单独跑并保存当次回执。
- 边界：子回复完整树仍需登录；游客 GraphQL 可能间歇截断/限流，重跑前先保留旧回执；`complete=false` 不可写成全量评论树。完整逐脚本字段见 `docs/adapter-audit/groups/B_douyin_instagram_x.md`。

### 6.6 Agent 工具编排：侦探/失传媒体任务先选对脚本，再读领域档案

> 详细案例已拆到 [`references/lostmedia-bilibili-fieldnotes.md`](references/lostmedia-bilibili-fieldnotes.md)（平台接口边界 + 第二至第五辑/27条B站案例 + R0–R9/十诫）。README 只保留“拿起来就能用”的调度规则，不再按日期堆研究日志。完整逐条研读原文在工作区 `bili-detective/失传媒体解密过程-第*辑*.md`。

#### 按任务选首选脚本（DRL：`python scripts/drl.py <组> ...`；AWR：同一组参数用 `python awr.py run <组> ...`）

| 你手上的任务 | 先调用 | 产物/怎么判读/防呆 |
|---|---|---|
| 不确定该查哪些站/工具箱是否可用 | `drl.py detective version`；`detective sources --query <主题>` | 返回能力/资源地图；地图是记忆不是保证，按当前网络重测 |
| 拿到可疑图片/音视频/压缩包/网页 | `detective inspect SAMPLE` | 哈希三件套、魔数、EXIF/编码器/GIF/文本信号；`mtime`≠创作时间；第三方文件只静态清点，不执行 |
| 判断两张图是否同一母本 | `detective compare MASTER CANDIDATE` | 只有 `identical` 能说字节相同；`near_duplicate/related_candidate` 只是线索，不能当作者证据 |
| 旧网页/旧列表/存档时间线 | `detective wayback URL --prefix --from YYYY --to YYYY --limit N --out wb.json` | 看 timestamp/digest 版本簇；429/5xx 降速重试；0捕获≠不存在，也可能是未被抓取 |
| 把发现写进案卷/出报告 | `detective add --evidence case/evidence.jsonl ...`；`detective report ...` | 一条证据一张卡（artifact/archive/search/interview/negative/hypothesis/gap/observation）；负面也入账；报告按置信度聚合，不把medium写成实锤 |
| 贴吧列吧首页/吧内搜/读帖 | `scripts/adapters/baidu/research_tieba_aiotieba.py --action threads / search / thread ... --output-dir DIR` | `threads`: `--forum`；`search`: `--input`±`--forum`；`thread`: `--input`为tid或`/p/<tid>`链接，可`--pages`跟`has_more`。列表/搜索行是候选，必须再开帖；读不到时保留错误码；新运行换输出目录（已有marker需`--reuse-existing`才复用） |
| 搜狐公开作者feed（当前页） | `scripts/adapters/sohu/research_sohu_author_feed.py --uid <uid> --output-dir DIR --max-pages N --num 10 --wait-ms 12000 --attempts 1` | 成功`status=ok`；遇到滑块返回`status=blocked/WALL_SLIDER`，**不能伪造空结果**。公开feed已人工滚到底无目标的边界见6.2；旧UGC `rvideo`接口不是本脚本功能，见领域档案 |
| 旧搜狐rVideo/旧播单边界 | 先读 `references/lostmedia-bilibili-fieldnotes.md` §一 | 页码参数是`number`；旧播单`videos=[]`；v4 `10501` 对一批旧视频普遍相同→只能写“接口不服务这批旧UGC”，**不能当删除/不存在证据** |
| B站案例/失传媒体方案 | 读 `references/lostmedia-bilibili-fieldnotes.md` | 先分忘名/真失传/废稿/假失传/粉丝重建/未证实；再按载体重放；完整报告在`bili-detective/` |
| B站视频取元数据/评论/转写 | 既有WBI/评论适配器；`yt-dlp`、`ffmpeg`、`faster-whisper`见`references/offline-asr-1.6.195.md`等 | 先取元数据/评论；字幕空则音频转写或抽帧联系表。tiny转写专名/年份会错，必须用标题/简介/评论/原片互证；广告段不入结论 |

#### 分层与同步规则（2026-12-21 对齐）
- **AWR = 平台获取子集**：只保留获取层（`awr.py`/`awr.ps1`、`agent_wholly_reach/`、平台适配器与必要资产）；不包含 DRL-only 的研究/写作/证据综合工具。
- **DRL = 平台获取全套 + 研究能力**：原 AWR-only 的23个平台脚本、核心包、启动器、`assets/wmn-data.json` 已纳入 DRL；原先只在 DRL 的25个获取类文件（社交MCP、public metadata/text、visible Tieba/YouTube、YouTube transcript、logged browser、CrawlFeed等）已回填 AWR，并补齐 Ctrip 公共归档数据 `assets/public-archives/ctrip-comments-126481-source.json`；两边共用脚本逐字节一致。
- **查漂移**：明确需要平台获取/回填时先 `python scripts/sync_roots.py --check`（从 DRL 运行）；共享脚本不一致会列出，AWR 多出的脚本也会提示。纯研究脚本（ACH/grounding/ledger/manuscript/证据图谱等）只留 DRL。
- **选择**：`awr.py get/find/--export`/平台适配器负责拿数据；`scripts/drl.py ...`/`detective`/engine负责核验、分析、入账与出稿。两层结果分开记录，不把获取层成功当成研究结论。

#### Agent 最小作战循环（侦探/失传媒体）
1. **定题**：是找名字、找原件、找作者、找某次修改/版本，还是求证“不存在”？写成1–3个可证伪问题。
2. **固定**：`inspect`原件→存hash/元数据；把原页/评论/缩略图/帧图入案；下载只写新目录。不要覆盖原件。
3. **分诊/选路**：忘名→片库/音乐/厂商/特征；真失传→上游载体；都市传说→最早文本+机构/作者；粉丝重建/仿真→先查简介/致谢/素材来源。
4. **查证**：按载体找上游（旧官网/个人站/报纸/图书馆/CD/APK/母带/海外馆藏）与一手持有人（作者/成员/老师/收藏者）；评论/口述只做定位，不直接定案。
5. **产出**：`add` → `report`；写清已确认/高置信/线索/负面/未解/下一步找谁。只有原件或≥2条独立可靠来源才升级。

#### 四条最容易翻车的防呆
- **状态码不是事实**：HTTP200/exit0/`status=ok`只说明调用成功，读字段/正文/总数/缺口再下结论；`10501`、空`videos=[]`、404、WALL_SLIDER各代表不同边界。
- **标题不是证据**：标题写“已找回/原版”先读简介/致谢/评论；“Nintendo World Special Show”这类SM64素材拼接是粉丝重建（`reconstruction/simulation`），不能记`original`。
- **翻译/转写会改主键**：Owain≠Owen；年份、曲名、机构名要保留原拼写并回原片/评论；tiny只做初稿。
- **发布后仍要更新**：评论区/私信/Wiki可能补上视频没解出的答案（Heart-Man后续确认Annie Hickman、初音翻唱评论区称优酷链接恢复）；案卷要写“截至日期”。工具索引见[`scripts/INDEX.md`](scripts/INDEX.md)（2026-12-27 按实际文件重新生成：DRL 347 / AWR 333；完整能力见 `docs/adapter-audit/`）。

### 7. 停手/结案条件

- **可以结案**：找到可复核的原始载体（带哈希/URL/日期）且达到 `confirmed`，或至少两条独立证据达到 `high`；把所有负面、已排除、未解列清并给下一步。
- **应该停手报告边界**：外部条件反复阻挡（验证码/401/付费/账号 key/站点关停/全量数据过大/速率限制），且已记录多种绕过尝试及回执。此时写“未解决 + 阻塞原因 + 已试过什么 + 需要什么（人工滑块/API key/代理/时间窗口）”，不要继续撞墙，也不要把目标标成完成。
- **绝不允许**：编造来源、伪造截图/回执、把未验证写成已验证、删除原件、修改原件、在外部站点做写操作。

### 7.1 锁定方向后的暴力穷举（2026-12-20 实战沉淀）

**原则：先锁定“谁发布/哪个官方账号”，再把该发布者/该 IP 的所有可见分发展开成平台矩阵，穷举列表→缩略图/时长/画面→必要视频；标题搜索只是第一层。不要把搬运者当发布者，也不要把“搜了没有”写成“全网没有”。**

1. **先分清发布链条**：版权/出品方 → 平台官方账号/栏目 → 授权分发 → 搬运者。用账号 ID、页面 meta、栏目名、logo/水印、视频画面交叉确认；搬运者（如 B站 `probable_`）只能算分发副本，不能代表发布者。
2. **建平台矩阵**：同一 IP 在搜狐/好看视频/Baidu CDN/优酷/腾讯/爱奇艺/芒果TV/YouTube/B站/抖音/快手/西瓜/小红书/微博/头条/聚合站的账号、栏目/专辑、总数、可访问路径、已读/总数、边界（404 / 滑块 / 412 / JS 壳）逐格填。先列源，再决定下哪个。
3. **列表穷举**：优先走空间/专辑/栏目 API。B站空间用 `research_bilibili_wbi_core.py` 的 `wbi_mixin_key/wbi_sign` 对 `/x/space/wbi/arc/search` 签名（unsigned 2026-12-20 易 412/-799）；B站搜索用 `research_bilibili_wbi_search.py`；贴吧用 `aiotieba` 适配器。每页保存原始 JSON 到独立目录；核对 `ps×页数+尾页=总数`，不能拿前 100 条当全量。
4. **内容穷举**：标题过滤只是第一层（改名/翻译/无关键词会漏）。对全量候选下载缩略图/封面，按 **时长**（如封面右下 `05:44`→筛 330–360 秒）、画面、OCR、logo/水印、perceptual hash/CLIP/人工看图逐条判定；高嫌疑再下视频抽帧/转写。保存 manifest：平台、bvid/URL、title、length、thumb、命中/排除原因；排除也要一行一据。
5. **去重与覆盖**：搬运者全部可读投稿读完才能“排除该账号”；未读/被删/风控页必须写清（例：250/585，第3/5/7/9–12页 412）。同一视频多平台重复按标题+时长+画面聚类；不得把标题未命中写成全平台不存在。
6. **硬边界入账再停手**：`200` 壳页、滑块、412、verify失败、JS 壳、接口不一致都要记；每轮给总数/已读/剩余/下一步。实战例：`probable_` 曾只读 250/585；WBI 签名空间 API 补读第5/7/9/10/11/3/12页后为 585/585，全量标题扫描只剩两条甜甜圈视频且均非目标——这才叫“排除该账号”。
7. **先穷举再回退**：锁定方向后的暴力穷举比反复换关键词更有效；若官方源确实 404/无快照/滑块/API频控，再报告 blocked，并明确还差哪个平台/哪页/需要什么会话或人工验证；绝不以“没搜到”代替“没有”。

### 8. 七案可迁移招式（背下来，不背具体答案）

| 案 | 可迁移的一招 |
|---|---|
| SCARSONG | 被平台名骗→量化听感排除→素材站 Wayback→8.3 截断名/采样率→DiscMaster 指纹命中光盘 |
| 三男生表情包 | 旧帖回捞→同图 MD5 追图床→拆 8851 张 EIP 0 命中→巴哈姆特母本→物理伪影定年代 |
| 三大禁曲 | 找最早文本→错别字/机翻造歌→全球曲库证空→作者本人辟谣→传播学看营销 |
| 3D鬼打墙 | 官方原包哈希→资产编号/数据表→像素差看占位底图→代码数组解释崩溃→查海外首发评论 |
| 广告小曲 | 排除 AI/编曲 App→识别二手转码→SDK 固定 CDN 找母带→编码器时间窗+乐理→400+ 音源/16 万查询 0 命中后诚实败北 |
| 熊猫头 | 先定“谁最早”的比较维度→VCD/真名时间锚→把上传者与原作者分开→公开勘误换源 |
| 木屋女鬼 | 抢救关停前一日快照→上传时序/文图矛盾→EXIF+建筑/植被/烟囱/影子→本地博客/旧报/官网交叉验证 |

---

## 核心能力矩阵（3.2.0）

1. **四大专精研究模式**（详见 [`references/research-modes-3.0.md`](references/research-modes-3.0.md)，支持组合）：
   - `forensic`（法证事实核查）· `academic-tech`（学术/技术深潜）· `due-diligence`（商业/财务尽调）· `opinion-quant`（全量舆情定量）
2. **广度 × 一手信源深挖**：
   - **全球多语种广度**（`research_global_breadth.py`）：GDELT 100+ 语种新闻时间线、arXiv、PubMed、Hacker News、`zh/en/ja/de` 多语种维基平行词条外链发掘。
   - **高密度一手源与引文网络**（`research_citation_snowball.py` / `research_primary_sources.py`）：OpenAlex 双向引文滚雪球 + Crossref 撤稿/勘误核查、SEC 10-K/10-Q/XBRL 财报序列、WorldBank 宏观指标、GitHub 源码/Issue/Release 考古、政策法条逐条 `text-diff`。
   - **全站发现与长文档深读**（`research_deep_crawl.py` / `research_deep_doc.py`）：`robots.txt → sitemap.xml` 全量扫描、1 跳附件发现、长 HTML/PDF/CSV/JSON 章节索引与全量 `<table>` 无损提取。
3. **定量与可复现计算（告别肉眼挑样本与心算）**：
   - **评论定量管线**（`research_comment_analytics.py`）：基尼系数、爆发时间点（`z >= 2.0`，输出 `timeline.svg`）、中英主题聚类（同时提取最高赞与中位赞原话消除挑樱桃偏差）、异常复读检测与去偏分层抽样（`stratified-sample.jsonl`）。
   - **AST 安全计算与敏感性沙盒**（`research_calc_sandbox.py`）：强制绑定 `source_id` 输入参数，输出 Base / Bear / Bull 三档测算与 `tornado.svg` 龙卷风敏感性图。
4. **对抗验证、防空转与逐句溯源审计**：
   - **ACH 竞争假说矩阵**（`research_ach.py`）：按矛盾分淘汰假说，识别非诊断性证据。
   - **信息增益监控与活研究 Diff**（`research_info_gain.py`）：追踪独立 `origin_family` 增益防止空转。
   - **逐句溯源 + 独立红队盲审**（`research_grounding_audit.py` + [`agents/red-team-auditor.md`](agents/red-team-auditor.md)）：扫描数字/日期/因果/绝对词高风险句与口径七元组冲突，剥离主代理草稿生成盲审包交由红队子代理审查。
5. **30+ 社媒多层级取证 + 本机解锁引擎（UNRESTRICTED 3.1）**：
   - 覆盖 `anonymous → unrestricted → official_api → authorized_session → user_client_bridge → licensed_service` 全栈取证，严禁混记各层覆盖率（详见 [`UNRESTRICTED.md`](UNRESTRICTED.md) 与 [`references/boundary-matrix-2.0.md`](references/boundary-matrix-2.0.md)）。
6. **交互式工作台与证据图谱交付**：
   - 实时研究工作台（`research_workbench.py`）与单文件零依赖证据图谱（`research_evidence_graph.py`）。

---

## 安装指南

### 1. 作为 AI Agent Skill 安装

```bash
# 方式 A：通过 Agent Skills CLI 安装（推荐）
npx skills add hghasegawa718-pixel/deep-research-loop

# 方式 B：克隆到对应宿主的技能目录
# Codex:
git clone https://github.com/hghasegawa718-pixel/deep-research-loop.git ~/.codex/skills/deep-research-loop
# 通用 .agents / Claude Code / 工作区技能:
git clone https://github.com/hghasegawa718-pixel/deep-research-loop.git ~/.agents/skills/deep-research-loop
# Antigravity 全局技能:
git clone https://github.com/hghasegawa718-pixel/deep-research-loop.git ~/.gemini/config/skills/deep-research-loop
```

> **平台获取层已内置**：DRL 已包含 AWR 全套平台获取工具（`awr.py`、`agent_wholly_reach/`、全部平台适配器与 `wmn-data.json`），可直接 `python awr.py get <URL>` 并把导出喂给定量管线。独立仓库 [`agent-wholly-reach`](https://github.com/hghasegawa718-pixel/agent-wholly-reach) 仍可作为轻量获取层单独安装；DRL 是获取+研究超集。

### 2. Python 环境初始化（可选，核心枢纽支持标准库直跑）

核心编排枢纽 `python scripts/drl.py ...` 仅依赖 Python 3.10+ 标准库即可直接运行。如需一键创建包含全部社媒/解析可选包的虚拟环境：

```powershell
# Windows PowerShell
powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1
```

```bash
# Linux / macOS
bash ./bootstrap.sh
```

### 3. 拉取离线二进制运行时包（GitHub Releases，按需）

为规避 GitHub 单文件 100 MB 限制并保持 Git 仓库轻量（~13 MB），大体积预编译运行时资产（CloakBrowser 指纹浏览器、FFmpeg、Node.js、Whisper 离线语音模型、Tesseract OCR、`yt-dlp`、`x-cli`/`fb-cli`/`tt-cli`、离线 wheels、`scrapling-runtime` 与 `kuaishou-amagi-runtime/node_modules`）打包在 **GitHub Releases (`v3.1.0`)** 的 `deep-research-loop-runtime-win-x64-v3.1.0.zip` 中：

```bash
# 检查本地运行时文件就绪状态
python setup_runtime.py --check

# 从 GitHub Releases 自动下载、SHA-256 校验并解压到仓库对应路径
python setup_runtime.py   # 默认直连 hghasegawa718-pixel/deep-research-loop Releases（也可传 --repo 覆盖）

# 或从已下载的本地 zip 离线校验解压
python setup_runtime.py --from-file ./deep-research-loop-runtime-win-x64-v3.1.0.zip
```

---

## 30 秒快速上手（统一枢纽 `scripts/drl.py`）

```bash
# 查看全部核心研究子命令（含 detective）与环境就绪矩阵
python scripts/drl.py list
python scripts/drl.py doctor

# 1. 一键初始化研究任务目录（自动创建 runtime.sqlite、research-state.json、manuscript/ 与工作台）
python scripts/drl.py start --dir ./task-ai-chips --question "评估 2026 数据中心推理芯片竞争格局与总拥有成本"

# 2. 一手信源与引文滚雪球深挖
python scripts/drl.py snowball --id 10.1038/nature14539 --output-dir ./task-ai-chips/citations
python scripts/drl.py sec --ticker NVDA --output-dir ./task-ai-chips/sec
python scripts/drl.py gdelt --query "datacenter inference chip" --output-dir ./task-ai-chips/gdelt

# 3. 评论定量分析与可复现计算沙盒
python scripts/drl.py comments --input comments.jsonl --output-dir ./task-ai-chips/opinion
python scripts/drl.py calc --spec model-spec.json --output-dir ./task-ai-chips/calc

# 4. ACH 竞争假说评估、逐句溯源审计与交互式证据图谱生成
python scripts/drl.py ach evaluate --file ./task-ai-chips/ach.json
python scripts/drl.py audit --manuscript ./task-ai-chips/manuscript/report.md --state ./task-ai-chips/research-state.json --out ./task-ai-chips/audit.json
python scripts/drl.py graph --state ./task-ai-chips/research-state.json --out ./task-ai-chips/evidence-graph.html
```

更多脚本说明请查阅 [`scripts/INDEX.md`](scripts/INDEX.md) 与 [`references/INDEX.md`](references/INDEX.md)。

---

## 仓库目录结构

```text
deep-research-loop/
├── README.md                 # 入口：先看顶部审计导航 + 本目录结构 + 防呆
├── SKILL.md                  # Agent Skill 核心工作流规范（3.2）
├── docs/
│   ├── README.md             # 文档总入口
│   └── adapter-audit/        # 347/347 全量脚本审计（2026-12-27）
│       ├── README.md         # 审计总则、平台组合、判读纪律
│       ├── CAPABILITY_MATRIX.md  # 平台/层能力矩阵（当前实测摘要）
│       ├── ANTI_MISTAKES.md  # 防呆清单（开工前先读）
│       ├── CATALOG.md        # 347 脚本快速索引
│       └── groups/           # 8 组逐脚本报告 + groups.json
├── scripts/                  # drl.py 枢纽 + 347 个自有脚本（见 scripts/INDEX.md；按实际文件生成）
├── agent_wholly_reach/       # AWR 同源 CLI 引擎
├── references/               # 研究模式、状态契约、平台边界与方法论手册
├── assets/                   # 桥接脚本、规则目录与校验清单
├── tests/                    # 离线回归测试
└── plugin.json / MANIFEST.md / setup_runtime.py / bootstrap.*  # 打包与运行时安装
```

> **DRL vs AWR**：DRL 是 347 个自有脚本（平台获取 + 研究/写作/审计引擎）；AWR 是其中 333 个平台获取子集。14 个 DRL-only 脚本是研究/写作/台账工具与 `sync_roots.py`；别在 AWR 找它们。**防呆三问**：①我查了 `docs/adapter-audit/CAPABILITY_MATRIX.md` 对应平台吗？②我用的脚本是 LIVE 可用还是只通过了 CLI_HELP/COMPILE？③我是不是拿 0 评论样本/CLI帮助 当成了业务成功？

---

## 测试

```bash
# 运行离线回归测试套件
python -m pytest -q
```

## License

[MIT License](LICENSE)
