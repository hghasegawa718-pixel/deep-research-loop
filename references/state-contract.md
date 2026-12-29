# 可续接研究状态

仅在任务规模需要或使用机械检查时采用此结构；小任务可用等价笔记。记录实际证据和简要依据，禁止填入模拟调用或未读材料。日期未知用 null，不编造精确时刻。

```json
{
  "version": 1,
  "task": {"question": "原始问题", "as_of": null, "phase": "researching"},
  "questions": [],
  "sources": [],
  "claims": [],
  "actions": [],
  "delivery": {"status": "draft"}
}
```

用 `python scripts/tools/research_ledger.py init --question "问题" --out research-state.json` 建空状态；已有文件不会覆盖。

保存时机：开始调查时建最小状态；核心证据、结论或路线改变后及时更新，再执行下一批动作。细节可以渐进补齐；长任务不能直到成稿才一次性重建轨迹。事后整理的日志应明确标为任务侧复盘，不冒充实时原始调用记录。

## 更新已有状态

长任务续接或使用内存缓存时，先重读磁盘当前状态再合并，不能用旧缓存整文件回写覆盖新批次。修订既有主张时保留可追溯的动作记录；来源或主张不再采纳可改状态，不静默删除历史ID。

有Python和文件工具时，可把合并后的提议稿另存，用以下工具提交已有状态：

```text
python scripts/tools/research_state.py research-state.json proposed-state.json --expected-sha256 <本次读取原文件的SHA256>
```

它校验当前字节哈希和已有记录ID、保存旧字节快照，再替换并核对写后字节。拒绝时重读并协调，不直接绕开覆盖或自动删锁。它只保护采用该工具的协作写入，不验证证据语义或所有并发/崩溃情形。没有该能力时，采用当前文档可用的版本记录和小范围追加，并明确续接边界。

## 记录

来源和主张沿用 `S001`、`C001` 至少三位数字格式。问题和动作接受 `Q1`、`A01`、`Q001`、`A001` 等前缀加数字的原编号；已有运行时编号直接保留，引用按完整字符串匹配。`A1` 与 `A001` 是两个不同ID，检查器不补零、不合并、不重写历史。若运行时使用其他命名格式，显式登记台账ID与 `runtime_action` 映射；映射及格式通过仍需核对实际回执和来源。

问题：`id: Q001`、`text`、`critical: true/false`、`status: open/answered/limited`、`claim_ids: []`。核心问题影响结论或用户验收；一般问题可适时收缩。

来源：`id: S001`、`title`、`url`（或真实文件路径）、`access: opened/snippet_only/inaccessible`、`content: valid/error_page/login/empty/irrelevant/not_checked`、`locator`、`origin_family`、`measurement_family`，可另存语言、机构、公布/事件/检索日期、版本、单位和分母。未知家族设 null，不能凭空编归属。origin_family 为传播链，measurement_family 为底层测量/记录。

主张：`id: C001`、`text`、`kind: fact/inference/forecast`、`decision: supported/disputed/insufficient`、`evidence: []`、`depends_on: []`、`alternatives: []`、`resolution`（可空）。附适用范围，必要时拆分定义或时点不同的主张。

证据边：`source_id`、`relation: supports/contradicts/context`、`locator`、`reviewed: true/false`、`note`。reviewed=true 表示实际比对原文与该命题的关系，不只是读过网页。note 保存简短可审阅依据或忠实概述，遵守引文长度限制。工具摘要没有对应原文时不能升级为已审阅原文证据。

动作：`id: A001`、`kind: search/read/extract/verify/compute/delegate/write/revise/count`、`status: proposed/executing/completed/failed`、`gap`、`question_ids`、`result_source_ids`、`new_claim_ids`、`summary`。时间和真实工具名可另附。未执行候选不得有已完成结果；失败可以保存有效的部分结果并说明范围。历史重放不记为新执行。

关键证据批次可用一条动作记录关联多个调用，不要求逐调用填满字段。已有主张的变化用 `changed_claim_ids`；`summary` 简述原判断/缺口、实际观察与定位、修订或保留、下一动作。可另存 `request_ref`、`raw_file` 以回连实际材料。原始返回未保存则如实标明；事后复盘不能填成当时已写下的决策。

task.phase 使用 researching/drafting/review/completed/partial/blocked；delivery.status 使用 draft/partial/validated。完成运行不自动改变交付验收状态。

## 检查

`check` 检查 ID 唯一性与引用闭合、来源状态、证据边与判断的最低一致性、依赖循环、缺失裁决及文稿引用。对有已审阅反证的 supported 主张要求明确 resolution；不能靠填一个字符串证明反证已经解决。

`--delivery` 要求真实文稿及非 draft 交付；validated 时核心问题须回答，用户设定篇幅须通过。文稿引用须有已审阅且有效的证据关系，可用于支持、反证或背景，语义须忠实；supported 的事实主张仍必须有支持边，不能用反证或背景替代。partial 时保留未完成项，不伪装为 validated。

脚本不理解所有自然语言，不会判定网页真实性、摘录是否忠实、时点是否完全适配或因果解释是否充分。机械通过后仍必须按 evidence-synthesis.md 做语义核验。

`--process` 对多轮记录中缺失的缺口说明、主张关联给出提示，并输出可追溯记录数量。它不要求每次调用产生新主张，不把字段齐全、反证数量或调用次数当作研究质量评分。
