<h1 align="center">🔬 Deep Research Loop (v3.1.0)</h1>

<p align="center">
  <strong>极高强度证据驱动深度研究 Agent Skill：4 大专精模式 · 红队盲审 · ACH 竞争假说 · 逐句溯源 · 全量评论定量 · 计算沙盒 · 全球一手信源与 30+ 社媒取证</strong>
</p>

<p align="center">
  <a href="https://github.com/hghasegawa718-pixel/deep-research-loop/actions/workflows/ci.yml"><img src="https://github.com/hghasegawa718-pixel/deep-research-loop/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/hghasegawa718-pixel/deep-research-loop/releases"><img src="https://img.shields.io/github/v/release/hghasegawa718-pixel/deep-research-loop?style=flat-square" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square" alt="MIT License"></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?style=flat-square" alt="Python 3.10+"></a>
  <a href="SKILL.md"><img src="https://img.shields.io/badge/Agent_Skill-v3.1.0-10B981.svg?style=flat-square" alt="Agent Skill 3.1.0"></a>
</p>

`deep-research-loop` 是面向复杂综述、商业尽调、学术技术深潜、事实核查与舆情定量分析的**证据驱动研究循环技能（Agent Skill）**。每轮研究只推进能真正改变结论的证据缺口：用原始一手资料补齐、用可复现计算沙盒测算、用 ACH 竞争假说与独立红队盲审反证，最终输出绑定回执与证伪触发器的深度报告及零依赖交互式证据图谱 HTML。

---

## 核心能力矩阵（3.1.0）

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

> **配套快捷取证 CLI（推荐同时安装）**：[`agent-wholly-reach`](https://github.com/hghasegawa718-pixel/agent-wholly-reach)（3.1.0+）提供统一单命令抓取与导出接口，可直接生成喂给本技能定量管线的 `comments.jsonl`。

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
# 查看全部 21 个核心研究子命令与环境就绪矩阵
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
├── SKILL.md                  # Agent Skill 核心工作流规范（3.1）
├── plugin.json               # 插件与版本元数据清单（3.1.0）
├── UNRESTRICTED.md           # 3.1 本机解锁引擎配置与说明
├── MANIFEST.md               # Git 轻量仓库与 GitHub Releases 运行时分包清单
├── setup_runtime.py          # GitHub Releases 离线运行时包自动下载/校验/解压工具
├── bootstrap.ps1 / .sh       # Windows / Linux / macOS 虚拟环境构建脚本
├── agents/                   # 子代理与宿主接口配置（red-team-auditor.md、openai.yaml）
├── scripts/                  # drl.py 统一枢纽及全部研究、取证、定量、审计脚本（见 scripts/INDEX.md）
├── references/               # 研究模式、状态契约、平台边界与方法论手册（见 references/INDEX.md）
├── assets/                   # 轻量桥接脚本（pw.mjs、run.mjs 等）、规则目录与校验清单
└── tests/                    # 离线回归测试套件（自动跳过未安装的回执与可选二进制）
```

---

## 测试

```bash
# 运行离线回归测试套件
python -m pytest -q
```

## License

[MIT License](LICENSE)
