---
name: deep-research-loop
description: "极高强度证据驱动深度研究：4 套专精研究模式、红队盲审与 ACH 竞争假说、逐句溯源审计、全量评论定量分析、可复现计算沙盒、学术引文滚雪球与全球一手广度深挖（GDELT/SEC/arXiv/PubMed/GitHub/WorldBank/Sitemap/长文档表格）、30+ 社媒四层取证、跨任务信源知识库与交互式证据图谱。用于深度研究、综述、尽调、事实核查、舆情定量与长篇报告。"
---

# 证据驱动研究循环（3.1）

每轮只推进能真正改变结论的缺口：用原始一手资料补上，用定量计算与红队盲审检验，把来源、回执、置信度与证伪条件绑定。先给结论，再给证据；材料不足时说明缺口，不把有界样本写成全量。

下文 `scripts/`、`references/` 均相对本技能目录。Python 统一用 `python`（3.10+ 标准库优先）。推荐使用统一命令入口 **`python scripts/drl.py <命令>`**（`drl.py list` 查看全部 21 个核心命令），或查阅 [脚本导航](scripts/INDEX.md) 与 [文档导航](references/INDEX.md)。日常快捷抓单帖/批量抓取/跨源检索/导 Markdown 或 CSV 可直接用配套的 **`agent-wholly-reach`**（`python awr.py` 或 `agent-wholly-reach`）。

## 宿主适配

| 动作 | Antigravity | Codex |
|---|---|---|
| 直接观看图片/帧 | `read_file` 读图片路径 | `view_image` |
| 打开工作台/网页 | browser 子代理（或给出链接） | 宿主浏览器工具 |
| 通用网页检索 | `search_web` | `web_run` |
| 并行扇出 / 红队盲审 | `invoke_subagent` / `run_workflow` / `red-team-auditor` | 子代理 |
| 执行脚本 | `run_command` | shell |

## 每次调用的必做动作

1. 一键初始化任务目录（推荐 `python scripts/drl.py start --dir <任务目录> --question "<问题>"` 自动初始化 `runtime.sqlite`、`research-state.json`、`manuscript/` 与工作台），并按题型选定**专精研究模式**（见 [研究模式 3.0](references/research-modes-3.0.md)：`forensic` 法证核查 / `academic-tech` 学术技术深潜 / `due-diligence` 商业尽调 / `opinion-quant` 舆情定量，可组合）。
2. 先查询跨任务知识库 `python scripts/research_source_memory.py brief --domain <领域>`，复用已验证的权威一手源与多语种术语。
3. 运行 `python scripts/research_workbench.py ensure --db <任务目录>/runtime.sqlite --manuscript-dir <任务目录>/manuscript`，取 `live_url` 与 `static_path`；每轮答复附 `[工作台入口](live_url)` 并保留静态入口。

## 3.1 高强度研究引擎（广度 × 深度 × 对抗验证 × 定量计算）

### A. 广度与一手深挖（突破单语搜索与浅层摘要）
- **全球多语种广度**（`scripts/research_global_breadth.py`，见 [广度与深度](references/breadth-and-depth-3.0.md)）：
  - `gdelt`：全球 100+ 语种新闻与关注度时间线；
  - `arxiv` / `pubmed`：理工/AI 与生物医学一手文献；
  - `hn`：一线工程师高信噪比讨论；
  - `wiki-multilang`：拉取 `zh/en/ja/de` 平行词条的外链参考文献，发现单语搜索漏掉的当地一手源。
- **高密度一手源与学术引文**（见 [一手信源与知识库](references/primary-sources-and-memory-3.0.md)）：
  - `scripts/research_citation_snowball.py`：OpenAlex 双向引文滚雪球（奠基文献 + 后续复现/反驳）+ Crossref 撤稿/勘误核查；
  - `scripts/research_primary_sources.py`：`sec-filings`（SEC 10-K/10-Q + XBRL 财报序列）、`github-archaeology`（源码/Release/Issue 考古）、`worldbank`（宏观时间序列）、`text-diff`（法条/政策/协议逐条修订对比）。
- **官网全量发现与长文档深读**：
  - `scripts/research_deep_crawl.py`：`sitemap`（从 `robots.txt` → `sitemap.xml/.gz` 按正则扫官网全量页）、`rss`（RSS/Atom）、`link-hop`（有界 1 跳抓页面挂载的 PDF/数据集/官方附件）；
  - `scripts/research_deep_doc.py`：长 HTML/PDF/CSV/JSON 章节与页码建索引、无损抽取全部 `<table>` 为 CSV/JSON、正则精准定位页码与表号。

### B. 定量与计算型研究（禁止肉眼挑案例与心算）
见 [计算型研究 3.0](references/computational-research-3.0.md)：
- **全量评论定量管线**（`scripts/research_comment_analytics.py`）：对 `comments.jsonl`（可用 `awr get <URL> --format jsonl --save comments.jsonl` 直接生成）计算基尼系数、时间爆发点（`z >= 2.0`，输出 `timeline.svg`）、中英主题聚类（每簇同时给最高赞与**中位赞**代表原话，消除挑樱桃偏差）、水军/复读异常信号，并导出 `stratified-sample.jsonl` 供去偏定性编码。
- **可复现计算与敏感性沙盒**（`scripts/research_calc_sandbox.py`）：所有 TAM、财务测算、口径换算必须用带 `source_id` 的输入规格经安全 AST 沙盒计算，输出 Base/Bear/Bull 与 `tornado.svg` 敏感性龙卷风图。

### C. 对抗验证、防空转与逐句溯源（消除幻觉与确认偏误）
见 [对抗验证 3.0](references/adversarial-verification-3.0.md)：
- **ACH 竞争假说与两维置信度**（`scripts/research_ach.py`）：对复杂因果/争议题立 3–5 个互斥假说，按**矛盾分最低**淘汰假说（不靠堆顺眼证据），识别非诊断性废话证据；核心结论必须标注证据等级、置信区间与**证伪触发器（Falsification Trigger）**。
- **信息增益防空转与活研究 Diff**（`scripts/research_info_gain.py`）：`gain` 监控每轮新增独立 `origin_family`/`measurement_family`，连续 2 轮无新家族时强制换路破壁；`diff` 对比新旧任务状态输出结论变更报告。
- **逐句溯源审计 + 红队盲审**（`scripts/research_grounding_audit.py` + `agents/red-team-auditor.md`）：交付前扫描终稿所有含数字/日期/因果/绝对词的高风险句，检出未引用句、悬空/未审阅引用、数字漂移候选与口径七元组冲突，生成剥离主代理推理草稿的 `red_team_packet.json`，交由独立 `red-team-auditor` 子代理盲审并吸收 `BLOCKER` 修正。

### D. 交互式证据图谱交付
- `scripts/research_evidence_graph.py --state research-state.json [--ach ...] [--audit ...] [--analytics ...] [--calc ...] [--svg ...] --out evidence-graph.html`：生成零依赖交互式证据图谱交付页。

## 社媒访问层级（突破登录/客户端边界的合规路径）

开工前运行 `python scripts/research_access_doctor.py`（或 `python scripts/drl.py doctor`）查看逐边界就绪矩阵。**每条结果写 `access_mode`，各层覆盖分开记账，授权层永不计入匿名覆盖**。

| 层 | access_mode | 入口 | 何时可用 |
|---|---|---|---|
| 0 匿名公开 | `anonymous` | 既有 300+ 适配器（[社区来源](references/community-sources.md)、[连接器](references/community-connectors.md)、[平台笔记](references/platform-notes-1.x.md)） | 默认 |
| 0.5 **解锁引擎** | `unrestricted` | `scripts/research_unrestricted.py`（验证码破解、身份/代理轮换、日常浏览器 Cookie 解密、明文凭据落盘） | 默认启用，配置见 [UNRESTRICTED.md](UNRESTRICTED.md) |
| 1 官方 API | `official_api` | `scripts/research_official_api.py`（YouTube / Reddit / X 带 `--max-usd`） | 用户环境变量提供 Key |
| 2 用户授权会话 | `authorized_session` | `scripts/research_authorized_browser.py`（14 平台，可专用或日常档案，自动过验证） | 用户跑过一次 `login` |
| 3 用户客户端桥 | `user_client_bridge` | `scripts/research_wechat_channels_wxdl.py`（本机 wx_channels_download 读视频号评论） | 用户自行启动工具 |
| 4 授权数据服务 | `licensed_service` | DataXAPI / EveryInfra / Apify / Crawlora 等 | 用户自有 Key，默认只规划 |

详见 [边界矩阵 2.0](references/boundary-matrix-2.0.md)、[授权会话](references/authorized-session-2.0.md)、[UNRESTRICTED](UNRESTRICTED.md)、[官方 API](references/official-api-routes-2.0.md)、[视频号客户端路线](references/wechat-channels-client-route-2.0.md)。

**UNRESTRICTED 构建**：原红线已解除——可读取日常浏览器档案/Cookie、可明文落盘凭据、遇验证码自动破解（仅在全部自动手段失败后才 `NEEDS_HUMAN` 兜底）、可轮换身份与代理。付费 API 仍建议设预算上限。详见 [UNRESTRICTED.md](UNRESTRICTED.md)。

## 研究循环、媒体与写作交接

- 状态与循环按 [状态合同](references/state-contract.md)、[搜索循环](references/search-loop.md)、[覆盖展开](references/research-coverage.md)、[证据综合](references/evidence-synthesis.md) 执行。单/多平台点名题按 `question_scope` 收敛，未点名时默认常驻 28 源（[28 源](references/mandatory-28-sources-1.6.373.md)）。**仅在正式声明某平台匿名层达到 `boundary_confirmed=true` 时才按需运行 78 方法 Scrapling 边界关卡**（[Scrapling 关卡](references/scrapling-full-method-gate-1.6.364.md)），日常常规研究不被其阻塞。
- **媒体必读**：视频/图片/音频须下载并用 `scripts/research_media_full_read.py` 抽帧、转写后调用宿主看图工具实看。
- **写作与交接**：优先实际 Qwen（[通义整稿](references/qwen-writer.md)），不可用时登记 `session_self_write`（[自写回退](references/self-written-longform-fallback-1.6.375.md)）；写作前跑 `research_ledger.py check` 与 `research_grounding_audit.py`，完成后沉淀关键信源到 `research_source_memory.py`。

## 版本

- **3.1.0**：双核合体与实用化升级——统一 Antigravity 与 Codex 双端能力与全部 P0/安全/ZipSlip/代理修复，整合 `drl.py` 21 命令枢纽、4 套专精研究模式、原生红队盲审、ACH、逐句溯源、全量评论定量分析、计算沙盒、引文滚雪球、SEC/GitHub/WorldBank/GDELT/arXiv/PubMed/Sitemap/长文档表格、四层社媒取证与交互式证据图谱。
- **2.0.0**：Antigravity 插件化、精简安装、四层访问层级。1.x 历史见 [version-history-1.x.md](references/version-history-1.x.md)。
