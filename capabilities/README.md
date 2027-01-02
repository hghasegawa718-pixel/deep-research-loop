# 脚本合同与分阶段调度

`registry.json` 是此规划器实际使用的逐脚本合同；`SCRIPT_CATALOG.md` 从同一登记生成，是人类可查的完整逐路径索引。先运行 `python -B capabilities/plan.py audit`；audit 失败时不运行候选。规划命令纯离线，不启动脚本、不联网、不改变案件状态，`candidate` 不是执行成功或证据通过。

```console
python -B capabilities/plan.py audit
python -B capabilities/plan.py list
python -B capabilities/plan.py show --path scripts/adapters/bilibili/research_bilibili_comments.py
python -B capabilities/plan.py plan --platform bilibili --object video --need roots danmaku --have url cid
python -B capabilities/plan.py plan --platform youtube --object video --need video --have url local-media
python -B capabilities/plan.py plan --platform generic --need structured --have public-url example
python -B capabilities/plan.py explain --platform generic --need render --have public-url js-required browser-ready time-budget --path scripts/runtime/research_crawl4ai.py
```

## 逐脚本合同字段

每张登记卡有唯一仓内 `path`、规范 SHA-256、`role`、`category`、平台 `scope`、可读职责/`trigger`、`needs`、对象 `target`、一或多种 `input_modes`、`requires`、`outputs`、运行时/本地脚本 `dependencies`、可选 `exclusive_group`、`exclude_facts`、`local_only`、`failure_branches`、`verify`、验证历史和旧审计定位。检查用 `audit`，单卡用 `show --path PATH`。

- `input_modes` 是可替代的满足路径：任一模式满足才可运行；`requires` 是候选最低可行模式的登记摘要。计划输出每个模式尚缺的输入。
- `outputs` 声明可消费的产物类别、schema 和归档定位。它不代表产物已生成。
- `dependencies.local_scripts` 是仓内直接 Python import/call 的登记依赖；`optional` 是额外输入契约。父工作流仍负责生命周期和实际回执。
- `exclusive_group` 表示同一适用条件下同批只选一个实现；不同平台、窗口或独立来源不被该组去重。没有互斥关系时为 `null`。
- 运行时事实：`runtime_facts` 反映本机解析到的工具，不是联网结果。`yt-dlp` 支持本仓经 SHA-256 校验的单文件、兼容虚拟环境、Termux、PATH 或隔离 Python 模块，不能用 `--have yt-dlp` 代替缺失依赖。先执行 `python -B setup_runtime.py --check`，需要版本检查时用 `python -B awr.py doctor`。
- `exclude_facts` 是明确不应运行此卡的已知条件。访问边界事实只阻止联网卡，`local_only=true` 的本地解析、统计、比较或验收可继续处理已保存原件。
- `failure_branches` 必须覆盖 input、boundary、runtime、empty、partial；非业务角色还声明 `not_applicable`。分支定义错误时如何记账，不能把失败当作空结果或成功。

## 角色不是同一种执行方式

| 角色 | 如何安排 | 产物边界 |
|---|---|---|
| `candidate` | 可进 `choices`；输入模式、对象、scope、排除事实及 history 均通过，才进入 `next_steps` | 按 `outputs` 记录原件/派生件；执行须由对应 CLI/控制器另行完成 |
| `manual` | 只在匹配 need 下出现在 `review_only`，供 Agent 读取具体适配器卡；不能作为执行命令 | 审卡说明，不是源证据 |
| `review` | 访问边界、专项路径或适用性记录；直接按路径查 `show`，不进入执行计划 | 约束/检查说明 |
| `diagnostic` | 只在该脚本的 `requires` 指定故障已发生后，由 Agent 按 `show` 查因；不做再次采集 | 故障诊断记录 |
| `support` | 只由父模块加载；不能独立推荐 | 内部库/共享逻辑 |
| `internal` | 只由控制器的相应阶段调用，保持任务状态和信任边界 | 工作流阶段记录 |
| `maintenance` | 仅显式安装、同步或环境维护需求触发 | 环境报告/维护变更 |

## 单轮调度顺序

1. 定义对象、平台、证据 need、已有输入种类、公开/本地来源、时间范围、样本窗口、页数预算和硬 HTTP 请求上限。只把已经观察到的事实放进 `--have`。
2. `plan` 逐 need 匹配 `scope`、`target` 和可替代输入模式。缺输入为 `waiting_input`；无实现为 `manual_gap`；访问边界为 `blocked_by_facts`；只有历史降级项为 `recheck_required`。
3. 先做信息发现，再读回源对象。搜索/站内发现结果只是 URL/ID 候选，不是正文、评论或平台全量。互补来源可并行；对同一对象只有一个 `exclusive_group` 实现入同批。
4. 有向依赖来自 `PARENTS`：roots → replies → merge → sample；danmaku metadata/segments → merge；filing/table → numeric；independent → hypotheses。同一候选若产出多个所需 need，只进一个 `next_steps` 项并合并 needs。父节点未解决，不排子项；无依赖的其他 lane 仍可前进。
5. 收集实际 CLI/受控工作台回执，按 `outputs` 和候选的 `verify` 检查 URL/对象 ID、记录类型、数量、分页终止、时间码、原件 hash、来源、停止原因。规划 `fields_only` 结果或脚本退出 0 不算业务证据。
6. 把全部有效与边界回执送入 `check`。继续 `next_steps`，明确阻断 `blocked_by`。partial 保留实际窗口/页数及停止原因；empty 只能描述已查范围；boundary 终止该对象的网络 lane。执行失败按 failure branch 保留原始错误，不自动换身份、扩域或重试未预算的通道。
7. 依赖下游只消费被复核的 `receipt` 和同一 `object_id`。本地 corpus 分析只结论于该语料；本地评论、字幕、帧、音频物证不会冒充远端正文/平台归属。
8. DRL 研究案卷通过 `coverage → ground → review_request` 时，工作台会独立重开原件并重新算摘要。离线计划不能替代工作台接纳、ground、审稿或交付验收。

## 实例与结果

`plan` 结果的 `order` 是 DAG 批次；`first` 是单 need 的优先候选；`next_steps` 已按脚本和互斥组折叠。每项含 `needs`，表示同一脚本实际接的多个需求。`choices` 展示替代输入模式、缺项、边界、输出和失败分支。

```json
{"schema":1,"skill":"DRL","cards":[{"path":"scripts/adapters/example.py","category":"platform.example.roots","role":"candidate","scope":"example","needs":["roots"],"requires":["url"],"input_modes":[{"name":"url","requires":["url"]}],"target":["post"],"outputs":[{"kind":"comment-rows","schema":"comment-rows.v1","locator":"retained JSONL"}],"dependencies":{"local_scripts":[],"optional":[]},"exclusive_group":null,"exclude_facts":["login-required"],"local_only":false,"failure_branches":{"input":"return waiting_input","boundary":"stop route and preserve gap","runtime":"record exception and version","empty":"record bounded empty window","partial":"record count and stop reason","not_applicable":"not used for candidate"},"purpose":"Example public root comments","trigger":"need roots for an identified post","verify":"check post id, comment ids and paging boundary","priority":1,"history":"not_tested","facets":["roots"],"audit":null,"sha256":"0000000000000000000000000000000000000000000000000000000000000000"}]}
```

## 审计、生成与测试

- `audit` 对脚本主树 `scripts/`、`agent_wholly_reach/`、入口和 `capabilities/` 检查路径集合、重复/新增/删除、SHA、角色合同、input modes、outputs、dependencies、exclusive groups、failure branches、隔离本地依赖及旧 audit 行。`tests/`、`assets/`、`vendor/` 是受测/静态/第三方材料，不是业务脚本执行卡；新增运行代码应进入管理主树并登记。
- 人类索引用 `python -B capabilities/plan.py catalog --out capabilities/SCRIPT_CATALOG.md` 从登记确定性生成。CI/本地通过 `catalog --catalog-check` 核对，防止 markdown 漂移。
- 单仓测试：`python -B -m pytest --disable-plugin-autoload -p no:cacheprovider -q tests/test_capability_plan.py tests/test_crawler_recommendations.py`。
- AWR 测完再跑 `python -B scripts/sync_roots.py --check`；两仓共享 scripts 不得无意分叉。登记在 `registry.json`；改代码后才按 `audit` 算新 SHA，不能用更新指纹遮盖真实功能失败。
