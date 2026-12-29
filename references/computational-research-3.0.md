# 计算研究与全量评论定量分析层（deep-research-loop 3.0.0）

本参考文档说明如何在深度研究中使用 3.0.0 新增的两个零依赖计算研究脚本：

1. `scripts/engine/research_comment_analytics.py`：全量评论定量分析与无偏分层抽样流水线。
2. `scripts/engine/research_calc_sandbox.py`：可复现公式测算与单变量龙卷风（Tornado）敏感性沙盒。

两者均为 Python 3.10+ 标准库实现（零第三方依赖、纯 Python 生成 SVG 图表、Windows UTF-8 安全），可直接对接 `research_authorized_browser.py` 与 `research_official_api.py` 的输出。

---

## 一、为什么必须“全量定量统计 + 无偏分层抽样”

传统舆情/评论分析只读页面前 20 条“热评”或随机扫读几条样本，容易产生三类结构性偏差：

- **头部点赞垄断偏差**：社媒点赞分布通常呈强幂律（点赞 Gini 系数常超过 `0.85`），仅看热评会把极少数高赞观点误判为“多数意见”。
- **樱桃采摘（Cherry-picking）偏差**：研究者容易无意识挑选最极端、最具戏剧性的原话作为论据。
- **水军/刷屏污染偏差**：未经去重与近似文案聚类的评论池，可能被短时间集中重复文案扭曲词频与立场占比。

`research_comment_analytics.py` 通过三层机制消除上述偏差：

1. **全量定量基线**（`analytics.json` / `analytics-report.md`）：先计算唯一评论数、主评/回复比、作者唯一度、点赞与发帖 Gini 系数、Top-10 作者占比、时间分桶与突发检测（`z_score >= 2.0` 且 `count >= 5`），以及近似重复/高频刷屏异常信号。
2. **双代表引文聚类**：每个主题聚类同时输出 **最高赞代表引文** 与 **中位数赞代表引文**，防止只引用极端热评。
3. **确定性分层抽样**（`stratified-sample.jsonl`）：按固定 `--seed` 从高赞层（`top_liked`）、中位数层（`median_liked`）和近期/尾部层（`recent_or_tail`）均衡抽样，供 LLM 或人工进行质性编码。

> **立场信号方法论约束**：`stance_signals` 显式标记为 `lexicon_heuristic_not_ground_truth`，仅用于快速结构扫描，不能替代基于 `stratified-sample.jsonl` 的语境化质性编码。

### 用法示例

```bash
python scripts/engine/research_comment_analytics.py \
  --input evidence/youtube/comments.jsonl \
  --output-dir analysis/youtube_quant \
  --sample-size 30 \
  --seed 42 \
  --bucket auto
```

支持重复传入多个 `--input`（同时兼容 `.jsonl` 与含 `comments`/`items`/`nodes` 数组的 `.json` 回执），按 `(platform, id)` 自动去重并记录输入文件 SHA-256。

产出文件：
- `analytics.json`：完整结构化指标与输入哈希；
- `analytics-report.md`：中文定量报告（内嵌 `timeline.svg`）；
- `stratified-sample.jsonl`：带 `_sample_stratum` 与 `_sample_seed` 标注的无偏质性编码样本；
- `timeline.svg`：纯 Python 生成的时间演化与突发高亮柱状图。

---

## 二、可复现计算与龙卷风敏感性沙盒

在市场规模测算、单位经济模型（UE）、政策影响估算等定量论证中，严禁在正文中“心算”或写出无法追溯来源的数字。使用 `research_calc_sandbox.py` 将所有输入参数、上下界、来源编号与公式固化为 `calc-spec.json`。

### 安全与溯源机制

- **严格 AST 白名单求值**：仅允许算术运算（`+ - * / // % **`）、一元正负号与安全数学函数（`min, max, abs, round, log, log10, exp, sqrt, pow`），拒绝任何属性访问、导入或任意代码执行。
- **输入溯源强制检查**：若任意输入缺少 `source_id`，将在 `calc-receipt.json` 的 `ungrounded_inputs` 中标红告警。
- **三情景 + OAT 龙卷风敏感性**：自动计算 `bear`（全低值）、`base`（基准）、`bull`（全高值）及单变量扰动幅度（按 `swing = |high_out - low_out|` 降序排列）。

### 用法示例

```bash
python scripts/engine/research_calc_sandbox.py \
  --spec analysis/market_sizing/calc-spec.json \
  --output-dir analysis/market_sizing/out
```

产出文件：
- `calc-receipt.json`：含 `spec_sha256`、三情景结果、Tornado 排序与溯源校验结果；
- `sensitivity-table.md`：可直接嵌入报告的假设表、情景表与敏感性表；
- `tornado.svg`：纯 Python 生成的基准居中龙卷风图。

---

## 三、在最终研究报告中如何引用回执与 SVG 图表

1. **引用定量指标**：在正文给出核心数字时，附注回执路径与 SHA-256 前 8 位，例如：
   - “基准 TAM 测算为 `120.00M USD/year`（Bear `72.00M` / Bull `208.00M`，首要敏感驱动因素为 `arpu`，详见 `calc-receipt.json`, `spec_sha256: a1b2c3d4`）。”
2. **嵌入 SVG 图表**：直接在 Markdown 报告中以相对路径引用生成的自包含 SVG：
   - `![评论时间演化与突发检测](analysis/youtube_quant/timeline.svg)`
   - `![单变量龙卷风敏感性图](analysis/market_sizing/out/tornado.svg)`
3. **声明抽样与方法边界**：引用评论结论时，同时披露全量去重样本数、`gini_likes`、异常等级 `anomaly_level`，并明确区分“全量词典启发式统计”与“分层抽样质性编码结论”。
