# 一手高密度信源引擎与跨任务信源知识库 (deep-research-loop 3.0.0)

本文档说明 `deep-research-loop 3.0.0` 新增的三组免凭证、标准库零依赖的一手信源取证与长期记忆脚本。所有脚本均遵循统一取证协议：**保存原始响应字节 + `raw-manifest.json`（SHA-256 存证）+ 结构化 JSON/Markdown 产物 + stdout 单行 UTF-8 JSON 摘要**，并支持 `--proxy URL`。

---

## 1. 学术引文滚雪球与撤稿/勘误核验 (`research_citation_snowball.py`)

整合 **OpenAlex**（引文图谱与开放获取 PDF）与 **Crossref**（官方 `updated-by` / `update-to` 撤稿、勘误、关注声明核验），避免在深度研究中误引已撤稿或已被证伪的关键论文。

### 核心能力
- **多种子解析**：支持 DOI（`10.1038/nature14539`）、arXiv ID（`arXiv:1706.03762`）、OpenAlex ID（`W2741809807`）或标题检索。
- **撤稿与勘误核验**：自动查询 Crossref 并标记 `is_retracted`、`retraction_notices`、`correction_notices`。
- **双向滚雪球**：
  - **Backward（向后溯源）**：批量拉取种子论文的 `referenced_works`，按 `cited_by_count` 降序提取奠基性文献。
  - **Forward（向前追踪）**：同时拉取最高被引施引文献与最新施引文献，并自动标记标题含 `replication`、`reproduc`、`critique`、`comment on`、`retract`、`erratum`、`meta-analysis`、`survey` 的关键验证/反驳文献。

### 命令示例
```bash
python scripts/engine/research_citation_snowball.py \
  --id "10.1038/nature14539" \
  --output-dir ./evidence/snowball-dl \
  --max-backward 20 \
  --max-forward 25
```
主要产物：`raw/*.json`、`raw-manifest.json`、`citation-graph.json`、`snowball-report.md`。

---

## 2. 结构化一手源连接器 (`research_primary_sources.py`)

提供 4 个子命令，直接对接权威官方 API 或执行条款级文档比对：

### 2.1 SEC EDGAR 财报与 XBRL 时间序列 (`sec-filings`)
自动完成 `Ticker -> CIK10 -> submissions + companyfacts`，提取核心 US-GAAP 指标（营收、净利润、研发费用、营业利润、现金及等价物、总资产）的年度与季度时间序列，并生成直达 SEC 文档链接。
```bash
python scripts/engine/research_primary_sources.py sec-filings \
  --ticker AAPL \
  --forms 10-K,10-Q,8-K \
  --limit 15 \
  --output-dir ./evidence/sec-aapl
```

### 2.2 GitHub 仓库考古 (`github-archaeology`)
拉取仓库元数据、最近 Releases、最近 Commits，并可选按 `--query` 检索相关 Issue/PR；遇到匿名 HTTP 403/429 速率限制时优雅中止且不陷入重试循环。
```bash
python scripts/engine/research_primary_sources.py github-archaeology \
  --repo owner/repo \
  --query "regression" \
  --limit 15 \
  --output-dir ./evidence/gh-repo
```

### 2.3 世界银行宏观指标 (`worldbank`)
调用 World Bank v2 API 拉取多国多年份指标，自动计算同比变化（YoY%）并输出 Markdown 对比表。
```bash
python scripts/engine/research_primary_sources.py worldbank \
  --indicator NY.GDP.MKTP.CD \
  --countries CHN,USA \
  --years 2015:2025 \
  --output-dir ./evidence/wb-gdp
```

### 2.4 条款/段落级文本比对 (`text-diff`)
适用于法规修订、服务条款（ToS）变更、白皮书版本对比。自动剥离 HTML（忽略 `<script>`/`<style>`）、按逻辑段落切分，使用 `difflib.SequenceMatcher` 精确列出新增、删除与修改条款，并对双份原始输入保留 SHA-256。
```bash
python scripts/engine/research_primary_sources.py text-diff \
  --old ./tos_v1.html \
  --new ./tos_v2.html \
  --output-dir ./evidence/tos-diff
```

---

## 3. 跨语种一手源检索与术语映射策略

在跨国政策、行业监管、技术标准或区域市场研究中，仅用中文或英文二手报道极易遗漏原产地一手文件。推荐流程：
1. 新任务启动前，先运行 `research_source_memory.py brief --domain <领域>` 读取历史沉淀的权威数据库、信源分层与多语种术语表。
2. 遇到新的专业术语或监管机构名时，立即用 `add-term` 记录 `term_zh / term_en / term_local / local_lang`，用于原产地语言检索（如日本金融厅/经产省、欧盟 EUR-Lex、德国联邦公报等）。
3. 发现新的官方数据门户或信源失实/撤稿事件后，分别写入 `primary_dbs` 与 `sources_reputation`，使经验跨任务复利积累。

---

## 4. 跨任务信源信誉与术语知识库 (`research_source_memory.py`)

默认存储于 `%USERPROFILE%\.deep-research-loop\source-memory.sqlite`（可通过 `--db` 或环境变量 `DRL_SOURCE_MEMORY_DB` 覆盖）。

信源分级（`tier`）枚举：
`primary_official` | `peer_reviewed` | `independent_investigative` | `mainstream_secondary` | `aggregator_repost` | `low_reliability`

### 常用命令
```bash
# 初始化数据库
python scripts/engine/research_source_memory.py init

# 记录/更新信源信誉
python scripts/engine/research_source_memory.py upsert-source \
  --domain-or-org sec.gov \
  --tier primary_official \
  --category finance \
  --notes "US SEC EDGAR official filings"

# 查询信源信誉
python scripts/engine/research_source_memory.py lookup --query finance

# 记录跨语种术语
python scripts/engine/research_source_memory.py add-term \
  --domain finance \
  --term-zh 研发费用 \
  --term-en ResearchAndDevelopmentExpense \
  --term-local 研究開発費 \
  --local-lang ja

# 检索术语
python scripts/engine/research_source_memory.py search-terms --query 研发

# 注册权威一手数据库
python scripts/engine/research_source_memory.py add-db \
  --domain finance \
  --name "SEC EDGAR CompanyFacts API" \
  --url "https://data.sec.gov/api/xbrl/companyfacts/" \
  --access-mode public_api

# 导出新任务领域简报（Markdown 或 JSON）
python scripts/engine/research_source_memory.py brief \
  --domain finance \
  --format md \
  --output ./evidence/finance-brief.md
```
