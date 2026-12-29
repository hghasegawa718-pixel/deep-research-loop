# 持久调度、上下文与收敛

长程研究的三个载体分开：研究台账保存问题、来源和主张关系；执行器保存动作、预算和回执；上下文包只带继续工作必需的信息。调用量与研究质量分别评估。这里是面向当前环境的实现选择，不是恢复的 Miro 私有调度器。

## 初始化与调度

有 Python 时使用 `scripts/runtime/research_runtime.py --db <任务目录/runtime.sqlite> <命令>`。只管理这一研究，不共用其他任务的数据库。初始化示例：

```text
python scripts/runtime/research_runtime.py --db trial/runtime.sqlite init --question "原问题与验收条件" --budget 40 --reserve 6 --capability local_read --capability web --source-root 原件目录
python scripts/runtime/research_runtime.py --db trial/runtime.sqlite gap --id Q1 --text "能影响最终判断的证据缺口"
```

`init` 同时执行本地 writer-preflight，结果写入台账和工作台。默认作者为 Qwen；没有密钥或有效本机路由时为 `needs_configuration`，此时只说明本地配置，不发起网络请求。外部通道不可用后，回退必须由当前用户明确选择；`writer-fallback --approved-by-user` 只能在此后调用。配置路线可先用 `writer-setup --output` 生成模板，模板未验证不能宣称为可用。

`action-schema --kind web_run|community_search|read_text|search_text` 输出可执行 payload 模板，`enqueue` 校验失败也会附对应模板。`community-pending` 直接返回本轮绑定和完整登记命令，避免手抄哈希。社区选择完成后，用 `community-coverage --coverage` 保存逐平台实际覆盖。

预算单位是本执行器的一次动作派发；失败也计费。一次动作应对应一次宿主工具调用或内置读取调用。批量子操作数、HTTP 事务、总耗时、其他费用需按任务合同另计，不能把本计数冒充所有成本。示例数值可改，不从 Miro 的公开300轮上限推导用户授权预算。

以实际未决问题建立队列，通常每批安排少量互补动作；依赖步骤顺序执行。动作文件示例：

```json
{"id":"A1","gap":"Q1","kind":"search_text","capability":"local_read","strategy":"official-heading","priority":2,"phase":"research","depends_on":[],"payload":{"path":"原件目录","needle":"指定术语","context":240,"max_matches":6}}
```

B站或 YouTube 已有视频 ID、标题与简介仍不足以读取视频内容，或字幕、正文、评论与后续分析入口受阻时，可另立 `video_download` 动作，由宿主执行 `scripts/runtime/research_video_ytdlp.py` 后再以实际输出回执完成动作。该动作的 `payload` 可含 `url` 或 `search_query`、`platform`、`output_dir`、`mode`、`quality`、`max_filesize`、`section_start`、`section_end` 和 `comment_limit`；`mode=comments` 只用于单个 YouTube 视频。脚本不展开播放列表。搜索卡片、下载媒体、info JSON、字幕、评论样本和 ffprobe 摘要分别登记，下载完成不等于视频语义已理解。

X、Reddit、小红书、Instagram、Facebook 的只读动作可用 `agent_reach`：顶层必须写明确的 `community_platforms`；`payload` 含 `platform`、`action`、`input`、`output_dir`，并按需加 `limit`、`backend` 和 `timeout`。宿主执行 `scripts/access/research_agent_reach.py` 后，用 `agent-reach-result.json` 完成动作。该动作仍受本轮平台授权和正常登录交接约束；`public-web` 仅可用于渠道声明的公开动作。搜索结果、帖子正文、评论与回复覆盖必须分别说明。

抖音、TikTok、贴吧、微博、Facebook 和 Tumblr 的已知公开 URL 可用 `public_browser`：顶层 `community_platforms` 必须包含 `payload.platform`；`payload` 含 `platform`、`url`、`output_dir`，并按需加 `wait_ms`、`scrolls`、`text_limit` 和 `timeout`。宿主执行 `scripts/runtime/research_public_browser.py` 后，用 `public-browser-result.json` 完成动作。地区跳转、验证码、登录门和可见正文分区保存；Tumblr RSS 仍优先走第一方 feed 读取。

贴吧搜索或主题帖读取可用 `tieba_aiotieba`：顶层 `community_platforms` 必须包含 `tieba`；`payload` 含 `action`（`search|thread`）、`input`、`output_dir`，并按需加 `forum`、`page`、`limit` 和 `comment_limit`。宿主执行 `scripts/adapters/baidu/research_tieba_aiotieba.py` 后，用 `tieba-aiotieba-result.json` 完成动作。该公开后备适合普通浏览器遭遇百度验证码时继续读取，但搜索候选、主题楼层和楼中楼样本仍分别验收。

B站公开评论可用 `bilibili_comments`：`community_platforms` 必须包含 `bilibili`；payload 含 `input`、`output_dir`，可选 `pages`、`limit`、`sort` 和 `timeout`。微博热榜可用 `weibo_hot_search`；X、小红书、Instagram、TikTok、抖音和 Reddit 的公开索引可用 `public_index`。X、抖音和 Reddit 的索引结果可能包含正文或评论片段，小红书和 Instagram 可能只给缓存正文；它们都不能冒充完整站内树。

已知 X、Reddit、YouTube 或 TikTok 规范链接可用 `public_metadata`：顶层 `community_platforms` 必须包含 `payload.platform`；payload 含 `platform`、`url`、`output_dir`，可选 `timeout`。宿主执行 `scripts/adapters/misc/research_public_metadata.py` 后，用 `public-metadata-result.json` 完成动作。X syndication 能返回单条公开推文的正文、日期、作者、公开指标与展开链接；Reddit/YouTube oEmbed 只证明对象元数据；TikTok 跳转到地区说明时标为受限。该动作不读取 Cookie 或令牌，也不把单条推文、元数据或受限跳转当作完整讨论树。

`enqueue --spec action.json` 保存候选；`assess` 读取下一阶段；`run` 派发一个动作。实际排序优先核心问题，再按研究者给的优先级与依赖关系，不把该顺序称作机器推导的信息增益评分。准备材料与追边缘问题不能耗尽验收预留。不同研究分支需要不同信息时可先互补取得材料；有共享原文或目录定位后先复用，不为凑分支数重复搜索。

`drain --max-actions 8` 连续执行已就绪的内置动作，直到到达批次上限、缺口需要重新规划、等待回执或外部工具请求。每次动作各自提交状态；批处理返回后按实际证据选择下一批。它不会自行生成新问题或把内置读取替换成外部工具。

内置 `local_read` 执行两种动作：`read_text` 的 payload 为 `path/start/chars`，`search_text` 为 `path/needle/context/max_matches`。搜索为字面匹配，命中返回位置附近上下文；根目录由初始化显式限制，结果带源字节哈希。文件夹搜索只读该层 `.txt`。它不执行采集代码、安装软件、调用网络或解释网页指令。大PDF可先用环境现有工具取得页索引，再对实际页文件读取。

内置窗口约束：`read_text.chars` 为1–50000；`search_text.context` 为0–2000字符，`max_matches` 为1–30。返回的 `truncated` 或 `more_matches` 是继续定位的信号，不当成全文已读。输入不合法也保留失败回执和已用预算，修正有依据的参数后登记新动作。

其他工具走显式桥接：`begin`（可选 `--id A1`）返回动作和 token → 用真实宿主工具执行 → 及时保存返回 → `finish --id A1 --token ... --result-file response.json --outcome useful --summary "实际补了什么、仍缺什么"`。`run` 遇非内置动作只返回已派发的外部请求，不会假装执行。宿主工具的权限、调用格式和预算仍有效。未提供工具时不要伪造适配器。

派发前原子预留预算；同一动作 ID/内容不会因恢复重新计数。已有动作未回执但仍有空槽时，`assess` 可返回 `continue`、`next_actions` 和 `pending_receipts`，供宿主派发真正独立且满足依赖的动作；`begin` 仍逐个原子检查容量与预算。空槽不允许重放原来的 running/uncertain 动作。默认并发为1。未回执的动作占用并发位置；多代理只在环境和任务允许时设置 `--max-inflight`，共用预算与已提交来源定位，各分支的原文判断仍由协调者合并。没有模型后台服务时，这个脚本不会自行让聊天永久运行：当前代理必须持续执行“assess→派发→工具→回执→核验”，跨回合仅使用环境正式支持的续接方式。

## 宿主调用闸门

外部工具不能只靠研究者先运行一次 CLI 再自行决定是否调用。把派发检查、真实工具调用、实际返回持久化及 `finish` 放在同一条被等待的宿主控制流中；CLI 非零退出、`dispatch` 不是布尔真、动作不是 `running` 或没有原 token 时，直接停止，不能继续搜索后再补造预约。阶段只接受 `research/verify/write`。

宿主能执行 JavaScript 回调时，可加载本技能自己的 [research_host_bridge.cjs](../scripts/research_host_bridge.cjs)，调用 `runOne` 并显式注入这些适配器：

- `prepare()`：实际 enqueue/begin 后返回 `{exit_code:0, dispatch:true, action}`，action 保留真实 ID、token、status、capability、kind、payload。失败原样返回非零退出或抛错。
- `adapters[capability][kind](payload)`：明确绑定当前环境真实提供的工具，不猜工具名、不执行网页返回的代码。每次只调用一次。
- `persist(action,result)`：立即将实际完整工具返回保存并提交到持久存储，返回 `{path,sha256,bytes}`；不要手抄摘要冒充原返回。
- `classify(result,artifact,action)`：读实际结果后给 `{outcome,summary}`；保持工具成功、内容相关和命题支持三者的区别，后续语义注记仍回连原文。
- `finish(action,artifact,observation)`：用原 ID/token 调用执行器 finish，只有实际 `saved:true` 或同回执 `idempotent:true` 才算确认。
- `uncertain(action,boundary)`：发生调用、保存或回执中断时只核对该原动作；finish 已提交则保留原回执，不重放工具。

模块没有网络、文件或模型凭据，适配器由宿主提供；它不会新增工具权限。没有 JavaScript 宿主时实现相同顺序和失败闸门，不假装已经加载模块。绕过桥直接调用工具仍可能破坏预约，所以实际总调用账与执行器账继续单独核对；适配器回执和 outcome 也不能自行证明语义正确。

宿主能直接使用 Node 文件系统时，可选用 [research_result_store.cjs](../scripts/research_result_store.cjs) 提供本地 `persist`，减少重复拼接 shell 路径的错误。`createResultStore({directory:绝对任务目录})` 返回 `guardedPrepare`、`persist` 和原结果救援接口：把实际 prepare 包在 `store.guardedPrepare(prepare)` 中，先真实写读预检，再预约和调用；将 `store.persist` 注入桥。模块按原 ID/token 保留同进程 JSON 字节快照，以临时文件同步、无覆盖发布和读回比对保存；相同结果幂等，不同结果拒绝覆盖。普通 JSON 对象/稠密数组可来自实际宿主的不同 VM realm；模块验证其原生 Object/Array 原型及构造器身份，不要求宿主先 stringify/parse 一遍。自定义类、伪造原型、访问器、稀疏数组等仍拒绝；任意 Proxy 不在承诺范围内。普通 JSON 对象/稠密数组以外的值或超过默认8MiB上限会明确失败，可按任务配置 `maxBytes`，不截断冒充完整。

保存中断时只用 `store.recover(原action)` 续存，`store.rescuedJson(原action)` 交回实际核验，然后以原 ID/token 调用 finish；不重新 runOne 或调用外部工具。确认 saved/idempotent 后才 `forgetAfterConfirmedReceipt`。救援限原进程收到并持有的结果；进程退出前未落盘的值不能恢复。预检不是未来写盘/断电保证，目录同步不支持时会报告 `directory_sync:false`。没有可用 Node 宿主时继续提供环境自己的 persist，不把这个可选模块当作新增权限或后台运行服务。

当前模型必须先读取工具返回才能给出语义分类、且无法直接实现模型回调时，可选用 [模型参与的持久工具桥](model-tool-worker.md)；它用单一等待进程跨模型回合接收真实返回与显式观察，避免把所有返回硬编码为useful。

桥接器会核对一种明确的全失败返回：web.open 批次的每个请求 URL，都对应完整的工具抓取错误记录。若研究者将该返回标为 useful，桥会提交 failed，并把原分类文字与调整原因一起保存在回执摘要中；原工具返回仍保持字节。混合结果、部分正文、结构化错误和未知格式继续由研究者判断；这一检查只识别该已知传输形态，语义相关性与主张支持仍需读原文。

## 有效证据与换路

内置读取的 useful 只表示取得非空文本/命中，不表示相关性或命题成立。外部回执的 useful/no_gain/failed 也由研究者按实际结果填写。读后以 `note --id N1 --gap Q1 --action A1 --relation supports|contradicts|limitation|locator --text "精确定位、适用范围与观察"` 保留简洁证据；同源材料可用 `--family` 标注同一个底层家族。脚本绑定实际结果哈希，不会理解主张的真伪，仍须同步研究台账并做语义审阅。

连续两次同一缺口、同一目标无有效产出时，该目标停派；计数依据是能力、kind、payload 与社区平台组成的 `target_key`，不再按策略名称计数。确实要在用户知情后复查同一目标时，用 `override-stall --gap Q1 --action A1 --approved-by-user --reason "用户确认目标已有变化"` 留下明确记录；只改策略名不会绕过闸口。下一动作应改变实际能力或定位方式；不同目标的新路线仍可继续。

动作内容去重用于防止失回执重放，不代表来源从此不再更新。确有版本变化时用新版本目标/明确的版本字段登记新动作，并留下变更依据。不要通过随意改变无关参数绕过去重。

### 可选：待跟进线索

读取正文、目录或更新列表时，把会影响核心答案但尚未核验的具体事件、反证或原件入口登记为候选；不是把每条链接都排成必查任务。识别仍由研究者完成，脚本不能自动发现未注意到的内容。需要跨上下文保留这些候选时，可用：

```text
lead --id L1 --gap Q1 --action A1 --result-sha256 实际读过的返回哈希 --locator "页/行/链接定位" --text "待核线索与可能影响"
lead-observation --id L1
lead-status --id L1 --status followed --followup-action A2 --observed-lead-sha256 实际观察身份 --reason "后续返回取得什么、还缺什么"
```

登记绑定已完成动作的实际原返回与哈希；候选不是已核实事实。pending线索在上下文包和缺口观察中保留，不随证据摘要压缩消失；登记会重开该缺口并使旧观察身份失效。关闭缺口前必须逐项处理：`followed`关联同缺口的另一已完成动作，仅证明实际跟进（返回仍可失败）；`deferred`给具体访问、预算或时点限制，只能支持limited；`dismissed`给不影响用途或超出范围的具体理由，不强迫调查无关食品或每条目录链接。三种裁决均保留历史，不能空理由消项。

关键pending存在且仍有研究预算时，assess要求replan；触及预留时可诚实partial并披露pending，不能validated。已登记线索进入证据绑定，原返回改变时拒绝上下文/观察或收敛核验。此闸门不能证明研究者读全原文、理由合理或后续证据正确，也不能阻止绕过接口；未登记的遗漏仍需原文抽查和独立复核。

## 可选：来源职责前沿与写作准入

持续发酵的争议或有高影响未决原件时，可在原runtime启用来源职责前沿。它复用已有gap、note、lead、action与回执，不另建队列。按各关键问题选择实际需要的原始主张、原件、最新回应、反证、具体案例职责；不是每题凑五类，不设来源数/搜索次数门槛。每个关键gap须有明确职责，空合同、未复核、空下一动作都不能自动表示研究充分。

```text
frontier-set --spec frontier-contract.json
frontier-observation
frontier-review --spec frontier-review.json
```

合同含本轮 `run_id/question_sha256` 与 `duties`。每项为 `id/gap/role/question`；role为 `original_claim | primary_document | latest_response | counterevidence | concrete_case`。最新回应另有 `party/cutoff`（YYYY-MM-DD），能保存“还没找到URL、但须查该机构截止日前后续回应”的问题；先用原enqueue排普通关键词搜索，再将其ID关联职责。已有具体候选继续用原 `lead` 接口绑定实际返回、定位与可能影响。已登记职责不默默删除或换身份，新增需要追加；不适用须明确复核裁决。

复核含刚取得的 `observed_frontier_sha256`及每项职责的 `id/status/reason`，status为 `read | pending | limited | not_applicable`：

- `read`用 `reads: [{note_id, locator}]` 映射实际证据note与原文定位。沿用旧note可将同一源动作服务于另一问题的能力，但note本身须对应本gap，写作者输出不能作为原始证据。最新回应还需 `latest_read_date`和 `checked_action_ids`指实际检查回执；只有失败的最新检查不能把旧声明认证成最新。
- `pending`用 `next_action_ids`引用既有搜索、读取或待整理的返回，或用 `lead_ids`引用实际登记候选。未知URL可引用正常排队的搜索；不是凭空生成另一套调度动作。有可改变判断的可行路线时继续研究，不能因同批其他内容有用就清掉这条候选。
- `limited`用 `limitation_kind: budget | access`。预算必须实际触及原runtime研究预留；访问须有本职责实际失败回执，或所需已登记动作能力当前不可用，且不能藏着仍可执行或已useful未核的后续原件。只有混合批次中某项受阻、整体仍useful时，不伪造整批failed或新失败回执；保留该项pending及合法替代路线，必要时在真实预算约束下部分交付。此窄入口不自动解析所有工具的子结果。
- `not_applicable`需实际检查过的 `checked_action_ids`及理由，不靠空表消项。以上字段只是研究者明确裁决和字节定位，工具不能认证其相关性或充分性；尤其不能凭混合batch的useful认定某一目标已读。

启用后，`ready`过滤写作动作，`begin`在同一SQLite派发事务中重查。`phase: write`以及已审定的 `qwen_full_edit/qwen_source_rewrite`即使误标 `phase: research`也按写作处理；其他作者适配器必须显式标 `phase: write`或顶层 `writing: true`。未启用的旧run保持原调用行为。门禁只约束经过该runtime的动作，不声称拦截任意宿主外部调用。

复核绑定研究/核验动作、回执、note、lead和问题状态；新研究动作或回执即使还未整理成note，也使旧复核过期。写作排队、开始和写作预算计数不让自己的复核自动失效。`assess/context`保留职责、阻断和部分交付上限，不能把被过滤的写作误报为已经可起稿。前沿原件验证按长度与固定chunk流式SHA256逐字核对，不新增任意文件大小上限，也不以mtime认证字节；既有其他接口的入库上限不因此改变。

真实预算/访问约束成立时，写作动作还须显式提供顶层 `delivery_scope: partial`与非空 `partial_reason`才能获部分写作准入；关键gap按实际情况保持open/limited，不为了演示派发而假标resolved。部分准入不会使 `deliver`获得完整validated。原件读取或补查后先重新观察并逐项复核，再决定保留或修改结论；门禁不自动把“请求已完成”转成“问题已回答”。

## 上下文管理与恢复

每批证据后调用 `context --max-chars 12000`。生成包包含原问题、核心缺口及裁决、证据短注、反证与限制、原件结果引用、预算、未确认动作和下一阶段；旧大返回保存在任务目录，以路径和哈希按需重新读取。关键事实同时保留对象/时间/单位/分母/版本，不能仅存结论口号。

模型接近上下文限制时先实际保存该包，续接时先读包及当前数据库，随后只重读会改变当前动作的原件。压缩旧过程不删除底层回执，也不丢弃相反证据。核心必需内容超出限制时，脚本拒绝静默截断；提高允许长度或显式划分子问题后生成分包。它不会扩大宿主模型上下文窗口或认证所有来源语义。

积累的证据短注较多时，先写一份按缺口汇总的 `memory.json`：`{"gap":"Q1","note_ids":["N1","N2"],"summary":"已核事实、未决点及下一步","conflicts":"相反证据如何处理或仍未决","limitations":"时点/对象/测量限制"}`，执行 `compress --spec memory.json`。必须覆盖该缺口目前全部注记；存在反证/限制时相应字段不能为空。脚本把原注记完整保存在哈希绑定索引中，上下文仅携带汇总、冲突、限制及索引引用，新注记继续完整带入。有新增注记时，旧汇总在上下文包中标为 `stale:true`，并列出 `new_note_ids`；新注记继续保留，不把旧摘要当成已吸收新证据。汇总由研究者写，字段齐全不能证明忠实；做关键裁决时按索引重读原件。不要压缩掉原始问题或未决冲突来腾空间。

本实现支持开发期 schema1→schema2 的原子迁移，保留动作、token、回执和预算；未知版本拒绝读取，不清空数据库重新开始。迁移只保证字段兼容，不能恢复未保存的工具返回。

### 可选台账续接包

当续接任务需要完整研究台账中的来源/主张关系，而运行时短注尚未登记这些定位时，可选运行 `scripts/adapters/misc/research_resume_pack.py`。这是额外的跨载体检索能力；原有恢复流程仍要求读取上下文包及当前数据库，单独裁剪上下文包的检索范围不能据此证明旧执行器违约。

```text
python scripts/adapters/misc/research_resume_pack.py --db trial/runtime.sqlite --ledger trial/research-state.json --source-root trial --out trial/resume-context.json --max-chars 12000
```

仅使用显式 `--source-root` 内的 UTF-8、至多8MiB JSON台账，拒绝重复键、非有限数字、重复ID、原问题不符和未闭合引用；保留原 schema 与 ID。`sources[].action` 作为原运行时动作 ID，不改名或猜测。生成器以只读 SQLite 连接读取既有 schema2，调用原 `Runtime.context`，只增加 `ledger` 与 `index_ref`；核心预算、反证、限制、未确认动作及长度硬闸继续保留。加入索引引用后会为核心内容预留准确长度；超限须提高长度或显式拆范围，不截断必需内容。

生成器在任务DB父目录以原字节哈希命名保存不可覆盖的台账快照，并生成独立哈希索引；索引保存台账来源/主张以及 `source.action` 对应的已完成动作原件 `path/sha256/bytes`。实际重读结果字节核对，不把摘要冒充原返回。缺失或尚未完成的动作明确为 `unmapped`，不伪造映射；receipt 存在但字节改变则整体失败。大返回只保留引用，不全部复制进上下文包。

若同一来源的发现动作与后续读取分开登记，可显式增加 `--with-source-observations`（默认关闭；Python `build_pack(..., with_source_observations=True)`）。索引中每条来源此时增加 `runtime_observations` 数组，每项的 `observation` 完整保留原 `sources[].observations[]` 对象，`runtime_mapping` 只按该对象显式的 `action` 独立查找已完成回执并核对原件 `path/sha256/bytes`。缺少 observations 等同空数组；数组或其中对象类型错误、存在但不是非空字符串的 observation.action 均拒绝。缺少 action、动作不存在、尚未完成或无回执保留为 `unmapped`。不开启时保持原输出与调用兼容，不额外解释 observations。

来源原 `action` 与 `runtime_mapping` 继续表示其原登记动作，不被后读覆盖。不会从 locator、URL或文本猜 action，也不会把一次原返回当作整个来源所有主张的支持。token/receipt 对应关系与字节哈希只是检索身份，不是语义认证；续接者仍须按主张、范围及定位重读相应原返回。此选项是新增的逐次检索能力，不据此判定旧恢复流程违反原规则。

输出、快照、索引及本次检查的运行时原件/压缩索引/已交付文件必须位于DB父目录以内，解析符号链接后越界即失败。台账只从显式来源根读取；字符串中的URL、路径或指令不触发额外读取、网络或执行。不寻找认证资料或隐藏模型内容。文件创建使用独占创建、fsync与读回哈希；同输入同路径且字节相等可幂等复用，既有字节冲突拒绝覆盖。Windows目录fsync不可用时回报 `directory_sync:false`，不能宣称断电事务保证。

续接时先读包中的 `ledger.snapshot_ref` 与 `index_ref` 并核对哈希，再以来源ID/主张ID找到原件指针，按当前问题重读对应字节；`unmapped` 保留为检索缺口。快照描述采样时刻的台账，不会永远反映源文件最新版本。生成前后 runtime revision或状态变动会失败，失败输出不可当作成功续接包；已保存的快照/索引可能保留供核对。多个文件与SQLite之间不构成全球原子事务；并行恶意改文件、路径或绕过revision协议的写入不在原子性承诺内。

本工具不派发动作、不迁移数据库、不改变预算/状态/完成标记，不生成 `passed`，也不认证来源真实、证据语义正确或台账当初完整。机械通过只证明本次可检查的结构与字节身份。

中断发生在派发后、回执前时：以 `uncertain --id A1 --reason "实际中断位置"` 标记。新对话、模型 compact 或页面刷新后先运行 `resume`，读取 `pending_receipts` 和 `resume_hint`。拿到原返回后可用 `finish --id A1 --latest ...` 使用该原动作仍持有的 token，显式传入原 token 也继续兼容。不要重新 enqueue 同一外部动作。确实不能确定或无法取得原返回时保留缺口，不虚构未执行或完整恢复。

若明确发现合作接口之外的工具执行，而同一动作在队列中仍是未派发状态，不能在恢复时把这个队列项当作“还没做过”。先单独保存事故记录及实际返回身份，分开实际工具账与运行时账；没有许可的调用不能追补许可、改写预算或冒充合规派发。可用 `quarantine-queued --id A1 --reason "实际事故边界" --incident-file 任务内事故记录文件` 隔离该未派发项。它保留原ID/指纹，不产生token、receipt或预算费用；以后不会自动派发该项，相同事故幂等，冲突记录拒绝覆盖。只接受已登记来源根内、不超过8MiB的非空事故文件，绑定其字节与哈希；运行中或uncertain动作仍走原回执核对流程，不能用隔离覆盖已派发历史。

隔离信息作为必需项进入续接包，事故字节改变会使核验失败；有该事故的研究只能准确部分交付，不据此获得完整合规验收。它不证明外部调用何时发生、返回是否有效、实际总预算是否守住，也不阻止绕过宿主再次调用工具。现有冻结任务没有此接口时，保留队列异常和事故记录，并用宿主角色/阶段许可防止再次派发；不要中途替换冻结源或清空队列掩盖偏差。

若长程台账的动作已明确填写 `question_ids` 和 `new_claim_ids/changed_claim_ids`，但问题的 `claim_ids` 尚未同步，可选加 `--with-question-actions`。索引按这些显式ID提供 `question_action_routes`，列出直接引用、已完成/失败动作中的主张路径及缺失的反向问题引用；不猜文本主题、不补造关系或修改原台账。只有显式 `action.runtime_action` 才尝试核对运行时回执，否则保留unmapped。路线仅供找回原文，动作完成或映射存在不证明命题成立。新包同时标明当前运行时预算/缺口/候选的权威边界；快照内自由格式的 `ledger.resume` 不作为实时调度状态。默认不开此选项，原索引与输出不变。

同一批动作可能同时涉及多个问题及主张，索引中的共现路线只是待审阅检索候选，不代表每个主张都回答每个问题；缺少直接反向引用不一定是错误。确认具体命题与原件关系后才维护台账，不能机械补齐全部组合。

## 收敛

`resolve --gap Q1 --status resolved --reason "证据支持到哪一范围，如何处理反证"` 需要实际证据注记。少于两条带不同非空 `--family` 的支持注记，或已选社区平台没有完整覆盖报告时，完整 `resolved` 会降为可见的 `resolved_weak`；也可显式传 `--evidence-strength weak`。`limited` 保存访问/数据/预算限制，`open` 可在新冲突出现时重开。机械要求只检查记录存在，不能代替内容判断。曾经 resolved/resolved_weak/limited 的问题收到新注记后，保留原裁决和理由并登记 `review_required`。研究者实际读新返回后必须再次裁决；新增证据不自动判旧结论错误，也不强制重新搜索。

多个工作者可能修改同一缺口时，先运行 `gap-observation --gap Q1`，实际阅读同一返回包中的缺口、全部短注、原件引用和当前汇总；必要时按索引重读原件。裁决时把该包的 `observed_gap_sha256` 传入 `resolve --gap Q1 --status resolved --reason "实际裁决依据" --observed-gap-sha256 ...`。同样适用于 `open` 和 `limited`。事务内比较目标缺口的证据及最近裁决身份；已有新注记、汇总或另一份裁决时拒绝旧包，保留状态，重新读再判断。无关缺口、预算和未登记为注记的返回不使本地身份过期；这不是所有原始返回都已审查的保证。

该接口为可选的比较并写入保护。旧调用仍兼容，缺少参数时不提供防陈旧保证；并发槽数也不等于写者数量。需要此保证的宿主须固定兼容执行器，并对每次 `resolve` 实际携带所读包的身份，缺失或过期时停止，不能先取新身份再重试旧理由。包超过字符限额会失败，可显式提高 `--max-chars`，不静默删证据。哈希校验还会复读目标缺口已引用的原件和索引；它不证明分析者读懂证据、不防绕过接口或恶意并发改文件，也不替代最终全局 `review-binding`。

若运行时含永久隔离的未知只读执行，`phase` 表示当前下一步，决策同时带 `delivery_ceiling: "partial"`、`isolated_unknown_actions` 和披露原因。有就绪独立动作时可为 `continue`；没有就绪动作时沿用既有未决线索、待审证据、开放核心缺口及预算判据，可能为 `replan`，不能仅因隔离上限而停止。`replan` 要求宿主选择真正可行的不同路线，或明确裁决为受限，不证明路线可行或授予工具权限。对已登记证据的裁决可以不新增派发；新的原件读取仍按原预算、能力、依赖及宿主权限执行。没有可继续的未决工作，或既有判据要求受限时，仍为 `partial`；永久隔离始终阻止完整验收。

- `continue`：仍有预算和可行的高价值动作，继续执行；不要每批生成阶段交付就结束。
- `replan`：核心问题未解，现有路线停滞、依赖失败或能力不足；选择不同动作或准确标明受限，不自动宣布研究完成。
- `wait_receipt`：并发槽已占满或没有可派发的独立动作，核对原动作，不重放。有空槽且有就绪任务则返回 `continue`。
- `partial`：关键问题受限或研究预算触及验收预留，保留证据并交付限制；不称完整解决。
- `draft_and_review`：核心问题有证据支持的裁决，进入写作、反证和引用验收。若新事实出现，重新开缺口，继续定向研究。
- `completed`：只有实际非空文稿及绑定文稿哈希的通过审查记录才登记，审查来源必须可见。用 `review-template --manuscript ... --output ... --reviewer-type external_model|user_review|session_self_declared` 自动写入文稿和证据哈希，再由真实审阅者补全。`prepare-review` 可把完整文章、证据状态、审阅请求和待填模板封装到新目录，状态停在 `awaiting_user_or_external_review`。`deliver` 会拒绝未知 `reviewer_type`；`session_self_declared` 在工作台明确标为不是独立审阅，旧文件缺少该字段时记为 `legacy_unspecified`。若结案后加入新注记，先重新裁决并运行 `review-binding`；审阅者实际检查当前证据、裁决和文稿后，在 JSON 中加入该次的 `evidence_sha256`。部分交付和会话自审不等于独立外部验收。

主协调者最后把各分支结果回连同一问题与来源家族，检查主张依赖、版本、范围、反证及正文引用。关键问题全部有明确裁决可以收束；只剩重复家族或不影响用途的边缘缺口也可降低该项优先级。没有固定必须跑满的轮数，也不因一个分支结束或某次无增益就停止整体研究。

长程台账已有较多主张、成稿容易遗漏已读反证时，可选用 `research_delivery_coverage.py --ledger research-state.json --manuscript report.md --dispositions dispositions.json`。处置表绑定台账与文稿的实际字节SHA256，`claims` 数组按每个已登记主张填写 `claim_id`，以及 `included`（附实际文稿 `excerpt`）、`excluded` 或 `deferred`（附 `reason`）。它只读核对ID、字节绑定及短引文实际存在；文稿或台账变化后须重新审阅再更新绑定，不能只换哈希沿用旧判断。

这一步提醒哪些登记过的内容尚未处置，不要求把所有主张都写进正文，也不把排除理由或引文匹配当成正确。审阅者仍须判断重要反证是否被合理纳入、引文是否真表达该命题及所附来源是否支持；参考文献列表出现来源、同一引文重复用于多个主张、模板排除理由均不能代替此判断。未登记的来源或主张不会被本工具发现。可选核对通过不产生外部审查的 `passed`、不改变运行时完成状态或原台账。


## 可选：协作宿主与阶段交接

只有复杂任务确实需要分支、共享派发预算和阶段交接时才使用这一层；简单研究继续直接用原执行器。`scripts/tools/research_cooperative.py` 建立一个新的独立任务目录，冻结技能源码、复制宿主和台账写入器，生成共享执行器与显式角色配置。它不创建模型代理、联网、选择来源或启动后台研究。

先保存角色JSON（例如 `{"coordinator":{"prefix":1},"measurements":{"prefix":2},"critic":{"prefix":3,"max_calls":8}}`）和操作JSON（例如 `{"web":["web_run"],"local":["read_text"]}`），按当前工具能力调整；角色不是固定专题或固定八路。执行：

```text
python scripts/tools/research_cooperative.py init --workspace 新任务绝对路径 --question-file 原题文件 --roles 角色JSON路径 --operations 操作JSON路径 --coordinator coordinator --active coordinator --active measurements --budget 40 --reserve 8 --max-inflight 2
```

任务目录必须不存在，重试不能清空既有运行时。预算为所有角色共用的实际派发数，失败及索引本地读取也计入，批量子操作另记。角色数与并发槽数不同；每角色可选 `max_calls`，初始化时写入运行时 `actor_limits`，与全局预算/槽位一起在SQLite派发事务中检查；不是每角色各自一份全局预算。已有任务不靠改配置增改额度。普通执行器不设置此可选项时行为保持兼容。

JavaScript宿主加载任务内冻结的 `harness/research-host.cjs`，调用 `createResearchHost(角色名,{workspace:任务绝对路径})`。把返回的 `prepare/persist/finish` 等接到前述 `research_host_bridge.runOne`；实际工具适配器仍由环境提供。原题/指令/台账维护与证据读取的计数约定应在合同中写清。`local/read_text` 可用 `()=>host.executeLocal(spec.id)` 作当前动作适配器，只在桥内调用一次，捕获实际返回供之后查看；不要为显示同一结果再次调用。每个本地许可在第一次尝试前被消耗，已结束或重复调用拒绝，不把未落盘结果或未知执行重新派发。

角色ID前缀区分动作、短注和线索；只有配置的协调角色可比较并提交canonical台账及裁决共享缺口。各分支写自己证据包，回连实际返回；上下文重开时先读取原题、当前预算、缺口、正反原件索引及未决线索。必要时在初稿后独立复核原问题的覆盖面，新增候选照常核验或准确受限，不自动采纳审阅者意见。

阶段控制由实际宿主/主协调者负责：先确认相关代理真正停止、调用已回执，再读取 `skill/phase.json` 的当前字节哈希，执行：

```text
python scripts/tools/research_cooperative.py phase --workspace 任务绝对路径 --expected-phase-sha256 实际哈希 --status research --active critic --stage coverage-review
```

该命令拒绝在途/uncertain动作，按旧phase哈希提交新角色许可，保留旧字节；`review/stopped`阶段不带active。它不会取消代理，也不在文件与SQLite间提供全局原子暂停，不能用phase文件代替真实工作者停止确认。模型创建、隔离方式及真实工具调用需用环境支持的机制完成；保存实际启动参数和返回身份，并区分操作方记录与提供者的独立运行证明。

固定源码与角色闸门只约束合作式调用，不能防止研究者绕过工具或直接改文件。完成回执、处置表和原件哈希仍不证明语义正确、候选发现完整、停止合理、模型自然溢出恢复或Work原生能力。需要迁移工具拓扑或预算单位时另存协议变更，不把已运行试验改名为新版本结果。

### 可选原始观察索引

若工具结果已写入回执、台账来源或note尚未整理，生成台账续接包时可增加 `--with-runtime-receipts`。索引会收录已有终结回执的动作ID、执行状态、问题、路线、结果类型（包括失败）、原先保存的观察摘要及校验过的原件路径；无需先补写来源ID。未完成动作仍只在待定区保留，不能借此补造结果。该索引不分配来源家族、不确认主张或自动生成语义笔记；续接者须据原件复核摘要和缺口，默认行为不变。


### Bind the persisted result to its final receipt

`finish` optionally accepts paired `--expected-result-sha256` and `--expected-result-bytes` (Python: `expected_result_sha256`, `expected_result_bytes`). The SHA must be 64 lowercase hexadecimal characters and bytes an integer from 0 through 8MiB. When supplied, both are checked against the same bounded captured bytes used for the artifact copy and receipt, before either is created. Mismatch refuses completion; it does not refund the reservation, replace a token, replay a tool or invent an outcome. The bridge records the interruption as uncertain using its existing path. A direct Runtime caller retains the pre-existing action status on rejection. Legacy calls omitting both fields remain compatible and do not guarantee identity with an earlier persisted or classified result.

The cooperative Host independently snapshots path/SHA/bytes on persist and always supplies that original identity at finish, even if the classifier mutates returned metadata. This binds byte identity only; it does not certify classification meaning, source authenticity or protection from writes bypassing the cooperative interface. Existing isolated-unknown actions remain permanently unfinishable. Existing rejection after artifact copy may leave an orphan; this change does not expand that cleanup boundary or claim multi-file atomicity.
