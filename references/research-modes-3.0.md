# 专精研究模式预设（Research Modes 3.0）

不同题型对“深度”的定义不同。**开工前Agent必须先问用户要选哪种模式（见README“开工闸门”）；选定或换线都由用户确认，不得静默切换。** 不同模式按对应协议配置工具链、证据门槛与停止条件。

## 1. 法证 / 事实核查模式（`forensic`）

适用：热点事件辟谣、争议还原、突发新闻核查、真伪图片/视频鉴定、舆情事件时间线重建。

- **核心动作**：
  1. **首发溯源**：沿传播链追到最早发布节点（区分 `origin_family`），禁止拿二三手自媒体互相佐证。
  2. **逐小时/逐日时间线**：明确区分事件发生时间、首次发布时间、官方回应时间、更正/删帖时间。
  3. **多媒体硬取证**：所有关键截图、照片、视频必须下载原件并用 `research_media_full_read.py` 抽帧、看图、转写音轨；核对画面细节与文字宣称是否一致。
  4. **竞争假说（ACH）**：用 `research_ach.py` 列出“属实 / 夸大 / 断章取义 / 伪造”等假说，专门寻找能一票否决的硬证据。
- **源平台优先**：先查原生语言/平台与原社群（日系查官网/Vector/Niconico/YouTube/2ch/日文博客；英文查YouTube/Reddit/X/官方论坛），中文B站/贴吧只作传播线索；视频须下钻完整简介、评论、字幕口述，不只看标题或自动字幕，关键原话回原帖/原件复核。
- **并发检索与反爬升级**：检索阶段通用网页搜索与各平台专用搜索/适配器（AWR `find/route/get/analyze/search/run`、平台专用 adapter）必须同时并发、互补覆盖，不是串行二选一；遇到反爬/验证码/登录墙/JS壳时，先按当前平台找并尝试该平台专用适配器或原生 API/通道，仍无解才升级 Scrapling、CloakBrowser 等通用反爬/渲染工具，并保存尝试顺序与边界回执。
- **交付硬门槛**：所有高风险句通过 `research_grounding_audit.py`；**先过 SKILL.md「红队闭环闸门」的数据充分性取证门槛，再派 `red-team-auditor`**；红队后必须开启新一轮调查/修订并再开新红队，直到最终 `pass` 且无未解决 BLOCKER/MODERATE/MINOR_EVIDENCE；标注每条核心判断的置信区间与证伪触发器。

## 2. 学术 / 技术深潜模式（`academic-tech`）

适用：论文综述、技术路线对比、开源项目/框架深度评估、前沿算法/科学争议研究。

- **核心动作**：
  1. **引文图谱双向滚雪球**：对 2–5 篇奠基/核心论文运行 `research_citation_snowball.py`，必须同时检查 **Backward（奠基）+ Forward（后续复现、反驳、Meta-analysis）+ Crossref 撤稿/勘误记录**。
  2. **源码与基准考古**：开源技术必须跑 `research_primary_sources.py github-archaeology` 看 Release、Commit 与真实 Issue（而非只看宣传 README）。
  3. **多语种原语境检索**：关键技术名词用英文原词及原产国术语检索，记录进 `research_source_memory.py`。
  4. **终点对齐**：按 `search-loop.md` 将“更强/更快/有效”落到具体评测数据集、指标与硬件条件，禁止跨口径比较。
- **交付硬门槛**：核心论文须核对最新版本与撤稿状态；对比结论须标明样本/基准条件；运行 `research_info_gain.py gain` 确保无原地打转。

## 3. 商业 / 投研尽调模式（`due-diligence`）

适用：公司基本面研究、行业市场规模测算、竞争格局分析、政策/监管影响评估。

- **核心动作**：
  1. **一手官方数据优先**：美股必跑 `research_primary_sources.py sec-filings`（10-K/10-Q + XBRL 原始时间序列）；宏观数据跑 `worldbank`；政策/协议修订必跑 `text-diff` 看逐条增删。
  2. **强制计算沙盒 + 敏感性分析**：所有 TAM、增速、估值、口径换算必须通过 `research_calc_sandbox.py` 从带 `source_id` 的输入计算，输出 Bear/Base/Bull 与 Tornado 敏感性图，禁止心算或直接照抄二手研报数字。
  3. **口径七元组审计**：对相异的市场规模/份额数字，填报 `calibers.json` 跑 `research_grounding_audit.py`，拆分定义与分母差异。
  4. **产业链与真实口碑交叉**：用社媒定量管线补充终端用户真实反馈，对照管理层口径。
- **交付硬门槛**：所有关键财务/规模数字有 `calc-receipt.json` 哈希回执；先满足 SKILL.md「红队闭环闸门」数据充分性门槛，再通过红队盲审（重点查乐观偏差与幸存者偏差）；每轮红队后新调查、再新红队，直到最终 pass 无可挑剔。

## 4. 舆情 / 社媒深度模式（`opinion-quant`）

适用：公众态度分歧分析、产品口碑全貌、品牌危机复盘、跨平台群体观点比较。

- **核心动作**：
  1. **访问层诊断**：先跑 `python awr.py boundaries` 或 `research_access_doctor.py`，明确哪些平台走匿名、哪些走官方 API / 用户授权会话 / 客户端桥，分层记账。
  2. **全量定量管线**：对抓到的 `comments.jsonl` 必跑 `research_comment_analytics.py`，拿到时间爆发曲线（`timeline.svg`）、主题聚类占比、点赞加权 vs 未加权对比、水军/复读异常信号。
  3. **去偏分层抽样精读**：从生成的 `stratified-sample.jsonl`（高赞 + 中位 + 尾部混合）中做定性阅读，严禁只挑 3 条最高赞评论代表全体。
  4. **跨平台偏差显式化**：说明各平台人群画像差异与 `complete=false` 样本边界。
- **交付硬门槛**：报告必须引用 `analytics.json` 的真实分布与代表性原话（含中位样本），不得把词典信号当成绝对民意比例。

## 通用收束流程（3.0 强制）

任何模式在交付前都应执行 **“充分取证 → 写成完整最终长文 → 独立红队审全文证据链 → 新一轮调查并重写长文 → 新独立红队 → … → 无可挑剔 pass”强制闭环**：
1. `python scripts/engine/research_info_gain.py gain --state research-state.json`（确认未陷入低增益死循环）
2. **数据充分性闸门**：核对 SKILL.md「红队闭环闸门」清单（原件/哈希、关键主张逐句可溯、一手源已查、≥3竞争假说与证伪条件、反证/范围受限negative、机械审计回执、packet完整）。未过闸继续调查，**不得靠叫红队来补研究**。
3. **最终交付长文成稿**：按 SKILL.md「最终交付长文闸门」用 `research_manuscript.py --dir manuscript init/commit/assemble/check` 装配可发布 article.md（开篇/结论、范围方法、≥3分析章节、反证/综合/未解/参考文献；默认目标约3000 Han/1200 Latin words，用户合同优先）。是连贯长文而非 packet/日志堆；claim→原件/回执→推理→反证→置信度逐环可追。
4. `python scripts/engine/research_grounding_audit.py audit --manuscript <装配后的article.md> --state research-state.json --red-team-packet red-team-packet-r{N}.json`
5. 派生独立 `red-team-auditor` **从摘要到参考文献审整篇长文**（packet仅索引），输出逐章论证图与 `manuscript_audit`；`pass` 要求长文完整、论证链无 open logical gaps 且 BLOCKER/MODERATE/MINOR_EVIDENCE=0；没有成稿直接 `not_ready_for_redteam`。
6. **每轮红队后开启新一轮调查 r+1**：回原 URL/存档/API/包/计算核验，补原件/改结论/**重写长文并重新assemble**、更新packet；再派新的红队轮次 `red-team-audit-r(N+1).json`。不是改几句文字/追加日志就结案，也不允许只让原红队快速追认。
7. 重复 5–6，直至最终红队对最终长文 `pass` 且无 open 项、无关键未测；没有红队/等待补证时只能标 `red_team_pending`/`blocked`，主代理不能自签通过。
8. 通过后生成证据图谱；**最终交付是一篇完整最终长文 + 必要证据附录/图谱链接**，附长文路径/哈希、红队轮次、最终审计文件与修订号；聊天里的简述不替代成稿。
