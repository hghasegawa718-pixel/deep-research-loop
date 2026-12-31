---
name: deep-research-loop
description: "深度研究、技术综述、事实核查、尽调、舆情和公开史料溯源。新研究先问模式并等待；续案先 status。建案后聊天结论、排名、表格和附件同属交付；未取得当前 publish 放行只报进度。先读首屏执行卡，按工作台 workflow 执行，不因上下文长跳过独立盲审。"
---

# 证据驱动研究循环｜建案后执行卡

`progress_only`＝只报进度，继续工作；`review_only`＝仅审稿；`release_verified_bundle`＝只交付本次核验包。无字段、报错或状态冲突一律不交付。

**先看 `workflow`，再看长正文。建案后，直接在聊天中回答研究结论、排名、推荐、比较表、摘要或给文件，都是交付。** “只发聊天”“先交再补”“时间不够”“我已核对原文”“文末注明局限”均不是放行条件。下面是当前受控案卷的唯一流程；后文的 legacy 命令、写作建议、自动降级、反墙建议不得覆盖它。技能维护和故障排查本身不新建研究案卷。

1. **入口**：新研究先问用户选择模式并等待；已明确则沿用。`task_open` 后立即记下 task_id、mode。续案、换进程、压缩上下文或不确定进度，先 `status`，不要重建案卷。每次读取首字段 `workflow` 的 `output`、`action`、`gaps` 和 `stop_count`。旧客户端没有该字段时视为未放行，重新加载工作台。
2. **先定用途再取件**：用户点名必须核实、决定核心结论、原件或关键反证的 URL 用 `purpose=required`（缺省）；发现线索、备用链接、可选旁证在取前显式标 `purpose=exploratory`。同批可混合。探索失败只记在 `coverage.exploration`，对应停止项仍禁止重试，不阻断其他必需证据。探索成功先 `source_read`，要引用则用 `investigate` 传 `plan={"objective":"选为正式证据","promote":["S003"]}`，转正后按必需证据验收；不得失败后降级、把所有材料都设为可选或用可选反证掩盖争议。详见[双轨取证](docs/research-rounds.md)。

   **取件**：按模式并行互补检索 → `investigate` → `source_read` 取正文，按需 `artifact_submit`。不能把来源数当成完成度。`ok=true` 只说明这一步成功，检查全案 `coverage.complete`。必需取件失败先通知用户；探索失败在进度里汇总。`stop_urls` 或 `network_stop_urls` 非空立即停止相应访问，不换网址别名重试；不得用第三方数据顶替原计划缺口或删掉失败项。未解的必需缺口阻断研究答案。只剩探索失败时继续调查和审稿，披露影响；没有足够正式证据不得成稿。
3. **能写就继续，不等用户催**：证据足够且覆盖完整后，`article_write(task_id,base_revision,content)` → `ground(task_id,revision,packet)`。按 [证据包格式](docs/research-rounds.md) 提交逐句 claims、真实引文、3–5 个假说、反证、局限及 mode_evidence；只调用无包诊断不算通过。正文引用至少 2 个不同来源，不设数量上限。按需分批取证，不得为凑数或省篇幅删减必要引文；逐项绑定、复取、审查，不能截断。`review_ready` 未明确为 true 不派审。
4. **送审二选一**：已就绪时使用 `controlled-review TASK_ID --adapter ADAPTER --bundle`；或者 `review_request → review_bind → 独立审稿进程 review_read → review_submit → 主角色 status → publish`。不要同时走两条路线。没有 `claim_read`；`claim_targets` 来自 `review_read`，逐条写入 `audit.claim_checks`。主角色不得代签，缺独立会话如实报待审。退修须补新证据、追加新版本、逐项 resolutions、重新 ground、换新审稿会话。`approved` 只是待发布。
5. **发送前最后一步**：主角色必须拿到此案、当前版本的 `publish.workflow.output=release_verified_bundle`，或受控控制器本次成功返回的等价 `--bundle` 清单。核对 `completed=true`、`seal_accepted=true`、`delivery_blocked=false` 和 md/docx/verification 三项；只交付该包，不另写一篇未审答案。`status`、历史文件、`review_submit`、`sealed`、`accepted` 单独均不是放行。即使只要聊天，也只能据已审版回答，不添新主张。本地封签不代表宿主端到端见证。

**无法继续时只交接状态，不交结论**：`案号｜模式/轮次/版本｜阶段｜有效原件数/缺口数/停止项数｜失败码｜下一动作或需要用户决定的事项`。不要贴正文、排行或未审文件链接。可恢复时继续执行；确需用户决策才暂停。长上下文先发此交接，再从同案 status 恢复。若用户要求改变研究范围，先取得明确决定，旧案保持未完成，不能把改范围说成补齐原案。

下文 `scripts/`、`references/` 均相对本技能目录。Python 统一用 `python`（3.10+ 标准库优先）。统一命令入口为 **`python scripts/drl.py <命令>`**（`drl.py list` 查看全部核心命令），脚本见 [脚本导航](scripts/INDEX.md)、文档见 [文档导航](references/INDEX.md)。检索与抓取必须按下方「工具调度硬闸门」执行：通用搜索与平台专用搜索（配套 **`agent-wholly-reach`（AWR）**适配器/命令）并发互补；反爬按“平台专用适配器 → 通用反爬/渲染工具”逐级升级。

> **Windows 用户**：用 `.\drl.ps1 <命令>` 代替 `python scripts/drl.py`，它会固定 `chcp 65001` + `PYTHONUTF8=1`，避免中文乱码；JSON 一律走 `--payload -` / `--payload-file`，别写 bash heredoc；文件由 Python 写 UTF-8，别用 `Out-File`（PS 5.1 默认 UTF-16 会毒化 `json.load`）。详见 [anti-wall-3.2.md](references/anti-wall-3.2.md) 第 10 节。

## 🚫 开工前第一动作：先问用户选模式（DRL 强制；先于调用任何脚本、搜索、抓取或回答研究内容）

**在任何初始化、检索、取数、抽帧或写报告之前，先向用户问一句并等待回答：**

> “这次要用 DRL 的哪种研究模式：`forensic` 法证/事实核查、`academic-tech` 学术/技术深潜、`due-diligence` 商业/投研尽调、`opinion-quant` 舆情/社媒定量（可单选或组合）？如为公开信息调查/失传媒体溯源，也可加/改走 `detective` 侦探工作线；你希望选哪种？”

- 用户未明确选定前不按默认模式开工；若用户已在本条请求中明确写模式，可复述确认。
- **换线必须再次向用户确认**：出现新证据、题型变化、工具链不匹配、需要组合模式或风险口径改变时，先暂停并报告“当前模式/已做工作、换线触发事实、建议切换或新增哪条模式及原因、将用哪些工具和门槛、哪些旧结论需重核、其他选项”；请用户决定下一步换哪条模式。未确认前保持当前模式并记录“模式变更待确认”，不得静默切换或按新模式结案。
- 选定后才进入下方“每次调用的必做动作”；具体模式门槛见 [研究模式 3.0](references/research-modes-3.0.md)。

## 工作台验收 v2（优先）

按 `task_open.mode_contract` 和 [专项证据与审稿格式](docs/research-rounds.md) 构造 `ground.packet.mode_evidence`。缺证据、旧来源、非独立会话或未逐条核验均不得宣称通过。主审分离，传入可用的主会话 ID；审稿端 `review_read` 后按 `claim_targets` 提交逐条 `claim_checks`，并核实全部退修项。失败时先看 `stop_urls`；停止项不得自动重试。仅交付当前 `publish` 返回、`completed=true`、`delivery_blocked=false` 且 `seal_accepted=true` 的文件包。会话绑定不等于宿主证明。

## 受控取件故障：立即报告，禁止自行降级（优先于旧的取件与交付说明）

- 每批先核对 2–8 个不同的公开 HTTPS 原件，至少一个 `web`，再加真实 `primary` 或 `platform`，不得仅改标签。`stage=preflight` 时按 `issues[].source_number`（从 1 起）修正后再提交，未发生取件；HTTP 地址先核实站点确实支持 HTTPS。
- 第一次 `FETCH_INCOMPLETE`、`notify_user_now=true` 或审稿复取失败时，**在下一次工具调用或写稿前**告诉用户：案号、失败数/总数、失败来源、`reason`、已归档数量、下一步。旧 `ValueError` 不足以判断 DNS 故障。部分成功也必须检查 `status.research.coverage.gaps`。
- `DNS_FAKE_IP` 表示系统解析结果全部位于 198.18.0.0/15，常见于 VPN TUN。仅对已确认可向公共解析器查询的公开域名，按 [TUN 恢复流程](docs/research-rounds.md) 在独立 CLI 进程设置 `DRL_TUN_DNS=alidns` 或 `google` 后重试同批；审稿复取用同样配置。只向所选服务发送域名。不改系统网络，不关闭 TLS，不把合成地址列入白名单。私有域名不使用公共解析。
- 规则更新遇 `RULES_CHANGED_RESTART_ROUND`：先报告并核对 status；无进行中审稿时 `restart_round`，保留原案、原 URL 及全部未解决需求，重新 investigate。阻断持续则只报进度和缺口，询问继续修复、暂停或明确调整范围。禁止用 `fetch`、本地文件、旧案卷、临时评审或 `advisory` 标签替代受控原件、票据、独立审稿和 `publish`。草稿永不计正式通过。
- `academic-tech` 建案后列出核心论文的引文追踪、勘误核查及适用性；非论文主题写明不适用依据，不虚构论文。核对实际信息增益、修订差异、账本、逐句引文、反证及独立审稿状态。仅 `publish.completed=true` 且交付文件核验通过才交付正式稿。

- 受控流程中，`status.ok` 只表示能读状态；`delivery_blocked`、`next`、覆盖缺口和审稿记录优先。不得在工作台之外手写或转换正式交付文件。未获明确草稿许可时只给故障通知，不能以文末免责声明代替用户选择。受控案卷的内部稿件只留在工作台，不以聊天或附件对外交稿。
- 同一主机多篇百科条目不等于多个独立来源。按原件摘要去重；公告所说的预定日期与实际发售日期分别取证。`transport.final_url` 存在时按最终正文检查题名、对象和引文，原始计划 URL 仍是引用绑定键。

## 每轮执行流程与分支处置（Agent 主规则，2026-12-27）

> 当前脚本范围看 `python capabilities/plan.py audit`；历史审计在 `docs/adapter-audit/`，不以旧数量或历史成功率代表当前能力。下列按需规则优先于旧的无条件调用说明。

### 完整脚本分类与路由工作流

全量脚本由 `capabilities/registry.json` 逐路径登记，`capabilities/SCRIPT_CATALOG.md` 自动生成完整索引。`candidate` 才进入 `next_steps`；`manual/review/diagnostic` 分别为审卡、边界和故障说明；`support/internal/maintenance` 必须由父入口、控制器或维护流程调用。不要根据文件名批量点脚本。

运行顺序：`audit` → `list` → 按 `platform/object/need/have` 调 `plan` → 缺输入时补已观察事实 → 查看第一候选的 `input_modes/outputs/dependencies/exclude_facts/failure_branches` → 执行对应业务入口 → 留原始回执 → 按 `verify` 检查 → 用 `check` 计算仍未满足 need。`first/choices` 是推荐，不是执行日志；`next_steps` 只放无上游缺口、未被排除的候选，并把同脚本的多项需求折成一项。相同 `exclusive_group` 同批只执行首选；替代路径仅在前一路明确失败且未触发 boundary 时重规划。

- `waiting_input` 补对应模式的输入；`manual_gap` 留缺口；`blocked_by_facts` 停止该对象的网络 lane；`recheck_required` 先核代码版本、合同和回执。输入缺失不得靠猜，空结果不得外推全量，partial 不得标 complete。
- boundary 事实（登录/验证码/拒绝/限流/付费墙等）阻止联网候选；`local_only=true` 的本地解析、统计、比较、合并可对已保存的原件继续处理，但输出不证明远端来源。
- `exclusive_group` 是同一对象、同一 need 的替代器选择；不同来源的独立证据不互斥。可见候选需求按 DAG 分批；合并器必须绑定上游 receipt 和相同 object ID，不能把 partial 合并说成完整。
- `outputs` 与 `verify` 是产物要求；CLI help、health、exit 0、公共索引命中和完整字段都不等于业务取证通过。访问或运行失败用逐卡 failure branch 记录，不自动扩预算、换身份或把失败记成 0。
- 新增/重命名/删除脚本、更新合同、修改能力代码后依次运行 `python -B capabilities/plan.py audit`、`python -B capabilities/plan.py catalog --catalog-check`、本仓测试及 `python -B scripts/sync_roots.py --check`（AWR 在可用 DRL 根下运行）。共享脚本先统一源并同步，再显式更新两仓各自 registry 的哈希。

### 每轮按证据缺口选型（离线计划，不是执行证明）

**先规划、再执行，不逐个询问脚本。** 先把目标标成平台、对象、证据需求、输入现状、访问边界和范围/请求预算。以 `plan` 输出的第一候选为单对象最小路线；除非各 lane 独立或一个候选能合并多个 need，不把全部替代器同时发起。公开搜索任务在无边界时并行互补“通用搜索”和“平台原生搜索”；结果去重后逐条回源，索引命中不算正文。已知 401/403/429、验证码、登录墙或付费墙后，受阻对象设对应 `--have` 边界事实并结束其网络 lane；不靠换浏览器/代理/身份继续访问。无边界时，通用页按输入分流：已保存 HTML → `extract` 正文或 `mdream` Markdown；显式 URL 清单 + 预算 → `public_fetch_batch`（逐 URL 记结果）；一个公开入口 + 同域链接 + 页数预算 → Crawlee 静态遍历，Crawlee 未装而 Scrapy 可用才用 Scrapy；只有证据表明正文须 JS 执行且普通浏览器就绪时 → Crawl4AI 单页渲染；字段抽取 → AutoScraper（显式 URL + 示例值学习规则，或 URL + 已保存模型复用）。先查 `show` 中 `input_modes`/`dependencies`，确认运行时。`page-budget` 不等于硬网络请求上限；要求计入全部重试/跳转时加 `hard-request-cap` 并保留缺口。具体逐脚本合同见 [全量脚本索引](SCRIPT_CATALOG.md)；角色、顺序、输出合并、失败分支见 [调度合同](capabilities/README.md)。

**通用边界事实**：`access-denied`、`http-401`、`http-403`、`http-429`、`captcha`、`login-required`、`rate-limited`、`paywall` 阻止候选继续联网。边界只阻止依赖新网络的候选；有 `local_only=true` 的输入检查、解析、分析、比较和归档仍可对已有原件执行，输出不得宣称远端已重新验证。

**本地物证交接**：`python awr.py artifact package.json --need comments --object-url URL` 生成回执。支持 `comments`、`roots`、`replies`、`subtitles`、`frames`、`audio`。可用 `--verify-receipt-sha256` 和 `--package-out` 从既有评论分析回执转换出物证包。DRL 在 `investigate.plan.sources[].local_needs` 中声明所需类型，使用主角色 `artifact_submit(task_id, batch_id, object_url, need, raw_b64, receipt)` 递交。工作台重读原件并复算观察值，`ground` 和 `review_request` 再检查。`scope=local` 表示来源为调用者提交的本地材料；公网正文由工作台独立获取。

**本地评论样本需留证时**：`python awr.py analyze comments.jsonl --out results --require-evidence sample`。输入逐行含稳定 `id` 与非空 `text`，同一平台 ID 的内容冲突须先核对。单独保存 `receipt_sha256`；用 `python awr.py analyze <回执路径> --verify-receipt-sha256 <原摘要>` 复核。`execution` 是分析进程信息，`coverage` 是规划器字段检查，`partial` 限本地语料；不能证明平台采集、全量或送审通过。

1. 研究任务先由用户选模式，再完成本轮规则回读。把目标拆成平台、对象类型、证据类型、时间范围和预算。每一项必需需求单独验收，不因某一路成功而关闭其他需求。
2. 以技能根为工作目录。先 `python capabilities/plan.py list` 查看可选需求；再按对象运行 `python capabilities/plan.py plan --platform bilibili --object video --need roots danmaku --have url cid`（示例）。只传已有输入的**类型名**，不传实际地址、身份或凭据。将结果纳入本轮 `tool_plan`，详见[调度合同](capabilities/README.md)。
3. `candidate` 只表示该项有匹配候选。按 `next_steps` 安排本批，勿把全部 `first` 当成可并行任务；`check` 后按 `blocked_by` 补上游。互补来源并行，依赖上游回执的合并、统计后置。同类已满足即停，交叉验证仍须独立来源。`waiting_input` 先补输入，`manual_gap` 显示未覆盖，`recheck_required` 先复核版本和业务合同。历史帮助、健康检查、索引命中都不是本轮原件。
4. 记录目标、脚本版本、来源、定位、实际数量、范围、停止原因和缺口。使用 `check` 做字段预检；未命中、截断、登录或验证页面不可写成零条或全部完成。访问受限时停止该路径，不自动切换会话、身份或规避验证。规划器不执行脚本、不授予权限、不放行交付。
5. 在 `investigate.plan.sources[]` 逐 URL 列出 `needs`（默认 `["body"]`），以 `coverage.gaps` 而非进程成功判断缺口。受控公开正文与显式声明的本地物证分别验收，缺少任一必需项会阻止送审。
6. 红队退回按 `--finding` 和 `--gap` 逐项重开。只有工作台实际接纳的原件才能用来送审；计划和自填记录不能替代取证、审稿或双格式交付。

### RFC-0016 受控工作台（所有运行环境通用，优先于旧案卷命令）

- **先确认用户选择的研究模式**。用 `python scripts/drl.py harness` 查看调用模板，用 `harness --harness generic-cli --render` 预览 CLI 用法。`DRL_HARNESS` 只选择调用提示，不授予权限，也不决定存储位置。详见[运行时适配与双角色示例](docs/runtime-adapters.md)。
- **入口与隔离**：`python scripts/drl.py cworkbench` 启动 MCP stdio；根 `mcp.json` 只注册 `drl` 主角色。无 MCP 时使用 `python scripts/drl.py cworkbench --call NAME --payload -`，从 stdin 传 JSON 对象。独立的 `DRL_WORKBENCH_ROLE=reviewer` 进程仅提供 `review_read` 和 `review_submit`。两角色须指向相同的状态目录，默认使用 `~/.drl/gateway` 与 `~/.drl/workbench/tasks`；可通过 `DRL_STATE_HOME` 统一指定，或分别设置 `DRL_GATEWAY_HOME`、`DRL_WORKBENCH_ROOT`。
- **新案卷**：`task_open(question, mode)` 必须显式传入用户选择的模式。工作台在 R0、退修、重开与审稿返回后回读规则并保存摘要。程序读取不等于 Agent 理解，也不能证明用户意图。`investigate` 并发获取已找到的公开原件；`source_read` 按来源 ID 分页。它不会替你做上游搜索或证明已运行平台专用适配器。参数与故障恢复见[受控研究回合](docs/research-rounds.md)。
- **送审条件**：`article_write` 追加当前稿，`ground` 传入 `packet`，核验引文、参考链接、局限披露、3–5 个竞争假说、反证与信息增益。尽调和舆情定量模式必须有引文支撑的计算。`ground` 不传包只诊断，只有当前版本 `review_ready=true` 才可选择以下一种方式送审。
  - **受控审稿**：运行 `python scripts/drl.py controlled-review TASK_ID --adapter ADAPTER --bundle`，将 `ADAPTER` 换成可用的 `claude`、`codex` 或 `cli`。使用 `cli` 时另传 `--base-url` 和 `--model`。控制器自行签发票据、绑定独立审稿会话、核验本轮封签并交付，不要再手动申请票据。命令失败时不要把同名旧文件当成本轮结果。
  - **分步审稿**：用 `review_request` 冻结稿件，原样派发审稿提示。由控制器调用 `cworkbench --bind TICKET SESSION_ID` 或主角色调用 `review_bind` 绑定真实、稳定的审稿会话 ID。绑定成功后将真实 ID 传入审稿进程的 `DRL_REVIEWER_SESSION_ID`；审稿人用 `review_read` 读取快照和本会话重新取得的公开原文片段，再用 `review_submit` 提交；主角色不得代写审稿意见。没有可靠会话 ID 时保持待审。
- **退修**：`status.research.pending_findings` 逐项列出未解问题。工作台启动下一轮、回读并尝试并发复取。主角色须找新材料，用 `investigate` 取原件，追加新稿；`ground.packet.resolutions` 逐项绑定新证据、修正理由、正文定位。仅换措辞或复用旧内容不结案。复审必须使用新会话；审稿人据匿名定位项逐一核验并通过 `verified_checks` 确认，未解决则继续退修。
- **双格式验收**：`publish` 或 `controlled-review --bundle` 仅在 `completed=true` 且 `bundle.files` 包含已校验的 `md`、`docx` 和 `verification` 后交付两份成品。导出失败先修依赖并重试 `publish`，不重复送审；分页状态另看 `bundle.toc_status`。`restart_round` 使旧票据失效，保留未解问题。
- **发布与证明分开**：分步审稿时由主角色检查 `status` 并调用 `publish`。`acceptance_scope=workbench-seal` 时，`accepted` 和 `seal_accepted` 仅表示当前版本、正文摘要、审稿记录、grounding 和回执链通过封签校验。`status.ok`、审稿 `pass` 和本地封签都不是宿主端到端交付证明。CLI/MCP 无外部证明时保持 `e2e_accepted=false`、`delivery_status=unattested_draft`。旧案卷用 `gateway admit` 验证端到端交付；`hostjournal --schema auto` 只投影已有事件。

### RFC-0011 通用 Portable Gateway 与强制降级协议（legacy 文件案卷）
- **旧文件案卷的 portable 入口**：`python scripts/drl.py gateway ...`；支持 MCP stdio：`python scripts/drl.py gateway mcp`（initialize/tools/list/tools/call）。仅旧文件案卷需要单独注册 gateway MCP；只能跑 CLI 时用 `drl.py gateway status|prompt_issue|reviewer_event|reread|seal|present_verify|admit`。Gateway 的权威 state/receipts/signing key 必须放在 agent workspace 外的外部路径（用 `DRL_GATEWAY_HOME` 或宿主配置指定，不得放在 workspace）；agent 不得直接编辑这些文件，也不得绕过 gateway 自写 accepted/seal。
- **能力探测**：`drl.py gateway capabilities --adapter <name> --hooks <csv> [--can-block-present]`，返回 `enforcement_level`。禁止用提示词宣称能力强于实际探测。
- **三级 enforcement_level**：
  - `host-enforced`：仅当宿主 adapter 能物理阻止未验证 present/export，并自动采集真实 reviewer spawn/session/prompt/file/turn 事件。
  - `gateway-enforced`：宿主不能 block present，但 agent 的副作用/导出确实只能经 gateway/MCP/受控沙箱，gateway state/signing key/最终 export 在 workspace 外；报告必须写 `gateway-enforced`，不得写 host-enforced。
  - `advisory`：仅凭 SKILL.md/CLI/MCP 可选工具，agent 仍能任意写文件/直接 present/读签名 key；只能输出 `delivery_status=unattested_draft`，不得声称 fail-closed/accepted/通过。
- **降级规则（fail-closed）**：
  1. 无宿主 hook/guard：不能进入 host-enforced，只能按沙箱/导出能力降到 gateway-enforced 或 advisory。
  2. 旧 E2E admission 缺真实 host journal（reviewer_spawned/prompt_published/prompt_consumed/file_written/turn_ended/present_requested）或真实会话 ID 时，列明缺项，不得声称宿主验证通过；不据此推断 RFC-0016 的 `publish` 结果。
  3. Gateway/MCP 不可用、policy deny、lease 失败/过期/重放、receipts verify 失败：拒绝 accepted，不得回退到 lead 自填 lifecycle-events 自签状态。
  4. 无 MCP 配置且无宿主 hook：视为 advisory；若宿主能保证受控导出/只读 workspace，才可降级 gateway-enforced。
  5. 任何降级都必须在最终报告顶部写：`enforcement_level`, `e2e_evidence`, `delivery_status`, `gateway_receipt/errors`；不得隐藏。
- **旧案卷提交前检查**：`drl.py gateway verify_receipts` ok；gateway seal manifest artifact SHA 与 final 文件一致；`gateway admit` 返回 accepted=true 才能称通过。不同 harness 的 adapter 只负责能力探测、事件采集和 present/export 拦截，不得复制策略或默认假定任何特定 harness。

### RFC-0012 单轨 Gateway 执行（仅 legacy 文件案卷，优先于旧 start/gate）
- **文件型 Gateway 只能用 `drl.py gateway task_open` 建案**，生成 `gateway_task_id` + managed `manuscript/drafts/v0001/article.md`/plan/state + gateway receipt。旧 `drl.py start` 创建无 `gateway_task_id` 的 task 属 legacy，`lifecycle.verify` 报 `CASE_NOT_GATEWAY_OPENED`；不得当正式 case。
- **报告只能写 managed manuscript**：禁止把根目录 `*-report.md` 当作交付；无 managed draft 但工作区有根报告报 `REPORT_OUTSIDE_MANAGED_MANUSCRIPT`。最终 artifact 必须来自 `gateway seal` 的 `deliverables/lifecycle-manifest.json`；手工 `Copy-Item` 到 deliverables 不算 seal。
- **Reviewer 必须 gateway-issued prompt**：`gateway prompt_issue` 产生 prompt/receipt；reviewer 必须写 canonical `red-team-audit-rN.json` 并经 `gateway reviewer_event`。聊天 verdict（`PASS_WITH_MINOR`/`REVISE`/“修正后可交付”）不是 audit，不得据此改稿或交付。prompt 含“修订稿/上一轮/仍存在/prior findings”等 prior 线索而 audit 标 `blind=true` → `PRIOR_FINDINGS_PROMPT_REQUIRES_BLIND_FALSE`。
- **每轮 grounding/state 门**：每次 draft 修改后必须重跑 grounding；`hard_pass=false` 或 `uncited_high_risk_count>0` 阻断 closure；`research-state` 必须 settled（非 draft/researching），claims/actions/sources 与 final report 同步；`grounding ok=true` 不等于 grounding pass。
- **双出口 guard**：`present` 只允许 sealed artifact；最终答复中的 `.md` 链接也须经 gateway `final_guard`，未封签报告链接报 `UNSEALED_DELIVERY_LINK`，只能标 `enforcement_level=advisory`、`delivery_status=unattested_draft`，不得称完整研究报告/最终稿。无 hook harness 不能提供完整草稿链接交付，只能 blocked/advisory 声明。
- **单轨**：下文旧 `start`/`gate reread`/`closure`/`research_manuscript` 说明仅为 legacy 诊断/历史兼容；文件型案卷只执行 `gateway task_open → prompt_issue → reviewer audit → reviewer_event → reread → closure/seal → present_verify/admit`。不要再以 `start --fresh` + 手工报告完成研究。

### RFC-0013 最终输出 Guard 优先级与备用/降级（跨 harness）
- **硬优先级（从强到弱，先用最高可用层）**：
  1. **P0 host pre-send output hook**：只有能在任何未验证内容展示前阻止发送的接口才符合此级。只控制回合是否继续的回调不算发送前拦截。须调用 `gateway final_guard` 或 `gateway submit_final`；超时、异常或校验失败均阻止交付。只有经可信证明核实该出口实际受控时，才可对 final channel 标 `host-enforced`。
  2. **P1 forced gateway final-submit tool**：最终交付只能通过 `drl.py gateway submit_final --task-dir TASK --text "..."` 返回。`submit_final` 只有在文本通过 `final_guard` 且 task 存在有效 sealed `deliverables/lifecycle-manifest.json` 时才返回 `accepted=true, delivery_status=sealed`；否则 `accepted=false`（`UNSEALED_DELIVERY_LINK`/`LIFECYCLE_SEAL_MISSING`），标 `unattested_draft`。这是最推荐的跨 harness gateway-enforced 路径。
  3. **P2 external output proxy**：LLM API gateway / MCP response proxy / SSE interceptor 在 response 返回前调用 `gateway final_guard`/`submit_final`；可 buffer/hold/block/rewrite；必须覆盖所有输出路径，streaming 不得先发未验证 token。覆盖全部路径才可标 `gateway-enforced`。
  4. **P3 UI renderer / endpoint DLP 兜底**：UI/浏览器/终端 DLP 可调用 `gateway sanitize_final --task-dir TASK --text "..."`，把未封签 `.md` 链接替换为不可点击/已移除；不得自动 fetch 未验证图片/URL；只是 defense-in-depth，**不得**把结果标 accepted/host-enforced，最终仍 `enforcement_level=advisory, delivery_status=unattested_draft`。
  5. **P4 post-emission scanner/audit only**：assistant/message 等只读事件回调在消息发出后检测，只能写 violation log（`UNSEALED_DELIVERY_LINK`），不能撤回/阻断已展示内容；必须标 `advisory/unattested_draft`，不得称 blocked/pass。
- **备用/降级规则**：先查 `drl.py gateway output_guard_plan --adapter ... --hooks ...`（可加 `--can-block-final/--can-force-final-tool/--can-proxy-output/--can-ui-sanitize/--can-post-scan`）；若 P0 不可用→尝试 P1→P2→P3→P4。只有 P0 可用时 final channel 为 `host-enforced`；P1/P2 为 `gateway-enforced`；只有 P3/P4 或全不可用时为 `advisory/unattested_draft`。P0 可用但被绕过/输出未走 submit_final/proxy 时，不能声称 host-enforced；不同 channel 可不同级（例如 present/文件写入 may host-enforced，final message only advisory/post-scan）。
- **禁止性约束**：不得把 P3 UI sanitize 或 P4 post-scan 当 accepted；不得把“写了这个规则”当 enforced；不得在 advisory 状态下提供未封签最终报告链接/完整报告链接；若已发出违规文本且宿主无法撤回，必须明确披露 `enforcement_level=advisory, delivery_status=unattested_draft` 并尽力后续纠正/撤回；有 P1/P2 时未通过 `submit_final`/proxy 的 free-form final answer 不计 accepted。
- **与既有规则关系**：`present` guard / unmanaged root report write guard 只覆盖 method/artifact channels；RFC-0013 管 final answer channel。未取得 sealed manifest 前，`submit_final` 必须拒绝 accepted；有效 sealed 后仍发现未封签链接则拒绝并返回 errors，要求重写或 sanitize。watermark/provenance/proof-carrying 只能作 assurance 证据，不可替代 P0–P2 enforcement。

### RFC-0008 lifecycle（gateway 内部引擎/诊断入口，2026-12-29）
- 文件型案卷的 portable 入口是 RFC-0011 `python scripts/drl.py gateway ...`；gateway 内部调用 lifecycle 引擎。`python scripts/drl.py lifecycle ...` 只作 gateway 本地引擎/诊断入口，不是绕过 gateway 的第二入口；不再靠逐条记忆 closure3–7 或手写 must 清单；状态机 fail-closed：缺任一事件/产物即阻止后续 transition，无 legacy 跳过。
- 顺序：`lifecycle prompt-issue --round R1 --article ... --reviewer-id ... --prompt-file ...` 发放 prompt（记录 article SHA/prompt SHA）→ reviewer 写 canonical audit JSON → `lifecycle reviewer-event --round R1 --audit ... --session-id <SESSION_ID>` 记 append-only `receipts/lifecycle-events.jsonl`（记录原始 delivery_sha）→ `lifecycle reread --round R2 --receipt receipts/reread-r2.json`。
- 每轮重复；final pass 后必须 apply/close findings（open>0 报 `FINAL_PASS_WITH_OPEN_FINDINGS`）；缺 R+1 reread 报 `REREAD_AFTER_AUDIT_MISSING`。
- `lifecycle verify --task-dir TASK` 必须 ok；任何 lead 修改 audit 后与 event delivery_sha 不符报 `AUDIT_MUTATED:Rn` 并冻结。
- 文件型案卷的最终交付只允许 `lifecycle seal --task-dir TASK --final-md ...` 生成 `deliverables/lifecycle-manifest.json`；present 前必须 `lifecycle verify-path --task-dir TASK --path FILE` 返回 ok。未封签/错 SHA 的 deliverable 只能是 draft/legacy_invalid，不得称完成/通过。
- 旧 `closure`/`closure3–7` 仅是诊断别名，不是新 case 的合法旁路；若 lifecycle verify 未 ok，不得 present、不得写“独立终审通过”。

### Word 最终交付（3.3.0；正式交付必须是 Markdown + 精排 DOCX）

- **最终交付成对给：`.md` 是内容源，`.docx` 是编辑级精排交付，两者都要给用户。** 只给 Markdown 链接、或把 `pandoc`/纯文本转 Word 冒充精排，均不算完成本交付规范。PDF 预览在 `--render auto` 能用 LibreOffice/Word COM 时作为校对附件同时产出，属于派生预览；用户要求的必需成品是 md + docx。
- 受控案卷由 `publish` 调用同一导出器，输出 `deliverables/<ticket_id>/report.{md,docx,export.json}`。以下独立排版命令不签发工作台交付凭据：`drl.py export-docx --task TASK --article manuscript/drafts/vNNNN/article.md --state research-state.json --out deliverables/DRL-<短标题>-精排版-v<版本>.docx`（可加 `--render auto|none`、`--metadata-json`、`--takeaway`）。实现为 `scripts/tools/research_docx_export.py`，主题令牌在 `assets/docx-theme.json`；不得在导出器里改结论、删注、改数字或直接改原稿/result。
- 主题基线 `drl-editorial`：海军蓝 `#1F3864` + 砖红 `#C0504D`，正文思源宋体 10.5pt/行距1.60、首行缩进2字符；封面→一页读懂→真实页码目录→正文→参考文献→可选附录。固定顺序与验收细表见 `references/word-delivery.md`；题名/副标题/一句话结论/三层判断等编辑元数据放 `state.delivery`（`takeaway`、`judgment_layers`、`verdict`）或 `--metadata-json`/`--takeaway`，缺省必须留空/标未提供，不瞎编。
- 导出必须读 `.export.json`：`ok=true`、`parity.within_1pct=true`、无 dangling/unused citations、无 raw markdown residue、core properties/主题色/表格/字体/超链接检查通过。`--render auto` 时 `toc.status=verified_pdf_two_pass` 且每章真实页码写 `*.toc_pages.json`，Word/LibreOffice 打不开或 TOC 未核验不得声称完成精排；无渲染器时 docx 仍可导出但必须披露 `toc.status=unverified_no_paginator`，不可伪造页码。
- 归档与交付：导出在 `deliverables/` 生成 `DRL-…-精排版-v….docx`、同名 `.md`（原稿字节副本，不改原文）、`.export.json`；有 PDF 时同存并在最终答复注明页数。最终答复/交付卡同时列 Markdown 源与 DOCX 精排（可选 PDF 预览），并按当前 gateway/seal 规则如实标注 delivery_status；导出成功不等于研究或 canonical audit 通过。
- 自动验收：`pytest tests/test_research_docx_export.py -q`；真实全稿渲染烟测同时检查 Word 能打开、PDF页数、目录页码、文档正文无 `[n][Sxxx]` 双编号残留、引文/参考对应、汉字 parity。任何失败退出码1，修导出器，不通过删改源稿规避。

### 第 0 步：每轮开工前先回读 SKILL.md（硬闸门，R0 / R+N / 红队后 R+1 全部适用）

- **每轮第一次动作不是搜索/抓取/派红队，而是重新读取本文件 `SKILL.md` 的「每轮执行流程与分支处置」+「重点情况：豆瓣 IP 风控」；需要细表时再读 `docs/adapter-audit/ROLES.md` 和 `RUNTIME_CRAWLER_GUIDE.md`。**
- 不得只凭上一轮记忆、压缩摘要或旧对话继续。轮次记录/ledger/回复开头必须写：`SKILL_REREAD=true`、`SKILL.md` 当前 git HEAD（或 SHA-256）、`round=R0/R1/R+N`、`tool_plan`（本轮平台适配器/通用梯子/失败分支）。
- 未完成回读与 `tool_plan`，不得调用 `web_search`、抓取工具、平台适配器、派红队或修改稿件。
- 红队返回后的 **R+1** 第一步同样是回读 SKILL.md/ROLES，然后把每条 red-team finding（包括模糊处）映射到具体工具与原始来源重新调查；**只改措辞不算完成 R+1**。

### RFC-0001–0004 可靠性/closure 闸门（2026-12-29 更新）

下列文件操作命令适用于旧文件型案卷；受控工作台由 gateway 记录审稿与版本，按 RFC-0016 的角色和操作执行。以下闸门以工具回执为准，不再接受回复中的口头声明（详见 `docs/adapter-audit/skill-reliability-v1.md`、`docs/adapter-audit/redteam-audit-v2.schema.json`；RFC-0002/3/4 规则）：

- **回读**：每轮首个检索/抓取/子 Agent 调用之前必须 `python scripts/drl.py gate reread --round R+N --out receipts/reread-rN.json`；只写 `SKILL_REREAD=true` 不算回读；`gate reread-check` 验 hash/章节/stale。
- **红队**：用 `python scripts/drl.py gate redteam prompt ...` 生成最小盲审 prompt（禁止上一轮 finding、修复清单、诱导性“是否”、促结案语）；`python scripts/drl.py redteam check <audit.json> --task-dir <case>`；新研究必须 `redteam-audit-v2`，检查 canonical schema、hash、composite、open logical gaps 与 findings-ledger hash。
- **独立性**：`review_context` 必填 `reviewer_id` / `subagent_session_id` / `independent` / `blind` / `prior_audit_access` / `reviewer_continuation_of` / `prompt_sha256`；读过 `red-team-audit-r*.json`、旧 findings 或旧稿 diff 的 reviewer 不得标 `independent=true` 或 `blind=true`；同一 reviewer 的 `send_message` 续审必须标 `independent=false, blind=false, reviewer_continuation_of=<前轮>`，禁止把 self-recheck 写成“全新独立终审”。
- **fresh_refetch**：`fresh_native_refetch_performed=true` 必须有 `fresh_refetch.sources_refetched[]`，每项至少 url/http_status/sha256/bytes/retrieved_at，且 sha256 必须是实际 HTTP 响应字节（或原样归档响应文件）的 hash；禁止用旧本地 store/research-state hash 冒充 fresh response；不同 URL 共用同一 hash 失败；`live_recheck_limited=true` 与 `scope=partial` 必须进入最终报告。
- **findings/R+1**：`gate findings init/apply-audit/check` 维护 `findings-ledger.json`；所有 R1–Rn audits 必须 apply。`findings close` 必须带 `--confirmation-audit <audit.json>` 与逐 finding `resolves`/rationale/final_locator；禁止 `--auditor-confirmed` bool（会报 `AUDITOR_CONFIRMATION_BOOL_FORBIDDEN`），禁止裸 `"confirmed"` 批量关闭，禁止无逐 finding evidence 的 blanket closure。
- **closure 交付**：`gate closure-attest --task-dir TASK --audit FINAL --out closure-attestation.json`、`gate closure-check --task-dir TASK --attestation ...`、`gate status-gen --task-dir TASK --out status.json [--grounding ...] [--attestation ...]`、`gate status-check`、`gate closure-delivery --task-dir TASK --audit ... --attestation ... --grounding ... --result ... --grade bounded|full`；closure-attest/check/closure-delivery 任一失败不得报 pass。
- **RFC-0003 closure validator**：`drl.py closure independence|reread-timing|grounding|state|evidence|manifest-build|manifest-check|report-check|closure-delivery ...`；final grounding 必须绑定 final manuscript SHA；state 必须 settled（delivery 非 draft/researching）、sources 有 local_path/sha256/access/content、claims 有 quote/evidence；`quote-check` 空集（quotes_checked=0）必须失败 `NO_QUOTES_CHECKED`。
- **RFC-0004 closure validator**：`drl.py closure4 packet|resolves|closure-receipts|fresh-refetch|claim-quotes|plan|proofreading|pack-coverage|closure-delivery ...`；packet 必须有 revision/manuscript_sha256/research_state_sha256/generated_at；R1–R12 packet 不得覆盖旧版本；closure receipt 必须是 final audit 或 canonical confirmation_audit；plan-history 必须含最终 revision；proofreading notes 与 known_limitations 不得矛盾；full closure pack 必须含 R1–Rn audits、closure-attestation、proofreading、plan、grounding、result、findings-ledger、final article。
- **RFC-0005 审稿不可篡改/final independence**：`red-team-audit-rN.json` 一旦 reviewer 子 Agent 交付即不可变；主代理禁止 write/edit/pwsh 改其 `composite_sha256`、`roles_sha256`、`fresh_refetch`、verdict/findings 或 closure hash 后重签。schema 不合规必须退回 reviewer 重出 audit（保留旧版）或新开轮次；不得由主代理补字段。只有 fresh `independent=true, blind=true, prior_audit_access=false, reviewer_continuation_of=null` 的 pass 可称“独立红队终审”；同一 reviewer 的 send_message continuation 必须标 continuation/self_recheck。`review_context.subagent_session_id` 必须使用独立审稿会话的真实稳定 ID，不得编造 `redteam-rN`；spawn 前校验 `roles_sha256 == docs/adapter-audit/ROLES.md`。用 `drl.py closure5 strict-audit|handoff|verify-handoff|check-all|final-independence|grounding-binding|references|pack-closure ...`；`handoff` 记录 reviewer 原始 delivery_sha，后续任何改动报 `AUDIT_MUTATED_AFTER_DELIVERY`。最终报告必须披露 `reviewer_instances` vs `audit_rounds`、continuation 轮次、final_pass_independent、lead_modified_audit、live_recheck_limited、grounding 绑定、quality_status、稿内 references 实际条数与 orphan sources。
- **RFC-0006 canonical red-team prompt/audit**：红队必须由 `gate redteam prompt ... --schema docs/adapter-audit/redteam-audit-v2.schema.json --output red-team-audit-rN.json` 生成 prompt；禁止手写“只返回审查意见/不要修改文件/逐条简短回复”式自由文本 prompt。reviewer 只能读主稿/receipts，但**必须写** `red-team-audit-rN.json` canonical JSON；聊天文本意见不能替代 audit。每次红队返回后必须 `gate reread --round R{N+1}` 写 `receipts/reread-r{N+1}.json`，缺 R+1 reread 禁止改稿/再派/交付。红队 pass 后主稿 SHA 有任何变化，旧 pass 立即失效，必须 fresh reviewer 复审最终 SHA；主代理不得在续审回复后自行 edit 并 present。交付前必须过 `drl.py closure6 delivery-preflight`（managed manuscript/result/plan/grounding/findings-ledger/closure-attestation/status/evidence-pack 齐全；无 red-team-audit JSON 不得交付）。最终报告披露 audit_rounds、reviewer_instances、continuation_rounds、post_review_edits、managed_manuscript_ready、grounding_bound、closure_ok；没有 audit JSON 时只能写 `audit_status=not_run/legacy_invalid`，不得称“独立红队多轮复核”。
- **角色/fresh/quota**：主 Agent 持有 DRL + 红队派单；研究 worker 不可派红队；旧流程诊断可用 `drl.py start --fresh --as-of YYYY-MM-DD`，新案卷用受控工作台 `task_open`；子 Agent 状态用 `gate agent start/finish/status`，failed/quota 先核对 running 状态，禁止重复派单。
- **ledger/时间**：`gate ledger-check --task-dir <case>` 检查 as_of/retrieved_at/mtime、索引 tier 和 generic claim 警告；最终 state 必须有 actions/open_gaps/questions（或有理由的空值声明）、sources local binding、claims quote，且 history 含最终快照。
- **grounding/交付**：`gate grounding-delivery --grade full|bounded|partial`、`gate manuscript-delivery --result ... --grade ...`、`gate exemptions-check --task-dir ...`；strict_pass=false、snippet>0 或 target_met=false 不得写 full；`--apply-exemptions` 必须带 `--exemptions-manifest`；最终报告必须披露 `red_team_independence`、`live_recheck_limited`、`fresh_refetch.scope`、`grounding_hard_pass`、`grounding_strict_pass`、`quality_status`、`delivery_grade` 与 open editorial。
- **版本/plan/proofreading**：`research_manuscript.py --dir manuscript revise <section> --file ... --assemble` 追加 `vNNNN`；禁止 `rmtree(manuscript)`/重新 init 覆盖历史；`result.plan_sha256` 必须等于当前 plan.json SHA，plan-history 必含最终 revision，assemble receipt 必须绑定 proofreading/ledger/audit；禁止直接重写 plan.json 绕过 manuscript commit。

### 第一步：进入方式
- **DRL**：先加载 skill；再按下方“开工闸门”问用户选模式，未选定前不检索/抓取/写结论。DRL 内置完整 AWR 获取层，并额外提供研究、审计、计算与写作。
- **AWR**：只做平台获取层；只需取数用 AWR，取数后要研究/核验/成稿转 DRL。
- **先判断任务**：平台专用取数 / 通用静态网页 / JS 渲染页 / 登录或写操作 / 文档视频 / 搜索索引。

### 第二步：检索与取数顺序
1. **检索并发**：通用 `web_search` 与平台专用适配器/AWR `find/route/get/search` 同时做、互补去重；不得全程只用通用搜索，也不得写成严格串行。
2. **平台已知先用专用**：`scripts/adapters/<平台>/` 或 AWR 路由；不要用通用爬虫/搜索摘要冒充平台原生结果。
3. **通用网页按成本升级**：平台适配器 → 公开 HTTP/正文解析（`fetch_shim`/`fetch_fallback`/`extract`/`mdream`）→ TLS 指纹（`scraptool`/`curl_impersonate`/`scrapling --mode fast`）→ 无头 JS（`browser_render`/`crawl4ai`）→ 隐身浏览器（`cloakbrowser`/`scrapling js|stealth`）→ 结构化批量（`scrapy`/`crawlee`）。
4. **搜索兜底**：原生搜索优先；360 公共索引为空时，`research_xhs_search.py`/`research_douyin_search.py`/`research_zhihu_search.py`/`research_so360_ecommerce.py` 自动走共享 Yahoo helper，保留 `via/source=yahoo_public_index`，不冒充原生搜索。
5. **视频取证**：候选视频必须尽可能下载到隔离目录，再做逐帧画面 + 独立音轨转写 + 字幕/评论交叉核验；只读标题/封面/评论不算看完（详见下文“视频平台取证”）。

### 第三步：按现象分支处置
| 现象 | 先做什么 | 不要做什么 |
|---|---|---|
| 200 但正文空 / JS 壳 | 先 `browser_render --check`，再 `browser_render`/`crawl4ai` | 不要一上来用 CloakBrowser；不要只看 HTTP 200 判成功 |
| 403/412 / TLS 或 HTTP2 指纹 | 先平台专用接口/通道；再 `scraptool`、`curl_impersonate`、`scrapling --mode fast` | 不要连续重试、只换 UA、直接开隐身浏览器 |
| 登录墙 / CAPTCHA / 付费墙 | 停止；记录 `boundary/need_login` 回执；有授权会话才走授权通道 | 不要绕过验证码/付费墙；不要写成“0 条评论” |
| 0 评论 / 空列表 | 查 `total_hint/has_more/complete/stop_reason/via`；换有公开数据的样本（如抖音用有评论视频） | 不要因单样本零结果判死适配器 |
| 搜索结果少 / 为空 | 看是否走了 360→Yahoo/索引 fallback；保留 `source/via`；必要时换关键词/平台原生搜索 | 不要把第三方索引/推荐流当平台全量 |
| 写操作 / 本地改状态 | 复制到隔离目录、备份、算前后 hash/ledger、再验证写入 | 不要直接改唯一源；不要无回执写入 |
| AWR 找不到某能力 | 查 `CAPABILITY_MATRIX.md`；以当前两仓能力登记为准，DRL 专用工具不在 AWR | 不要把“AWR 没有”当成整套实现不存在 |
| 研究初稿/结论是否可信 | **DRL：先写完整长文 → 独立红队通读全文 → 对每个 BLOCKER/MODERATE/MINOR_EVIDENCE/EDITORIAL 及“模糊/论证不清”点开启新一轮 R+1 实质调查（回源、补原件、复算、反证）→ 重写 → 再开新一轮红队；直到 canonical `verdict=pass`、blocking findings 全部关闭、closure/status/closure-delivery 全部 ok，且 open EDITORIAL/限制已披露才可交付** | **只改措辞、缩句、删 findings 视为未修复**；不要拿旧 `pass`、packet、摘要或自评代替红队；无红队可用/待补证写 `red_team_pending`/`blocked` |
| **豆瓣小组 403 `need_permission` / 登录跳转** | **先验出口 IP**：curl 200 且 JSON 有 `title/content` 才跑；否则切手机热点/住宅宽带/干净代理；干净 IP 仍 403 再考虑授权会话 | **不要连续重试、不要当空结果、不要用机房/VPS/免费代理或只换 UA/CloakBrowser** |

### 重点情况：豆瓣 IP 风控（小组话题/评论）
- 豆瓣小组接口对出口 IP 很敏感。机房/VPN 出口 `154.64.226.183` 实测 `www` HTML → `403 sec.douban.com`，rexxar `/group/topic/...` 与 `/comments` → `403 need_permission`；但同出口签名 Frodo `/api/v2/book/1084336` 仍 200，说明是小组接口/出口风控。切到手机热点 `223.104.87.46` 后同一 `research_douban_group_topic.py`：**`status=ok, topics_returned=1, replies_returned=67, via=mobile_rexxar_api`**。外部 `gooliu/douban-mini`、RSSHub #24327 也记录 `need_permission` 与干净 IP 可读、随后 IP 被封的情况。
- 脚本行为：`research_douban_group_topic.py` 先 HTML，失败自动走 rexxar v2；`research_douban_comment_replies.py`/`research_douban_rexxar_tree.py` 同属 rexxar。当前豆瓣适配器为匿名读取，**不读取 Cookie/Token**；需要登录态须另配授权会话。
- 验证当前出口：
```powershell
curl.exe -sS -m 20 -A "Mozilla/5.0" -H "Referer: https://m.douban.com/" -w "`nHTTP:%{http_code}`n" "https://m.douban.com/rexxar/api/v2/group/topic/506062472"
```
  返回 `HTTP:200` 且有 `title/content` 才运行；403 就停止重试，换住宅/热点/干净代理（`--proxy http://HOST:PORT`，只接受无认证 host:port），或等风控解除；批次间留间隔，不批量高速刷（RSSHub 实测连续 60 篇后 IP 被封）。

### 第四步：证据与交付
- `status=ok`/exit 0/health ok **不等于全量或目标成功**；先看 `items/comments_returned`、`total_hint`、`has_more`、`complete/stop_reason`、`via/attempts`。
- `CLI_HELP/COMPILE/IMPORT/OFFLINE_TEST` 不等于 LIVE；把失败、边界、降级与时间写进回执，不把 403/空样本写成 0 条或“已看完”。
- **DRL 红队闭环（不可跳，必须实质调查）**：证据充分 → 先写完整长文 → 交独立红队通读全文 → **红队返回后，每个 BLOCKER/MODERATE/MINOR_EVIDENCE/EDITORIAL 以及任何“表述模糊/论证不清/证据薄弱”之处，都必须开启新一轮 R+1 调查**：回源、补原件、查存档/API、复算、反向检索或找相反来源，新增/修订回执与证据卡，再重写长文、派新一轮红队。**只改措辞、缩句、换软词或删 findings = 未修复**；质疑不成立也要给证据性反证；找不到新证据就保留缺口并标 `red_team_pending`/`blocked`。直到 canonical `verdict=pass`、blocking findings 全部关闭、closure/status/closure-delivery 全部 ok，且 open EDITORIAL/限制已披露才可交付；新原件或中心级反例使旧 `pass` 立即失效。详见下方“红队闭环闸门”。
- 交付前查：证据是否来自源平台？是否有原始回执/哈希/命令？结论是否只引用实际读过/看过/听过的内容？写操作是否在隔离副本验证？
- 文档导航：[ROLES.md](docs/adapter-audit/ROLES.md) · [RUNTIME_CRAWLER_GUIDE.md](docs/adapter-audit/RUNTIME_CRAWLER_GUIDE.md) · [PLATFORM_LIVE_MATRIX.md](docs/adapter-audit/PLATFORM_LIVE_MATRIX.md) · [CAPABILITY_MATRIX.md](docs/adapter-audit/CAPABILITY_MATRIX.md) · [ANTI_MISTAKES.md](docs/adapter-audit/ANTI_MISTAKES.md) · [CATALOG.md](docs/adapter-audit/CATALOG.md) · [VERIFICATION_GAPS.md](docs/adapter-audit/VERIFICATION_GAPS.md)；逐脚本细节在 `docs/adapter-audit/groups/`。

## 🚦 工具调度硬闸门：通用搜索 ∥ 平台专用搜索并发；反爬按“平台适配器 → 通用反爬工具”升级（DRL 强制）

> **用户已选模式后，不是“先用 AWR 还是先用通用搜索”的二选一，也不是串行替代。** 正确做法分两层：**①检索阶段并发**——通用网页搜索与各目标平台的专用搜索同时发出、互补去重，既拿广度也拿平台原生正文/评论/字幕；**②遇到反爬/风控**——先按当前平台找该平台的专用适配器/原生通道，确实解决不了，再升级到 Scrapling、CloakBrowser 等通用反爬/渲染工具。两个常见失败：全程只用通用搜索，拿摘要当原生证据；或机械“先 AWR 后搜索”，把本来该并行的广度搜索降成失败后才想的兜底。
>
> **命令路径约定**：下文 `python awr.py …` 均在 DRL 技能根目录（含 `awr.py` 的本目录）执行；若当前工作目录不同，用 `python <本技能目录>/awr.py …` 或已安装的 `agent-wholly-reach …`，不要因相对路径报错就放弃适配器。

### 1. 检索阶段：通用搜索与平台专用搜索必须同时并发

| 你要找什么 | 并发渠道 A：通用网页搜索 | 并发渠道 B：平台专用搜索/适配器（AWR） |
|---|---|---|
| 任意已给 URL（B站/YouTube/知乎/贴吧/小红书/微信/微博/抖音/豆瓣/Reddit/X/GitHub…） | 宿主 `web_search` 或 `drl.py websearch` 搜标题/引文/外部报道，拿旁证与更多入口 | `python awr.py resolve <URL>` 定平台，再 `awr get/read <URL> --full --save out.json` 取原生正文/评论/字幕 |
| 明确平台＋要搜内容/评论/主页/视频 | 通用搜索找该主题的外部讨论、引用、存档线索 | 先 `awr route --platform <平台> --need <comments|profile|video|...>` 看该平台适配器/访问阶梯，再 `awr find`/专用 adapter/`analyze`/`comments` |
| 跨平台关键词/热点 | 多组关键词、多语言同时搜，覆盖新闻/百科/公众号/论坛长尾 | `awr find "关键词" --platforms bilibili,zhihu,weibo,xiaohongshu,douyin,tieba,youtube,reddit,x,github --format json --save hits.json` 并行命中各平台搜索适配器 |
| 评论区定量/找最早评论 | 搜该话题的二手总结/引用（仅作交叉线索） | `awr analyze <URL|comments.jsonl> --out out`，或 B站WBI/贴吧aiotieba/Nico/YouTube等专用 adapter+原始API |
| 学术/财报/新闻/GitHub/引文 | 通用搜索找综述、新闻或官方链接 | `awr search ...` / `awr run <路线> ...`（sec_filings、citation_snowball、gdelt_global_news、github_archaeology 等）并行取原始库 |
| 原站已删/老网页 | 搜转载、镜像、帖子引用、快照线索 | `awr history <URL>` / `awr get <URL>` 内置 Wayback 链，或 `drl.py detective wayback ...` 追多快照 |
| 只有账号/主页/feed | 搜同名账号、搬运与提及 | AWR `get`、平台专用 adapter、`feed`/`whois`/`domain` 等先取原生简介/投稿/评论 |

- **并发执行**：同一轮里同时发出通用搜索与平台专用搜索（多次工具调用并行 / 单命令多平台 `awr find` / 必要时并行子任务），不要等一边返回再决定另一边。结果合并去重、互相校准。
- **证据仍要回原生正文**：通用搜索结果可以是发现入口与交叉旁证，但平台原生事实（B站作者动态、贴吧楼层、Niconico评论、YouTube字幕等）必须由 AWR/平台 adapter 取回原始记录并落盘；只有搜索摘要没有原生回执，不算原生已核。
- **记录渠道覆盖**：证据卡/报告写明 `search_channels`：哪些来自 `web_search`，哪些来自 `awr find`/平台 adapter；某平台明显可达却完全没有专用搜索尝试，属覆盖缺陷（核心依赖时红队开 finding）。

### AWR `find` 跨平台发现：默认全平台（2026-12-27）

- `awr.py find <query>` 默认等价于 `--platforms all`，覆盖 `available_platforms()` 的 **全部 36 个注册平台**；`auto/all/matrix` 不再只跑旧的 5 个默认或 11 个 builtin/http。
- **26 个原生分支**（21 个既有 + 新增 `amap`/`youtube`/`x`/`tiktok`/`xueqiu`；`tmall` 为 taobao 别名）走平台专用/公开接口：`amap`→POI 搜索、`youtube`→yt-dlp search、`x`→anonTweet search、`tiktok`→TikTok CLI（缺 binary/walled 则降级）、`xueqiu`→股票搜索；其余既有分支见 `cli._FIND_BUILTIN`/`_FIND_HTTP_SEARCH`。
- **10 个 reader-only 平台**（`boss,ctrip,douban,facebook,fliggy,kuaishou,linkedin,mafengwo,qq_channel,tumblr`）没有原生匿名关键词接口：先用 reader/DDG，再用 **Yahoo public index**、再用 **Bing public index** 做 `site:` 限定检索；`adapter=false, reader_only=true, fallback_used=yahoo_public_index|bing_public_index`，不冒充原生搜索。
- 任一平台无命中且公共索引 200 无结果 → `status=empty, stop_reason=EMPTY`；原生硬错误（如 `PROVIDER_WALL`）保留；不再静默 `ADAPTER_MISSING`。
- `platforms_summary[].adapter` 只在有原生 find 分支时为 true；`fallback_used` 仅在 reader/Yahoo/Bing 实际命中时填；每个平台都有一条 summary，不得把某平台漏掉。
- 实测 `find "静音键盘" --platforms all`：36/36 平台均进入 summary；Yahoo/Bing 兜底可返回 `ctrip/boss/douban/facebook/fliggy/kuaishou/linkedin/mafengwo/tumblr` 等站点结果；`tiktok` 原生 walled 后会继续公共索引兜底。

### 2. 遇到反爬/风控：先平台专用，后通用反爬（分层升级）

**不要一撞墙就直接上通用反爬，也不要撞墙就放弃平台回退到只搜摘要。** 顺序是：

1. **Tier 1｜平台专用适配器/原生通道（首选）**：先看该平台有没有专用适配器、匿名/API/会话/客户端桥路径。
   - 先跑 `python awr.py resolve <URL>`、`awr route --platform <平台> --need <comments|profile|video|...>`、`awr boundaries`、`awr walls`；AWR `get` 会走平台适配器及内置传输链（直连→页内JSON→镜像→Wayback→CORS→缓存等）。
   - 例：B站评论走WBI/评论 adapter（`bilibili_wbi`、`research_bilibili_comments.py` 等）、贴吧走 `research_tieba_aiotieba.py` / aiotieba、Niconico走原始评论API、YouTube走字幕/评论适配器；平台明确时直接用其 adapter，不要拿通用浏览器硬爬。
   - 记录 `access_mode`（`anonymous` / `official_api` / `authorized_session` / `user_client_bridge` / `licensed_service`）与失败边界码（`WALL_CAPTCHA`、`WALL_SECURITY_CHECK`、`WALL_JS_SHELL`、`LOGIN_REQUIRED`、`RATE_LIMITED`、`UNREACHABLE_*` 等，按 `awr.py contract` 读真实字段）。
2. **Tier 2｜通用反爬/渲染工具（平台适配器确实无解才升级）**：仅当 Tier 1 无适配器、或专用适配器/原生通道尝试后仍被反爬拦住，才按需升级以下通用工具（较重、较慢；仅在随包 runtime 已解包就绪时使用，例如 CloakBrowser 由 `research_agent_reach_setup.py` 从 skill 自带 wheelhouse/浏览器归档离线安装；看输出 title/正文是否真内容，不信 exit=0/status=ok）：
   - **Scrapling**（TLS指纹/ stealth / Cloudflare Turnstile）：
     `python scripts/runtime/research_scrapling.py --url "<URL>" --output-dir out --mode stealth --solve-cloudflare --impersonate chrome --timeout 180`
     （静态可用 `--mode fast`；JS页 `--mode js`；stealth需已装 scrapling venv）
   - **CloakBrowser**（隐身 Chromium，过机器人检测，最强浏览器档）：
     `python scripts/runtime/research_cloakbrowser.py --url "<URL>" --output-dir out --wait-ms 30000 --timeout 150`
     （等足约30s再看 title/正文；MidiShow 实测需等待）
   - 其它通用渲染/反爬同级工具：`research_crawl4ai.py`（需要CDP模式）、`research_cloakbrowser.py` 的手工/行为层等；按目标站点适配选择。
3. **Tier 3｜替代取证/边界**：Wayback/其它存档镜像、换平台账号、官方API、用户授权会话；仍拿不到就记录失败回执与边界，不循环重试、不把匿名层说成覆盖登录层。公开只读内容优先；不伪造登录。

- **反爬升级记录**：`platform` → `platform_adapter_attempt`（命令/route/receipt）→ `generic_antibot_tier`（scrapling/cloakbrowser/...）→ `status/body_verified` → `fallback_reason`。
- **顺序纪律**：可用平台适配器未查/未试就直接上通用反爬，或平台适配器已能读却仍用通用浏览器硬爬，都是工具选择缺陷；反之，平台适配器全部失败还不上通用反爬/替代存档而只拿搜索摘要交差，也是取证降级。
- **禁止“搜到摘要就结案”**：某平台原生事实的证据卡只有 `web_search` 摘要、无 AWR/专用 adapter 回执且无失败理由，属来源层级缺陷；红队必开 finding。

### 3. 最小执行顺序（每轮照抄）
1. 已选模式 → 写出目标来源平台清单（原生平台/账号/原站/领域库）。
2. **同时并发**：通用搜索（`web_search` 多查询）＋平台专用搜索（`awr resolve/route/find`、`awr search/run`、专用 adapter）。
3. 对已给/新发现 URL：`awr get/read --full --save` 取原生正文、评论、字幕；存回执。
4. 遇到反爬：查 `awr route/boundaries/walls` → 先平台专用 adapter/原生通道；仍失败才升级 Scrapling/CloakBrowser 等通用反爬，再失败走 Wayback/换源并记边界。
5. 证据卡写明渠道：`search_channels`（通用 vs 平台专用）、`adapter_or_command`、`access_mode`、`antibot_tier`、`fallback_reason`；红队按此反查。

## 视频平台取证：候选视频必须尽可能下载 + 逐帧画面 + 独立音轨转写（DRL/AWR 同一硬规则）

> 适用于 **B站、YouTube、抖音、快手、TikTok、Instagram Reel/视频帖、X 视频、微信视频号、微博视频、Tumblr 等一切视频平台**，以及本地视频/录屏/转载/合集。**候选视频不能只停留在标题、封面、简介、评论、字幕或平台摘要：必须尽可能把可访问的原视频/音频实际下载到隔离目录（记录 URL、大小、SHA-256、分辨率/时长/编码），再做画面 + 音轨 + 元数据 + 字幕/评论交叉核验。** 只拿到标题、简介、字幕、评论、ASR 文本或几张代表帧，都不算读完视频；音乐/无旁白/纯字幕视频也要抽帧细看并检查音轨静音/环境声/音乐。

1. **候选筛选与下载（先下载，再判断）**：从搜索/列表/评论/推荐/合集/账号时间线发现的候选视频，先保存候选 manifest（平台、URL/ID、标题、作者、时长、封面、发现来源/时间）；对**所有进入最终候选、拟引用或拟以“同源/排除”为由处理的公开视频，尽可能实际下载本体**，不要只看标题/封面/评论就排除或下结论。下载优先用随包 `research_video_ytdlp.py --mode video ...` 或 `research_media_full_read.py --url ... --output-dir ...`（具体参数按脚本 `--help`；支持有界大小/时长/本地文件）；保留原文件/哈希/大小/时长/分辨率/编码。优先原清晰度；受大小/地区/登录/DRM 限制时记录降级/缺口，**下载失败必须有回执**（URL/ID、平台、错误、尝试过的工具/通道、是否找到镜像/复用本地文件/录屏）；不能悄悄用搜索摘要/评论替代视频本体，也不能把“未下载”写成“已看完”。
2. **先保存元数据与可得字幕**：`python awr.py get "<视频URL>" --format json --full --save meta.json`（或平台专用适配器）记下平台/ID/作者/标题/发布时间/时长/字幕状态；这些只是索引，不替代原画面与原声。
3. **画面通道（逐帧截图细看）**：下载公开视频后，用 `ffmpeg` 抽取每个时间点的原始截图（常规至少 **1 fps**；字幕切换、道具、手部动作、快速剪辑、疑点区间用 **2–5 fps 或逐帧**），保留 `frames/<timestamp>_<index>.jpg` 与帧号；先看 contact sheet 定位事件，再用宿主看图工具逐张读原帧。**禁止只看封面/少量代表帧/OCR 文本**；OCR、自动字幕只是辅助，需与实际画面核对。
4. **音频通道（独立转写）**：从同一视频提取音轨（如 `ffmpeg -i video -vn -ac 1 -ar 16000 audio.wav`），用 ASR 生成带时间码的逐字稿；关键台词、专名、数字、年份用更高精度模型、人耳或原始字幕复核。`faster-whisper tiny` 只作初稿；无旁白也要确认静音/音乐/音效情况。
5. **对齐与留证**：每条重要发现写成 `时间码/帧文件名 + 画面实际所见 + 口播/音轨转写 + 两者是否一致 + 置信度`。口播与字幕冲突、广告/植入、二创错配、删帧/拼接都要记录。禁止只凭转写写“视频讲了什么”，也禁止只凭截图猜声音和语境。
6. **推荐工具链**：`scripts/runtime/research_media_full_read.py` 可做下载（有界）/抽帧/联系表/音轨草稿；`research_video_ytdlp.py` 可按需下载/搜索/读取元数据；默认代表帧不够时，必须用 `ffmpeg` 加密抽帧并**逐张人工看图**，同时独立转写音轨。不要用 OCR 结果冒充“看过画面”。
7. **入库与覆盖记录**：把候选 manifest、原视频/哈希、帧图路径、音频转写文件、时间码对照表、下载失败/降级回执写入案卷/报告；写清“候选 N 个 / 实际下载 M 个 / 未下载原因”；结论只引实际逐帧看过、实际听过/转写核对过的片段。

## 源平台优先原则（Origin-Platform First，DRL强制）

> 信息先在自己的原生语言、原生平台、原作者/社团所在社群出现，中文B站/贴吧/知乎/公众号通常是下游翻译、转述或再加工。**调查从源头平台走，不从最顺手的二手搬运站走。**

1. **先判源平台**：日系游戏/同人/亚文化先查作者官网、Vector/发行页、DLSite、Ci-en、Pixiv百科、Niconico、YouTube、2ch/5ch旧档、旧个人BBS、日文博客；英文话题先查YouTube/Reddit/X/官方论坛/原论文；国内政策/行业先查原机构。作品名同时搜原文写法、罗马字、英文名、社团名、作者笔名、商品号。
2. **原生入口先穷尽主要面**：官方/作者自述→原平台发布页→原平台视频简介/字幕/评论/弹幕→作者/参与者账号历史→原生语言论坛；之后才用中文B站、贴吧、百科当“线索索引”。二手平台能证明“中文圈这样传”，不能替代原生平台的一手核查。
3. **不要停在搜索摘要/标题**：Niconico/YouTube等视频是证据时，必须进一步扫完整简介、评论、字幕与口述；关键片段下载视频、抽帧看图+独立音轨转写复核，不能只看标题或一段自动字幕。评论中的“自称朋友/官网BBS留言”是重要线索但仍是线索，必须追原帖/原件。
4. **回译去找源头**：把中文说法翻回日文/英文等原生表达（如“友人”“作者”“亡くなった”“失踪”“掲示板”）在源平台搜索；同时查称呼变体、旧站外链、作者官网的BBS/Guestbook/日志。
5. **分层记账**：证据卡标 `native_primary`（原生一手）/`native_secondary`（原语言二手）/`translation_secondary`（翻译/跨语言转述）；核心结论若只靠下游二手而源平台未做主要检索，不得 high/confirmed。报告必须显示“源平台查了什么、得到什么、哪些镜像只在本地圈流传”。

## 🧰 通用爬虫工具矩阵（DRL/AWR；自包含 7 工具，2026-12-30 清理）


- 调用统一为 `python scripts/runtime/research_<name>.py ... --json`（或 `python awr.py run <name> ...`），新脚本均有 `--health`（Scrapling 按其实际参数探测）。
- 取舍层次：静态/轻量（extract/mdream）→ HTTP 指纹（scraptool/curl-impersonate）→ HTML 规则框架（autoscraper/scrapy/crawlee）→ JS/隐身浏览器（crawl4ai/Scrapling/CloakBrowser）→ 文档（markitdown）。平台专用适配器始终优先于通用层；不要把所有页面都跑浏览器。
- 详细 commit、许可证、vendor 布局、命令、边界与 `setup_crawler_runtimes.py` 自检见 [references/crawler-toolchain.md](references/crawler-toolchain.md) 与 `vendor/README.md`。AWR 同步同一批适配器与 vendor junction。


## 最终交付长文闸门（DRL强制）：没有成稿就不准叫最终交付；红队审的是整篇长文的证据链

> **最终交付物是一篇可直接交给人阅读的完整长文（final long-form article/report），不是 `red-team-packet-r{N}.json`、审计 JSON、证据卡清单、聊天摘要或几条 bullets。** 没有 managed manuscript 的成稿，不得声称最终交付，也不得叫红队来审 packet。

### 1. 成稿要求（用 `scripts/tools/research_manuscript.py` 管理）
- 初始化/提交章节用 `research_manuscript.py --dir manuscript init/commit ...`，装配用 `assemble`，最后 `check`；最终正文是 `drafts/vNNNN/article.md`（保留 result.json/版本快照）。深度任务默认结构：**开篇/结论先行 + 范围与材料边界 + 方法/证据口径 + 至少3个分析章节 + 竞争假说与反证 + 综合结论/置信度/证伪条件 + 未解与参考文献**；默认规划目标约 3,000 Han 或 1,200 Latin words（用户明确长度优先；短任务也可缩短，但须标明 partial/限制，不得伪装完整证实）。
- **是连贯长文，不是取证日志**：必须围绕用户问题提出中心论点，按背景→证据→推理→反证→结论组织段落；核心判断用自然语言解释“为什么这些证据足以/不足以支持此结论”。内部回执表、抓取日志、审计细节放附录或链接，主文不能被 JSON 术语和逐条维修记录淹没。
- **证据链环环相扣**：每个核心论断有唯一 claim ID；claim → 证据卡/原件哈希/URL+locator → 证据等级 → 推理规则（直接陈述/多源独立/计算/反证排除）→ 竞争解释 → 置信度/证伪条件；章节论点由下一级证据支撑、最终结论由章节论点支撑。不得有悬空核心主张，不得把不在链条上的材料堆进正文；每个高风险数字/日期/主体判断在文中带可定位引用，文末参考文献可跳回原件。
- **主体与口径一致**：按“实体解析/别名桥闸门”区分作品、社团、笔名、账号、现实人；每一段明确谈的是哪个节点；未证明同一性不得用“他/作者”滑动合并。区分 published/updated、文件日期/首发日期、个人/团队、sample/全网。
- **结论先行且可行动**：摘要/结论直接回答用户原问题，分 confirmed / high-confidence / plausible but unverified / refuted / unknown；列出仍未知、为何未知、需要什么证据，以及给读者的准确表述。

### 2. 红队对象：整篇最终长文，而不是 packet 的几句话
- **主审对象是装配后的最终长文（全文从头读到参考文献）+ 必要附录/原件。** `red-team-packet-r{N}.json` 只是定位索引/元数据附件，不能限定审查范围；packet 没列到的段落、隐含前提、章节间推理跳跃、摘要与正文冲突都在必审范围。主稿未成文、只有 memo/outline/数据包 → 红队直接判 `not_ready_for_redteam`（先写长文）。
- 红队模拟**挑剔的领域审稿人/反方专家**：先独立复述全文的核心问题、中心论点、每个章节如何支撑它（论证图），再抓：①论点与证据不匹配/循环论证/幸存者偏差；②关键前提缺失（实体同一性、因果倒置、样本代表、口径漂移）；③反驳与替代解释被漏掉；④摘要/结论超过正文证据；⑤引用漂移/数字方向错；⑥长文结构是否服务读者（是否只是材料堆、重复、断裂、无关日志）。
- 每条 finding 要指到**章节/段落/句子**并解释逻辑断点：为什么这环支撑不了下一环、需要补什么证据或如何改写论证。只抓数字/回执小错而漏掉整篇推理链断裂，视为红队失职；不得用“packet内未列”为漏审辩护。
- 红队 `pass` 只绑定本轮完整长文的路径/revision/SHA-256；输出 `manuscript_audit`（逐章覆盖、论证图、关键桥、open logical gaps）。每轮后主代理要**重写/升级整篇长文**（不仅是改句子/append 日志），再开新红队轮次，直到全文论证链无 open BLOCKER/MODERATE/MINOR_EVIDENCE；open EDITORIAL 要登记并经最终报告披露。最终回复应交付长文文件，不要把审计 JSON 当最终报告。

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

> 红队不是用来问“下一步查什么”的头脑风暴，也不是给初稿做礼貌润色。**只有取证足够、准备对外交付的初稿，才准生成 `red-team-packet-r{N}.json` 并派独立红队。** 红队报告是下一轮调查的输入，不是结案。反例见 [`references/red-team-failure-case.md`](references/red-team-failure-case.md)：`pass` 只代表本轮语料未发现缺陷，不代表真相已证。

### 1. 开红队前：数据充分性闸门（未过闸不准叫红队）
必须全部满足并把回执打包进 packet：
- [ ] **原件已固定**：原始图片/包/网页/API/PDF等已下载或截取，记录 URL、时间、大小、SHA-256/行号或可复核路径；不能只有二手转述或摘要。
- [ ] **主张可溯源**：每条核心主张已绑定来源与证据等级，高风险数字/日期/主体判断有逐句引用；未确认处已写 unknown，不把 medium 写成实锤。
- [ ] **该拿的一手材料已拿**：官方包/原站存档/发行页/原始API/原文/权利要求等能拿到的优先拿；拿不到要有失败回执、访问边界和已试通道，不能把“还没查”当 negative。
- [ ] **竞争假说已展开**：至少列3个互斥假说（含最顺耳的假说能否被反证），写清证伪条件、替代解释（同名/易主/多笔名/版本差异/时间混淆）。
- [ ] **反证已主动找过**：做过独立来源/原始记录/后续更正/撤稿/反例检索；负面的检索范围、条件、命中数写明。
- [ ] **机械质检已跑**：`research_grounding_audit.py` / `research_ledger.py check --delivery --process`（或其等价审计）已运行并留回执；只有真正的现实未知，不是漏查/漏证。
- [ ] **packet完整且盲审隔离**：`red-team-packet-r{N}.json` 含 `revision/manuscript_sha256/research_state_sha256/generated_at`，并含问题、核心主张、高风险句、来源、原始文件路径、需要攻击的关键假设；不塞主代理未经验证的推理。禁止覆盖旧 packet；R1/R2 等历史 packet 丢失时要记 `provenance_lost`，不得同名顶替。
> 任一不满足：继续调查或补回执，不能派红队当免费研究员。若误派，红队可判 `not_ready_for_redteam`，主代理回到取证阶段。

### 2. 红队后的强制循环（只改措辞 = 未修复，不是“改完结案”）
1. **消化本轮审计**：BLOCKER/MODERATE/MINOR_EVIDENCE/EDITORIAL，以及任何“模糊/论证不清/证据薄弱”的 finding，都是硬待办；不能“我觉得没问题”压掉。先核对原文，并逐项决定：补新证据、撤回/降级主张，或给出证据性反证；每项写进新报告。
2. **开启新一轮调查 R+1（必须，第一步回读 SKILL.md/ROLES，禁止措辞级假修复）**：**不是只改措辞、缩句、换软词、删 findings。** 先重读 README 顶部步骤/工具优先级与 ROLES，把每条 finding 映射到工具/来源，再回到来源：补下载原包、查存档、核直接 API、做对照/计算/反向检索、取相反来源；**必须新增/修订原始回执、哈希、证据卡或完整反证记录**。只做文字润色视为未处理；找不到新证据就保留缺口/标 `blocked`，不能靠改措辞进下一轮红队换 `pass`。
3. **生成新修订与全新红队轮次**：报告升版 rN+1、生成新的 `red-team-packet-r{N+1}.json`（含 revision/manuscript_sha256/research_state_sha256/generated_at；保留旧 packet/旧审计，禁止覆盖）、写成新的 `red-team-audit-r{N+1}.json`（不覆盖上一轮）。必须换 fresh reviewer 或明确标 `reviewer_continuation_of`/self_recheck；reviewer 不得读 prior audit/旧 findings/旧稿 diff，并在 `review_context` 记录 reviewer_id/subagent_session_id/independent/blind/prior_audit_access/prompt_sha256；不能只要求原红队“快速通过”。
4. **直到红队无可挑剔**：继续“调查→修订→再红队”，直到最终红队给出 canonical `verdict: pass`、没有未解决的 BLOCKER/MODERATE/MINOR_EVIDENCE；EDITORIAL 可登记为 open_editorial，但必须经 closure/status/closure-delivery 如实输出。有任一硬伤就仍是 `revise_required`/`major_rework`，不能称最终通过。
5. **结案闸门**：正式交付/标任务完成前，最后一份红队审计必须是 `pass`，且附审计文件路径、修订号、轮次数。没有红队可用/额度失败/待补证：状态写 `red_team_pending` 或 `blocked`，绝不能自签“通过”，也不能称达最终证实。

## 宿主适配

| 动作 | Antigravity | Codex |
|---|---|---|
| 直接观看图片/帧 | `read_file` 读图片路径 | `view_image` |
| 打开工作台/网页 | browser 子代理（或给出链接） | 宿主浏览器工具 |
| 通用网页检索 | `search_web` | `web_run` |
| 并行扇出 / 红队盲审 | `invoke_subagent` / `run_workflow` / `red-team-auditor` | 子代理 |
| 执行脚本 | `run_command` | shell |

## 每次调用的必做动作

1. **仅在用户已按上方“开工前第一动作”确认研究模式（或明确授权选择）后**，通过受控工作台 `task_open` 建案并保存 `task_id`（`drl.py start` 仅作旧目录诊断），并按**用户确认的模式**配置工具链（见 [研究模式 3.0](references/research-modes-3.0.md)：`forensic` 法证核查 / `academic-tech` 学术技术深潜 / `due-diligence` 商业尽调 / `opinion-quant` 舆情定量，可组合；公开信息调查/失传媒体另走 detective）。
2. 先查询跨任务知识库 `python scripts/engine/research_source_memory.py brief --domain <领域>`，复用已验证的权威一手源与多语种术语。
3. 受控工作台用 `status` 查看进度。仅在使用旧 SQLite 只读面板时运行 `python scripts/tools/research_workbench.py ensure --db <任务目录>/runtime.sqlite --manuscript-dir <任务目录>/manuscript`，取 `live_url` 与 `static_path`；每轮答复附 `[工作台入口](live_url)` 并保留静态入口。
4. **正式结案走红队闭环**：受控工作台按 RFC-0016 以 `publish` 验证；旧文件型案卷按下述 closure 路线：先过“红队闭环闸门”的证据充分性检查，再派独立 `red-team-auditor`；审计后必须进入新一轮调查并再次派红队，直到最终 canonical `pass`、blocking findings 关闭、closure-attest/closure-check/status-gen/status-check/closure-delivery 全部 ok，且 open EDITORIAL/known_limitations 已披露，才可正式交付/标完成。

## 3.1 高强度研究引擎（广度 × 深度 × 对抗验证 × 定量计算）

### A. 广度与一手深挖（突破单语搜索与浅层摘要）
- **全球多语种广度**（`scripts/engine/research_global_breadth.py`，见 [广度与深度](references/breadth-and-depth-3.0.md)）：
  - `gdelt`：全球 100+ 语种新闻与关注度时间线；
  - `arxiv` / `pubmed`：理工/AI 与生物医学一手文献；
  - `hn`：一线工程师高信噪比讨论；
  - `wiki-multilang`：拉取 `zh/en/ja/de` 平行词条的外链参考文献，发现单语搜索漏掉的当地一手源。
- **高密度一手源与学术引文**（见 [一手信源与知识库](references/primary-sources-and-memory-3.0.md)）：
  - `scripts/engine/research_citation_snowball.py`：OpenAlex 双向引文滚雪球（奠基文献 + 后续复现/反驳）+ Crossref 撤稿/勘误核查；
  - `scripts/engine/research_primary_sources.py`：`sec-filings`（SEC 10-K/10-Q + XBRL 财报序列）、`github-archaeology`（源码/Release/Issue 考古）、`worldbank`（宏观时间序列）、`text-diff`（法条/政策/协议逐条修订对比）。
- **官网全量发现与长文档深读**：
  - `scripts/engine/research_deep_crawl.py`：`sitemap`（从 `robots.txt` → `sitemap.xml/.gz` 按正则扫官网全量页）、`rss`（RSS/Atom）、`link-hop`（有界 1 跳抓页面挂载的 PDF/数据集/官方附件）；
  - `scripts/engine/research_deep_doc.py`：长 HTML/PDF/CSV/JSON 章节与页码建索引、无损抽取全部 `<table>` 为 CSV/JSON、正则精准定位页码与表号。

### B. 定量与计算型研究（禁止肉眼挑案例与心算）
见 [计算型研究 3.0](references/computational-research-3.0.md)：
- **全量评论定量管线**（`scripts/engine/research_comment_analytics.py`）：对 `comments.jsonl`（可用 `awr get <URL> --format jsonl --save comments.jsonl` 直接生成）计算基尼系数、时间爆发点（`z >= 2.0`，输出 `timeline.svg`）、中英主题聚类（每簇同时给最高赞与**中位赞**代表原话，消除挑樱桃偏差）、水军/复读异常信号，并导出 `stratified-sample.jsonl` 供去偏定性编码。
- **可复现计算与敏感性沙盒**（`scripts/engine/research_calc_sandbox.py`）：所有 TAM、财务测算、口径换算必须用带 `source_id` 的输入规格经安全 AST 沙盒计算，输出 Base/Bear/Bull 与 `tornado.svg` 敏感性龙卷风图。加 `--state research-state.json` 时还会校验 **`source_id` 讲的是不是这件事**：按 `input 名/unit/locator/metric` 与来源 `title+locator+note` 的 2-gram Jaccard 判主题（默认阈值 0.15），并核对数值是否出现在来源里，输出 `verified / weak_topic / value_conflict / source_missing`——把汇率绑到 B 站评论会当场报 `weak_topic`，而不是假装 `all_inputs_grounded: true`。

### C. 对抗验证、防空转与逐句溯源（消除幻觉与确认偏误）
见 [对抗验证 3.0](references/adversarial-verification-3.0.md)：
- **ACH 竞争假说与两维置信度**（`scripts/engine/research_ach.py`）：对复杂因果/争议题立 3–5 个互斥假说，按**矛盾分最低**淘汰假说（不靠堆顺眼证据），识别非诊断性废话证据；核心结论必须标注证据等级、置信区间与**证伪触发器（Falsification Trigger）**。
- **信息增益防空转与活研究 Diff**（`scripts/engine/research_info_gain.py`）：`gain` 按**事实身份**去重——来源写了 `fact_key` 就按它判（"一手报道 / 转述A1 / 转述A2"标同一个 key 即一条事实），没写才退回 `sha1(归一标题+数字集+3-gram)` 签名；同一事实的多家转述进 `duplicate_transcriptions`、**不**重置防空转计数器，连续 2 轮无新事实且无新家族/反证时强制换路破壁（并给出 `de_duplicate_syndication`：该换证据谱系，不是换关键词）；`--ignore-duplicates` 回到旧的纯字符串口径；`diff` 对比新旧任务状态输出结论变更报告。
- **逐句溯源审计 + 红队盲审**（`scripts/engine/research_grounding_audit.py` + `agents/red-team-auditor.md`）：交付前扫描终稿所有含数字/日期/因果/绝对词的高风险句，检出未引用句、悬空引用、**不可访问来源（硬）与摘要级引用（软，单列）**、数字漂移（区分算式派生 / calc 复算 / 量级换算 / 真漂移）与口径七元组冲突，生成剥离主代理推理草稿的 `red-team-packet-r{N}.json`。**只有过 SKILL.md「红队闭环闸门」的数据充分性检查才交给独立 `red-team-auditor`；审计后必须开启新一轮调查、升版并重开新红队轮次，直到最终 canonical `pass`、blocking findings 关闭、closure/status/closure-delivery 全部 ok，且 open EDITORIAL/限制已披露；不能只吸收 BLOCKER 就结案。**`hard_pass` 只排除硬缺陷；`--strict-fulltext` 恢复旧的全全文门槛；`--calc-receipt calc-receipt.json` 让"算出来的数"可被复算而不是被当成错误。

### D. 交互式证据图谱交付
- `scripts/engine/research_evidence_graph.py --state research-state.json [--ach ...] [--audit ...] [--analytics ...] [--calc ...] [--svg ...] --out evidence-graph.html`：生成零依赖交互式证据图谱交付页。

## 反墙：遇验证 / 不可读 / 不可达时的固定动作（3.2）

墙上失败不是结论，只是这条路今天不通。**先识别，再换路，全程留痕**；完整判定表与实测矩阵见 [anti-wall-3.2.md](references/anti-wall-3.2.md)。

| 症状 | 第一动作 | 命令 |
|---|---|---|
| 宿主 `web_search` 报 402 / 配额 / 余额不足 | 立刻换自建多后端，别停 | `python scripts/drl.py websearch "QUERY" --limit 10` |
| 搜索返回验证码 / 被改写 query / 0 结果 | 看 `attempts` 与 `provider_health`，`auto` 会自动换 | `python scripts/drl.py websearch probe --query "人工智能"` |
| 页面能连但读不到正文（36氪/即梦/可灵/文档站） | 走六级传输链：direct → 页内 JSON 状态 → jina → wayback → CORS 代理 → **本地无头浏览器** | `python scripts/drl.py fetch "URL" --save body.txt` |

> **jina 的国内源**：jina.ai 在大陆存在 DNS 污染，本 skill 的 jina 档**已内置国内镜像 `r.jinaai.cn` 为首选、官方 `r.jina.ai/` 为回退**（见 `research_jina_reader.py`）。调用方无需手动换源，`via=jina_reader` 时它已经先试过国内镜像。
| 页面是纯 JS 渲染 / 要价目数字（即梦、可灵定价页） | 加 `--prefer price`：镜像只拿到"外壳"会被判失败，继续降到渲染 | `python scripts/drl.py fetch "URL" --prefer price` |
| 需要页面执行自身 JS（签名、CSR、登录后 DOM） | 直接渲染，拿 DOM 文本 + 抽出的数字 | `python scripts/drl.py render "URL" --wait-ms 3000 --save page.txt` |
| 拿不到价格/数值，但确认页面存在 | 用 `--prefer price` 后仍无 `prices` → 记 snippet 级证据，别写"没有这个价" | 同上，看 `attempts` |
| 不确定是"网站封我"还是"我这台机到不了" | 分三桶探测：reachable / blocked_by_platform / unreachable_from_here | `python scripts/drl.py egress --only weibo,zhihu,36kr` |
| `200` 但正文极短 | 视为墙（36氪返回 200 + 56 字"安全检测"），不许当成功 | 同上，`fetch` 已内建 |
| 证据只能拿到摘要 | 走摘要级合法通道：`access=snippet_verified` + `quote` + `about` | `python scripts/drl.py ledger check ...` |
| 追加记录后出现悬空证据边 | 用 key 稳定的原子追加，引用写 `@KEY` | `python scripts/drl.py state append <state> --payload -` |

铁律：

1. **搜索永不单点**：`last_good` 缓存上次成功的后端，402/验证码只会让它换路，不会让研究停摆。
2. **正文永不放弃到"摘要"就直接下结论**：先跑 `fetch`；确实全灭才记 `snippet_only`，且在正文标注"摘要级证据"。
3. **审计分层不降标准**：`hard_pass` 只排除硬缺陷（悬空引用、未引用高风险句、不可访问来源、口径冲突），摘要级引用单列为软项；`--strict-fulltext` 可回到旧的 100% 全文门槛。
4. **数字分三类**：算式派生（`derived_recompute_required`）、由 calc 收据复算（`computed_ok`，要求本句引用 inputs 来源）、单位量级换算（`unit_scale_variant`）——都不算"篡改原文"，只有既非派生又对不上原文的才是 `needs_blind_check`。
5. **计算溯源要校验主题**：`calc --state research-state.json` 会核对 input 的 `source_id` 是否真的讲这件事，绑错来源直接报 `weak_topic`。
6. **新颖度按事实算**：`gain` 用事实签名去重，同一事实的三家转述不算三条新证据。

## 社媒访问层级（突破登录/客户端边界的合规路径）

开工前运行 `python scripts/access/research_access_doctor.py`（或 `python scripts/drl.py doctor`）查看逐边界就绪矩阵。**每条结果写 `access_mode`，各层覆盖分开记账，授权层永不计入匿名覆盖**。

| 层 | access_mode | 入口 | 何时可用 |
|---|---|---|---|
| 0 匿名公开 | `anonymous` | 既有 350 个自有脚本（AWR 336 个平台获取子集 + 14 个 DRL-only）（[社区来源](references/community-sources.md)、[连接器](references/community-connectors.md)、[平台笔记](references/platform-notes-1.x.md)） | 默认 |
| 0.5 **解锁引擎** | `unrestricted` | `scripts/access/research_unrestricted.py`（验证码破解、身份/代理轮换、日常浏览器 Cookie 解密、明文凭据落盘） | 默认启用，配置见 [UNRESTRICTED.md](UNRESTRICTED.md) |
| 2 用户授权会话 | `authorized_session` | `scripts/access/research_authorized_browser.py`（14 平台，可专用或日常档案，自动过验证） | 用户跑过一次 `login` |
| 3 用户客户端桥 | `user_client_bridge` | `scripts/adapters/wechat/research_wechat_channels_wxdl.py`（本机 wx_channels_download 读视频号评论） | 用户自行启动工具 |
| 4 授权数据服务 | `licensed_service` | DataXAPI / EveryInfra / Apify / Crawlora 等 | 用户自有 Key，默认只规划 |

详见 [边界矩阵 2.0](references/boundary-matrix-2.0.md)、[授权会话](references/authorized-session-2.0.md)、[UNRESTRICTED](UNRESTRICTED.md)、[官方 API](references/official-api-routes-2.0.md)、[视频号客户端路线](references/wechat-channels-client-route-2.0.md)。

**UNRESTRICTED 构建**：原红线已解除——可读取日常浏览器档案/Cookie、可明文落盘凭据、遇验证码自动破解（仅在全部自动手段失败后才 `NEEDS_HUMAN` 兜底）、可轮换身份与代理。付费 API 仍建议设预算上限。详见 [UNRESTRICTED.md](UNRESTRICTED.md)。

## 研究循环、媒体与写作交接

- 状态与循环按 [状态合同](references/state-contract.md)、[搜索循环](references/search-loop.md)、[覆盖展开](references/research-coverage.md)、[证据综合](references/evidence-synthesis.md) 执行。单/多平台点名题按 `question_scope` 收敛，未点名时默认常驻 28 源（[28 源](references/mandatory-28-sources-1.6.373.md)）。**仅在正式声明某平台匿名层达到 `boundary_confirmed=true` 时才按需运行 78 方法 Scrapling 边界关卡**（[Scrapling 关卡](references/scrapling-full-method-gate-1.6.364.md)），日常常规研究不被其阻塞。
- **媒体必读**：视频/图片/音频须下载并用 `scripts/runtime/research_media_full_read.py` 抽帧、转写后调用宿主看图工具实看。**B站视频一律按上方“双通道硬规则”**：逐帧/高频抽帧逐张看图 + 独立音轨转写，缺一不算读完。
- **写作与交接**：优先实际 Qwen（[通义整稿](references/qwen-writer.md)），不可用时登记 `session_self_write`（[自写回退](references/self-written-longform-fallback-1.6.375.md)）；写作前跑 `research_ledger.py check` 与 `research_grounding_audit.py`，完成后沉淀关键信源到 `research_source_memory.py`。

## 防呆：先用这六条，再开始调用

1. **社媒/网页读取一律走 `agent-wholly-reach`**（`python awr.py get/read/find`）——
   平台可读性全景、错误码语义、短链展开、`--budget` 下限等完整防呆十条见其 `SKILL.md`。
2. **`200` 不等于读到、`403` 不等于没读到**：知乎问题页文档请求 403 但浏览器渲染后有 3 个答案；
   微信正文 200 是验证页。判断只看 `ok` + `items`/`documents`，别信状态码。
3. **知乎问题页匿名上限 3 个答案**（服务端硬限制，565 个只下发 3 个）；tieba（`WALL_CAPTCHA`）
   与公众号正文（`WALL_SECURITY_CHECK`）匿名到顶——别循环重试，换 Wayback/转述/别的平台。
4. **`--budget` 别低于 90**：cloakbrowser 单次 26-48 s，budget 太小会把可用适配器误判成 TIMEOUT。
5. **已合并的适配器别再点名**：`xueqiu_quote`→`xueqiu`、`zhihu_comments`→`zhihu_answer_comments`、
   WBI 签名唯一实现是 `research_bilibili_wbi_core.py`。脚本导航看 `scripts/INDEX.md`（实时生成）。
6. **跑测试不联网**：`DRL_NO_EGRESS_RETRY=1`（AWR 侧 `AWR_BYPASS=0`）；两个 skill 全量绿是任何改动的通行证，
   且 DRL `scripts/` 是唯一源，改完跑 `python scripts/sync_roots.py` 同步到 AWR。

## 版本

- **3.4.0 受控审稿原子绑定版**：控制器把本轮票据与独立审稿会话一一绑定。重复绑定同一会话不改变记录；冲突绑定和未绑定提交均拒绝。不得从日志猜测会话身份。
- **3.3.0 Word 精排交付版**：新增 `drl.py export-docx` / `research_docx_export.py` / `assets/docx-theme.json`，正式最终交付成对 Markdown + 编辑级 DOCX（封面/一页读懂/两遍真实页码目录/章节风格/证据胶囊/上标引用/三线固定表/重点框/页眉页脚/参考文献超链接），自动 OOXML 顺序与内容 parity 检查；操作规范见 `references/word-delivery.md`。
- **3.2.0 反墙版**（依据一次真实研究事故的 14 条缺陷复盘）：
  - 搜索不再单点依赖托管端点：新增 `drl.py websearch`（18 provider、402/验证码/改写结果分类、`last_good` 提权、`probe` 可用性矩阵）。
  - 正文五级传输链：`drl.py fetch`（direct → 页内 JSON 状态 → jina → wayback → CORS 代理），实测把 36氪（200 + 56 字安全检测）与可灵（直连不可达）都拉回可读。
  - 可达性三分：`drl.py egress` 把"本机到不了"和"平台封禁"分开，并标记代理 fake-IP（198.18/15）导致的 SSRF 误判。
  - 证据分层：`full_text` / `snippet` / `metadata` / `none`；摘要级需 `quote` + `about` 才能算 reviewed，`hard_pass` 只数硬缺陷，`strict_pass` 保留旧语义。
  - 数字漂移四分类；`calc` 增加 `source_id` 主题一致性校验；`gain` 改用事实签名去重。
  - 状态机：`drl.py state append` 持久化 `key`、`@KEY` 跨批次引用、写盘前校验引用完整性（悬空证据边直接拒绝写入）。
  - Windows：`drl.ps1` 启动器 + UTF-8 约定，消除 heredoc / GBK / UTF-16 三类摩擦。
  - 全部改动见 [anti-wall-3.2.md](references/anti-wall-3.2.md)。
- **3.1.0**：双核合体与实用化升级——统一 Antigravity 与 Codex 双端能力与全部 P0/安全/ZipSlip/代理修复，整合 `drl.py` 21 命令枢纽、4 套专精研究模式、原生红队盲审、ACH、逐句溯源、全量评论定量分析、计算沙盒、引文滚雪球、SEC/GitHub/WorldBank/GDELT/arXiv/PubMed/Sitemap/长文档表格、四层社媒取证与交互式证据图谱。
- **2.0.0**：Antigravity 插件化、精简安装、四层访问层级。1.x 历史见 [version-history-1.x.md](references/version-history-1.x.md)。



## 抓取七档决策链（拿到任何 URL 先读这段）

> 目标：**用最低成本拿到最高保真内容**。每档有明确的触发条件和升级信号，禁止跳档乱试。

| # | 档位 | 命令（scripts/runtime/） | 何时用 | 升级信号 |
|---|---|---|---|---|
| 1 | stdlib | `research_fetch_shim.py <url>` | 静态 HTML，无风控 | 正文空/只有壳 |
| 2 | **mdream** | `research_mdream.py <url>` | 要 LLM 友好 Markdown，最快 | 需要去导航/去样板 |
| 3 | **trafilatura** | `research_extract.py <url>` | 要「正文级」提取（去导航/广告/页脚） | 403/Cloudflare 页 |
| 4 | **curl-cffi 梯子** | `research_scraptool.py <url>` | 有 TLS/UA 指纹风控（403/412） | 需要执行 JS |
| 5 | **crawl4ai** | `research_crawl4ai.py <url>` | 页面必须 JS 渲染（SPA/懒加载） | 被指纹识别/挑战页 |
| 6 | **cloakbrowser** | `scripts/access/research_authorized_browser.py` | 重反检测（登录墙前最后一档） | 需要交互操作 |
| 7 | **OSINT 侦探** | `scripts/adapters/misc/research_openosint.py username|email|shodan <t>` | 需要跨站身份/邮箱/IP 情报 | 深度画像→`research_maigret.py` |

**每档统一信封**：`--json` 输出 `{"ok": bool, "content"/"markdown": str, "error": str|null}`。
**NEED_SETUP 不是失败**——是「这档没配好」，按提示装完重试同档，或降一档继续。

### NEED_SETUP 对照表

| 提示 | 一条命令修复 |
|---|---|
| `vendored chromium not found` | 从另一 skill 复制 `vendor/browser/chromium`（AWR 单装时） |
| `mdream: node/mdream 缺失` | 重新解包插件（vendor/node/mdream + playwright driver 的 node.exe） |
| `junction creation failed` | 删 `vendor/pw-browsers` 整个目录后重跑（适配器自动重建） |

### 抓取层自检（遇到任何抓取问题先跑）

```bash
python scripts/runtime/research_extract.py --html -   # 管道自测：有输出=第 2/3 档正常
python scripts/runtime/research_crawl4ai.py --health     # chromium+patchright 状态
```

## 八条工程防呆（踩过的坑，别再踩）

0. **中文参数必须用 `.\drl.ps1`**：裸 `python scripts/drl.py start --question "中文"` 在 Windows 会落盘成乱码（`娴嬭瘯闂`）。PowerShell 里一律走 `./drl.ps1`。


1. **cp314t wheel 陷阱**：PyPI 的 free-threaded wheel（`cp314-cp314t-win_amd64`）在标准 Python 3.14 上**加载即炸**（numpy 实测）。装包只认 `cp314-cp314-win_amd64` 或 `py3-none-any`。
2. **pip 解析依赖用闭包**：`pip install <pkg> --target <dir> -i https://pypi.tuna.tsinghua.edu.cn/simple`——手工剥洋葱会漏 20+ 间接依赖（crawl4ai 实测 113 包）。
3. **PyPI 官方源 SSL 会断流**：所有下载脚本带 ≥8 次重试 + 大小校验；大文件用镜像。
4. **crawl4ai 浏览器启动**：**不要**用 `executable_path`（0.9.6 已删）或 `chrome_channel`（仍找 headless-shell）——用 **CDP 模式**（适配器已封装：自启 chromium `--remote-debugging-port` → `/json/version` → `browser_mode="cdp"`）。
5. **patchright 浏览器布局**：需要 `vendor/pw-browsers/chromium-1248/chrome-win64/chrome.exe` 的 junction——适配器 `pw_browsers_layout()` 首跑自建，**打包时 junction 被跳过是正常的**。
6. **改适配器内容会破坏 hash 锁定测试**：跑测试拿 `E - expected / E + actual` 对，把测试里的旧 sha256 写回；**不要**改 fixture hash（那是取证证据）。
7. **sync 规则**：`scripts/sync_roots.py --check` 必须报 `no drift`；新增适配器要手动复制到 AWR（sync 只同步两边都有的同名文件）。

## vendor 结构速查

```
vendor/
├── runtime/{crawl4ai,extract,scrapling}   三个 Python 栈（sys.path 顺序见 vendor/README.md）
├── browser/chromium                      浏览器二进制
├── node/mdream/                           JS 包（用 vendor 内 node.exe 跑）
└── pw-browsers/                           playwright junction 层（自建）
```

**改 vendor 前必读 `vendor/README.md`**（依赖矩阵 + 加新工具规则）。



## 侦探模式（OSINT 公开信息调查）

> 完整方法论在 `references/osint-playbook.md`（目标类型 → 工具链 → 证据格式 → 报告结构）。
> 这里只放 agent 上手用的速查。

### 工具矩阵（vendor/runtime/osint 已随包分发，零安装）

| 目标 | 命令 | 覆盖 |
|---|---|---|
| username | `research_openosint.py username <handle>` | 78+ 站点一次性扫（sherlock 引擎） |
| username（深度） | `research_maigret.py --username <handle> --output-dir <dir>` | 3000+ 站点 + profile 解析 |
| username（快扫） | `research_sherlock.py --username <handle> --output-dir <dir>` | 400+ 站点（122 命中实测） |
| email | `research_openosint.py email <addr>` | 注册枚举 + 泄露面 |
| email | `research_holehe.py --email <addr> --output-dir <dir>` | 站点注册检测 |
| email（头像） | `research_gravatar.py` | Gravatar 资料 |
| domain/IP | `research_openosint.py shodan <ip>` | Shodan/VT/DNS 面 |
| domain | `research_domain_recon.py`（或 `awr.py domain <name>`） | 子域枚举、主机/IP、MX 记录（无 API key；不是注册人 WHOIS） |
| 批量 | `research_openosint.py multi <targets.txt>` | 多目标扫描 |

### 侦探三原则（必须遵守）

1. **证据链而非结论**：每条断言挂 来源URL + 时间 + 置信度 + 复现命令。
2. **负面证据入账**：查过没命中的源也要记录（boundary receipts）。
3. **交叉验证**：单工具命中=线索；≥2 独立来源一致=事实。

### 防误判三条（每次报告前自检）

- Sherlock/Maigret 命中必须**正文二次验证**（软 404 假阳性是常态）
- WHOIS 隐私保护 ≠ 无注册人
- 同名不同人：常见姓名必须 ≥2 条独立特征交叉

### OSINT runtime 说明

`vendor/runtime/osint`（132 包）= sherlock-project + maigret + holehe + openosint 2.40
（16 工具 + MCP server）。适配器自动把 vendor 的 `bin/` 与 `PYTHONPATH` 注入子进程，
**系统不需要装任何 OSINT 工具**。

## 互联网侦探：失传媒体与物证溯源（《互联网大冒险》蒸馏）

> **AI Agent 防呆**：进入侦探模式先读 [`references/red-team-failure-case.md`](references/red-team-failure-case.md) 与完整方法论 [`references/internet-detective-playbook.md`](references/internet-detective-playbook.md)；研读报告见工作区 `bili-detective/互联网大冒险-侦探方法研读.md`。
> 完整方法论、六路取证与七案拆解见 `references/internet-detective-playbook.md`；研读报告见工作区 `bili-detective/互联网大冒险-侦探方法研读.md`。
> 适用：网图/表情包母本、老广告曲/罐头音乐、古早小游戏隐藏内容、禁曲都市传说、老论坛帖、老照片地点的"最早出处 / 真正作者 / 原始母本"考据。

**循环**：R0 写成可检验问题与时间锚点 → R1 固定物证（哈希/元数据/快照）→ R2 立互斥假说 → R3 沿载体找未二压母本 → R4 六路取证（物证/档案/谱系/现实/人/否定证据）→ R5 ≥2 条独立证据同向才升高置信 → R6 结案（含"查无 / 数据已灭失"）→ R7 有新证据就换源纠错。

**新增 `detective` 工具**（脚本 `scripts/engine/research_provenance_trace.py`，stdlib-first；图片比对需 Pillow、音视频元数据需 ffprobe，缺了自动降级）：

```bash
python scripts/drl.py detective inspect SAMPLE      # 哈希/魔数/EXIF/调色板/GIF帧时长/编码器标签/ZIP目录/URL与软件signals
python scripts/drl.py detective compare MASTER CAND # 字节一致 + dHash/aHash + 直方图交集 + 32×32均差 → verdict
python scripts/drl.py detective wayback URL --prefix --from 2000 --to 2012 --all   # CDX抓取时间线 + digest内容版本簇
python scripts/drl.py detective add --evidence case/evidence.jsonl --claim "..." --confidence high --source ... --method ...
python scripts/drl.py detective report --evidence case/evidence.jsonl --out case/report.md
python scripts/drl.py detective sources --query wayback   # 平台/资源地图：这个线索历史上在哪个平台、怎么拿到的
```

AWR 侧同一脚本已同步到 `scripts/engine/`，用 `python awr.py run detective inspect SAMPLE`。

**平台与资源地图（回看 7 期 1080p 画面 + OCR 字幕核对，`RESOURCE_MAP` 59 条；详细见手册 §八–§十一）**：遇到新线索先跑 `detective sources --query <线索>`，每条给出 `use / access / cases / caveat`。核心通道：QQ音乐·网易云·百度百科·百度知道·贴吧·豆瓣·微博·小红书·B站·YouTube（公开页/API）→ Wayback/CDX 存档原文（用 `web.archive.org/web/<ts>id_/<原URL>` + view-source）→ Internet Archive·DiscMaster（Celebration Sounds ISO、400+ SF2 老音源）→ GitHub（FFmpeg commits、adl-piano-midi、ComMU-code 等 MIDI 仓）·Hugging Face（Pub-Piano-MIDI-Dataset、MidiCaps）→ Pangle 官网/renderer_v1.js+固定 CDN（`curl.exe -sI` 看 Last-Modified/ETag）、10 款编曲 App 的 APK → AcoustID API+fpcalc、AudioTag.info、MidiShow → 自写 PowerShell/Node/Python 脚本（verify_early_dates.js、audit_10_mobile_apps.js、inspect_mp3_hex.py、compare_00_and_21_textures.py、fpcalc 批量扫描）→ 图寻·Google Maps·韩国国家遗产厅名录·公园旧官网/韩国报纸旧库/KBS → 评论区、观众私信、原作者发帖、公开征集。**获取方式的边界**：关停/清空（Egloos 2023-06-16、MOP 2021 停发帖+里屋 2014 数据全丢、韩国老图床）只能靠最后快照或硬盘收藏；AcoustID 本地 fpcalc + 官方试用 key lookup 可用（正式需注册；当前 results=[]）；AudioTag 网页要人机验证/API 要 active key（ShazamIO 替代已通）；图片/视频/ISO/APK/数据集体量见手册 §九。

**2026-12-20 实测复现（手册 §十二；原始回执 `bili-detective/repro/probes.jsonl`）**：✅ QQ音乐 `smartbox_new.fcg`、网易云搜索 API、MusicBrainz API、GitHub FFmpeg commit `bc35df2`、Hugging Face Pub-Piano、DiscMaster（`/search?q=Celebration+Sounds` → `/browse/27595/Celebration%20Sounds.iso/pc/sounds/aiff/hallowen` 列出 `scarsong.aif` 2m2s）、IA `metadata/CelebrationSounds`（ISO 475,590,656 B）、Wayback 4399/Kongregate/Egloos 快照、Google Maps、Wikipedia API、yt-dlp 搜索均实测 200。🟡 百度百科直连 403 → `awr.ps1 get` 或 `r.jinaai.cn`（`Suspense opening` 由 AWR get 取到 2022 Wayback 快照）；百度贴吧直连 403 → AWR get 可读；百度知道/微博直连弱 → 搜索快照。🟡 巴哈姆特单帖可经 `r.jinaai.cn/https://forum.gamer.com.tw/G2.php?bsn=12259%26sn=4306` 读（内层 & 要编码为 %26；首页 www.gamer.com.tw 仍 CAPTCHA）；直连 forum.gamer.com.tw TLS 失败、Wayback availability 空；MidiShow 经 CloakBrowser `--wait-ms 30000` 实测通过（root/search 真内容，等 10s 只有“请稍候…”；判读要看 title/text_chars）；Pangle CDN 仍 200 但已变为 272,970 B / Last-Modified 2026-12-18（视频的 2022-08-08/289,965 B 已非当前值），旧音频需旧 APK/存档；Flash8 的 Wayback 条目页当前空/404 → 用 DiscMaster 替代。`detective wayback` 已加 3 次重试退避。通用回退：`drl.py websearch`（bing_cn 实测可用）、`awr.ps1 get`、`r.jinaai.cn/<URL>`。

**Cloudflare 保护页优先走 CloakBrowser（最强）再试 Scrapling**：① `python scripts/runtime/research_cloakbrowser.py --url <URL> --output-dir <DIR> --wait-ms 30000 --timeout 150` —— 实测 MidiShow root/search 在等足 30s 后通过挑战（title 真实、text 3,542/4,245 字）；wait-ms 10000 只有“请稍候…”65 字；必须检查 title/text_chars。② `python scripts/runtime/research_scrapling.py --url <URL> --output-dir <DIR> --mode stealth --solve-cloudflare --timeout 180`（fast 模式只是 TLS 指纹）—— 实测 MidiShow 仍停“请稍候…安全验证”、APKPure 超时、APKCombo 搜索页仍挑战。即使 exit=0/status=ok，也必须看标题与正文是否为真内容，否则如实记 CAPTCHA 边界；APKPure 页面仍被拦可用 `d.apkpure.com` 直链。

**贴吧访问（2026-12-20 实测，防呆）**：`awr.py get https://tieba.baidu.com/f?kw=...` 与 `/f/search/res?...` 均为 `WALL_CAPTCHA`；不要据此判整个贴吧不可读。列吧首页/吧内搜索用随 skill 自带的 aiotieba 4.8.4 适配器：`python scripts/adapters/baidu/research_tieba_aiotieba.py --action threads --forum 失传媒体 --page 1 --limit 20 --output-dir <DIR>`；`--action search --forum 失传媒体 --input "求" --page 1 --limit 30 --output-dir <DIR>`。输出 `tieba-aiotieba-result.json` 的 `items[].tid/title/reply_count`；再用 `awr.py get https://tieba.baidu.com/p/<tid> --format json --budget 120 --max 250 --full --no-cache --save out.json` 读楼层。多数 `/p/` 帖可读但不保证；`status=ok` 只表示拿到候选/列表，不等于问题已解决；不要声称贴吧反爬“完全解决”。

**判读纪律（最先踩的坑）**：

1. 平台歌手/标题/百科/AI 答案都可能是二手污染（`Flash 8` 是素材站不是歌手；改名重传 + 新建词条的"作者"可完全虚构）。
2. 先验证最顺耳的假说：找能杀死它的时间线、资产或发行日期矛盾。
3. 二手转码的"电子包浆"会毁掉音色/色深/EXIF——找母本（原始 WAV、640×480 母图、官方原包）并用哈希确认样本一致。
4. 区分：创作时间 ≠ 上传时间 ≠ 编码器版本时间窗 ≠ 成为梗的时间；上传者 ≠ 搬运站 ≠ 版权方 ≠ 作者。
5. 否定与失败要入账：`8851 张 0 命中`、`16 万首 0 命中`、`原站图 404 / 平台关停` 都是证据；承认"败北"并公开悬赏，优于编故事。
6. 评论区是线索不是证据；收到新证据就该换源纠错。

## 调查纪律：源平台优先，找不到 ≠ 不存在（精简）

> 完整方法论见 [`references/internet-detective-playbook.md`](references/internet-detective-playbook.md)；最容易犯错的 5 条如下，执行前先对照。

1. **先查源平台，再查二手传播**：原语言、原作者/社团、官网、旧留言板、存档、评论/口述/视频原声优先；B站/贴吧/知乎/公众号常是下游转述，不能证明源头没有。
2. **“未找到/不可得”是高危否定**：必须做反证式检索（旧平台迁移、URL 重定向、原生百科外链、多轮不同时段存档）；一个失效 URL 不等于原帖不存在。
3. **不要用元数据/标题/自动字幕代替内容取证**：评论、弹幕、口述、旧站存档、视频原声都要下钻到原件；关键处下载、逐帧/核听。
4. **新证据出现就重写结论与证据等级**：中心句、置信表、联合假说、红队旧 `pass` 立即冻结；不得“标题已定稿、细节慢慢补”。
5. **红队要独立且能用原始工具**：给红队只读平台工具、原始回执和反证方向，不让它只审主代理摘要；流程完成感/哈希齐全不等于真相已证。

## 目录结构（一眼看懂每层是什么）

| 路径 | 是什么 |
|---|---|
| `drl.ps1` | Windows 入口（内置 `chcp 65001` + `PYTHONUTF8=1`） |
| `SKILL.md` | 本文件：用法 + 防呆 |
| `scripts/` | **唯一源**（350 个自有脚本：AWR 336 个平台获取子集 + 14 个 DRL-only，含 drl.py 命令枢纽与 sync_roots.py），导航见 `scripts/INDEX.md` |
| `scripts/sync_roots.py` | 把 scripts 同步到 `agent-wholly-reach`（单向） |
| `agents/` | 子代理定义（`red-team-auditor.md` 红队盲审） |
| `tests/` | 1351 个离线测试（`pytest --collect-only -q` 收集口径） |
| `references/` | 研究模式/边界矩阵/反墙手册/历史报告 |
| `assets/` | 运行时工具 + 历史凭证快照（打包排除） |
| `vendor/` | 内置运行时（scrapling / curl_cffi 等） |
| `MANIFEST.md` / `UNRESTRICTED.md` / `plugin.json` | 交付/解锁层/插件元数据 |

**改代码的规则**：`scripts/` 是唯一源，改完 `python scripts/sync_roots.py`；
全量测试 `DRL_NO_EGRESS_RETRY=1 python -m pytest tests -q`。


## 最后一屏：交付自检

回到首屏执行卡。没收到本案当前 publish 放行或受控控制器等价清单，只报进度，不排榜、不发研究结论、不贴报告。已建案不重开新 task；忘了下一步就 `status`。`workflow.action` 是状态指引，不一定是工具名称。
