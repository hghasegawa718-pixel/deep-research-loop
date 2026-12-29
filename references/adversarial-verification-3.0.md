# 对抗式验证、ACH、句级 Grounding 与信息增益规范（v3.0）

本文档定义 `deep-research-loop 3.0.0` 的对抗式验证闭环，包含 5 项核心机制与 3 个零外部依赖（Python 3.10+ stdlib-only）CLI 工具。

---

## 1. 竞争假设分析（ACH）与反证优先排序

遵循 Richards Heuer 的 ACH（Analysis of Competing Hypotheses）方法论：
- **反证淘汰，而非佐证堆砌**：排序严格按不一致扣分（`strongly_inconsistent = -2`，`inconsistent = -1`）从低到高排序；`consistent` 不抵消不一致。一个拥有 10 条一致证据但被 2 条强反证推翻的假设，必须排在 2 条一致且 0 反证的假设之后。
- **证据诊断力（Diagnosticity）**：对所有假设给出相同评级的证据诊断力为 `0`（自动标记为 `non_diagnostic_evidence`），不应用于区分结论；能区分头部假设的证据具有最高诊断力。
- **二维置信度标定与证伪触发器**：头部假设必须同时标定：
  1. 证据层级（`T1_primary_measurement` | `T2_primary_record` | `T3_multi_independent` | `T4_single_secondary`）；
  2. 置信区间（`high_80_95` | `medium_55_75` | `low_disputed_lt50`）；
  3. 明确的**证伪触发器（Falsification Trigger）**——写明出现何种可观测证据时会推翻当前结论。

### CLI 示例：`scripts/engine/research_ach.py`

```bash
python scripts/engine/research_ach.py init --question "某技术路线2025年市占率下滑的主因？" --out ach.json
python scripts/engine/research_ach.py add-hypothesis --file ach.json --id H1 --text "成本过高导致流失" --prior 0.5
python scripts/engine/research_ach.py add-hypothesis --file ach.json --id H2 --text "供应链产能受限" --prior 0.5
python scripts/engine/research_ach.py add-evidence --file ach.json --id E1 --source-id S001 --text "2025年报产能利用率98%" --tier T1_primary_measurement --origin-family company_filing --measurement-family financial_audit
python scripts/engine/research_ach.py score --file ach.json --evidence E1 --hypothesis H1 --rating strongly_inconsistent --note "产能满载不支持需求不足"
python scripts/engine/research_ach.py score --file ach.json --evidence E1 --hypothesis H2 --rating consistent
python scripts/engine/research_ach.py calibrate --file ach.json --hypothesis H2 --tier T1_primary_measurement --confidence-band high_80_95 --falsification "若2026Q1产能利用率低于70%且库存上升，则推翻H2"
python scripts/engine/research_ach.py evaluate --file ach.json --out-md ach-matrix.md
```

---

## 1.6 最终长文证据链与红队主审

DRL 的最终交付是 `research_manuscript.py` 装配的完整长文，不是 packet、审计JSON、回执清单或聊天摘要。长文至少含开篇/结论、范围与方法、背景、≥3分析章节、竞争假说/反证、综合结论/置信度/证伪触发器、未解与参考文献；默认规划目标约3000 Han或1200 Latin words（用户长度优先，短任务标partial/边界）。每个核心论断须能沿 `claim → 原件/回执/URL+locator → 证据等级 → 推理规则 → 反证/替代解释 → 置信度` 回到源头，章节论点支撑总论点；不能只有材料堆砌。红队先通读整篇长文并独立重建论证图，找逻辑断链、隐含前提、主体/口径漂移、摘要越界、反证遗漏与结构问题；packet仅是索引，不能限定审查范围。没有成稿可判 `not_ready_for_redteam`；pass必须绑定整篇长文路径/修订/SHA-256并确认 `open_logical_gaps=[]`。只查数字/回执而漏论证链，是红队失职。

## 1.5 实体解析与别名桥反证（撞名为默认假说）

先区分作品/社团/署名/平台账号/现实主体节点，再给每条身份边写直接证据；同昵称、同神名、同题材、同年代、账号A↔B互链都不能跨到另一个项目的主体。传递链缺一跳时，并列 `same-person` 与 `collision` 假说；不得用未证明同一性的账号活动证明另一节点人物“后来健在/未自杀”。红队必须主动攻击身份前提（不仅是 packet 列出的高风险句），见 README「实体解析/别名桥闸门」及 `agents/red-team-auditor.md` §0；未决身份桥是 BLOCKER。红队 pass 仅绑定已写明的实体映射/修订，新证据挑战未审桥须重开调查轮。

## 2. 交付前句级 Grounding、引用漂移与 7 元组口径审计

`scripts/engine/research_grounding_audit.py` 在正式交付前对文稿正文（自动剥离代码块与参考文献节）执行逐句扫描（保留 `3.14` 等小数与 `e.g.`/`Dr.` 等缩写，不误切句）：

1. **`uncited_high_risk`**：包含数字/百分比/年份/因果或绝对措辞（如“导致/证明/首次/唯一/显著/causes/proves/only”）却没有任何 `[Sxxx]` 引用的高风险句子。
2. **`dangling_citations`**：引用了 `research-state.json` 中不存在的 `[Sxxx]`。
3. **`unreviewed_citations`**：引用的 `[Sxxx]` 在 `claims` 中无 `reviewed=true` 证据边，或来源 `access` 仅为 `snippet_only` / `inaccessible`。
4. **`numeric_drift_candidates`**：含数字且有引用的句子中，若某数字未出现在任何被引用来源的 `note` / `title` / `locator` 或本地原文文件中，则标记为 `needs_blind_check`（不自动判死刑，交由 Red-Team 盲审核验）。
5. **`caliber_mismatches`**：当传入 `--calibers calibers.json`（7 元组数组：`claim_id, metric, value, unit, denominator, population, window, definition, source_id`）时，自动检测同一 `metric` 下 `unit`、`denominator`、`population` 或 `window` 不一致的跨口径对比。

### Red-Team 盲审包（Blind Verification Packet）

传入 `--red-team-packet red-team-packet-r{N}.json` 时，仅导出 `task.question`、`claims(id, text, decision, kind)`、`high_risk_sentences`、`flagged_drift_candidates` 和 `sources(id, title, url, locator, access)`——**刻意剥离主 Agent 的 `actions` 轨迹、中间推理链与 `resolution` 叙述**，确保 Red-Team 子 Agent 在无锚定偏误的条件下独立核验数字漂移与强结论。

### 强制红队闭环（2026-12-21）

`red-team-packet-r{N}.json` 只是入口，不是结案。**数据不够不派红队；派出后必须迭代到无可挑剔：**

1. **准入（Ready-for-redteam）**：原件/哈希/URL/日期、关键主张逐句可溯、该拿的一手源、≥3竞争假说与证伪条件、反证与范围受限negative、机械审计回执、packet均齐备。只拿到二手摘要/刚开题不得开红队；红队可判 `not_ready_for_redteam`。
2. **首轮审计**：`red-team-auditor` 独立找反例、引用漂移与合成越界；所有未解决 BLOCKER/MODERATE/MINOR_EVIDENCE 都必须修，`pass` 只在剩余 open 硬/软问题为0且无关键未测项时成立。
3. **新一轮调查（强制）**：每轮审计后回原URL/包/API/存档/计算补证或撤回错误，更新报告 `rN→rN+1`、packet、原件/哈希；只改措辞/只让原审查员快速追认不算。
4. **新一轮红队（新文件/新回执）**：`red-team-audit-r{N+1}.json` 不覆盖旧审计，优先新红队实例；继续循环直到最终 pass 无可挑剔。未过闸只能标 `red_team_pending`/`blocked`，主代理不能自签通过。

### CLI 示例：`scripts/engine/research_grounding_audit.py`

```bash
python scripts/engine/research_grounding_audit.py audit \
  --manuscript report.md \
  --state research-state.json \
  --calibers calibers.json \
  --out-json grounding-audit.json \
  --red-team-packet red-team-packet-r{N}.json
```

---

## 3. 信息增益防空转（Anti-Spin）与 Living Research Diff

### 信息增益监控（`gain`）
沿 `actions` 顺序计算每一步对独立 `origin_family`、独立 `measurement_family`、新打开全文来源（`opened`/`fulltext_via_search`）以及 `contradicts` 反证边的边际贡献。
- **防空转规则**：当最近 `--window` 轮（默认 2 轮）已完成的 `search`/`read` 动作新增独立来源族为 0 且新增反证为 0 时，触发 `stagnant=true`，并给出具体转向建议（`pivot_recommendations`）：跨语言一手词重搜、引文滚雪球、结构化一手库、Red-Team 反假设检索、访问梯队升级。

### Living Research Diff（`diff`）
对比两个不同时点的 `research-state.json` 快照，输出：
- `as_of` 时间跨度；
- 新增/移除/访问状态变化的来源；
- 结论状态翻转（如 `supported -> disputed`）；
- 新增与已消解的反证；
- 关键问题（`critical=true`）的未闭环与已回答进展，并支持 `--out-md` 输出中文演进对比报告。

### CLI 示例：`scripts/engine/research_info_gain.py`

```bash
# 检查边际信息增益与是否空转
python scripts/engine/research_info_gain.py gain --state research-state.json --window 2

# 跨时间快照对比并生成中文 Diff 报告
python scripts/engine/research_info_gain.py diff --old state-v1.json --new state-v2.json --out-md living-diff.md
```
