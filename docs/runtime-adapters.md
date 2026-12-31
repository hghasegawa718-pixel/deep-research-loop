# DRL Runtime Adapters

DRL 的 runtime adapter 是**可移植提示与路由描述**，不是宿主能力证明，也不会把 `advisory` 自动提升为 `gateway-enforced` 或 `host-enforced`。实际 enforcement 只由真实宿主 hook、gateway receipts 和最终验证结果决定。

## Profile 与静态描述符

```powershell
python scripts/drl.py harness
python scripts/drl.py harness --harness generic-mcp
python scripts/drl.py harness --harness generic-cli --render
```

可选 profile：`generic-cli`、`claude-code`、`codex`、`generic-mcp`。CLI 只输出 profile、channels、`journal_schema` 和 `enforcement_level`，不输出本地 state 路径。`scripts/adapters/runtime/*.json` 是随 DRL 发布的宿主路由模板；它们应与 `python scripts/drl.py harness --harness <name>` 的 JSON 完全一致。宿主检测、真实 session ID 校验和 state 路径解析仍由 Python 实现负责；描述符缺失或非法时使用内置 `generic-cli` profile。

设置 `DRL_HARNESS` 可固定宿主，未指定时按活动会话信号选择，未知宿主回到 `generic-cli`。`--harness` 只预览指定模板，不修改后续进程。所有宿主默认在 `~/.drl/gateway` 和 `~/.drl/workbench/tasks` 保存状态。显式 `DRL_GATEWAY_HOME` / `DRL_WORKBENCH_ROOT` 优先，其次为 `DRL_STATE_HOME` 下的 `gateway` / `workbench/tasks`。如需复用旧案卷，请把两个组件变量分别指向原网关目录和原工作台任务目录；不自动迁移或合并数据。两角色须连接同一受控存储；私有状态和签名材料不放在可编辑的研究目录中。

所有 profile 的 `enforcement_level` 初始为 `advisory`。未知环境使用通用模板，CLI 和 MCP 按实际传输方式给出操作提示；会话 ID 的语法检查、角色权限、回执和超时策略一致。profile 中的 `channels` 只说明调用约定，不能替代宿主事件、journal 或 gateway receipt。

## Controlled Workbench：main 与 reviewer 必须分进程

新版推荐使用 `cworkbench`（RFC-0016 controlled workbench），不要把 main 和 reviewer 工具放进同一个默认进程：

```powershell
# 主代理终端：用户已明确选定 forensic 后才建案。PowerShell 以 UTF-8 传递 JSON。
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
$env:DRL_HARNESS = 'generic-cli'
$env:DRL_WORKBENCH_ROLE = 'main'
$task = '{"question":"核查原始公告的发布日期","mode":"forensic"}' |
  python scripts/drl.py cworkbench --call task_open --payload - | ConvertFrom-Json
if (-not $task.ok -or -not $task.task_id) { throw ($task | ConvertTo-Json) }
@{task_id=$task.task_id} | ConvertTo-Json -Compress |
  python scripts/drl.py cworkbench --call status --payload -
```

使用分步审稿时，主代理执行 `investigate`（并发取原件）→ 按需 `source_read` → `article_write`（当前 `base_revision` 及完整 `content`）→ `ground`（含 `packet`，检查 `review_ready`）→ `review_request`。见[取证、复审与交付字段](research-rounds.md)。将返回的原始 prompt 交给独立审稿会话，并绑定真实会话 ID。下例**只在独立审稿进程**执行；`$ticket` 来自本轮 prompt，`$audit` 是审稿人通读快照后独立形成的对象，包含 `verdict`、`summary` 和 `findings`，不是主代理预填的结论。

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
$env:DRL_HARNESS = 'generic-cli'
$env:DRL_WORKBENCH_ROLE = 'reviewer'
$env:DRL_REVIEWER_SESSION_ID = Read-Host 'Bound reviewer session ID'
$ticket = Read-Host 'Ticket ID'
@{ticket_id=$ticket} | ConvertTo-Json -Compress |
  python scripts/drl.py cworkbench --call review_read --payload -
# 审稿完成并确认已绑定后，独立提交一次：
$audit = Read-Host 'Audit JSON' | ConvertFrom-Json
@{ticket_id=$ticket; audit=$audit} | ConvertTo-Json -Depth 20 -Compress |
  python scripts/drl.py cworkbench --call review_submit --payload -
```

每次 `--payload -` 都从 stdin 读取一个 JSON object；`--call NAME` 只能调用当前角色允许的 operation。main 角色负责 `task_open`、`investigate`、`source_read`、`article_write`、`ground`、`review_request`、`review_bind`、`restart_round`、`status`、`publish`；reviewer 进程只能调用 `review_read` 与 `review_submit`。分步审稿时，控制器可用 `python scripts/drl.py cworkbench --bind TICKET SESSION_ID` 绑定独立审稿会话，或在 main 中调用 `review_bind`。两个绑定选项 `--bind` 和 `--host-bind` 走相同的权限检查和回执。绑定前读取与提交都立即返回 `REVIEWER_NOT_BOUND`。拿不到真实 ID 时保持待审，不用姓名、轮次或自行生成的值代替。仅靠切换环境变量不构成审稿独立性证明。

`publish` 是受控工作台的交付出口。工作台复核当前稿、证据包、回读、grounding、逐轮审稿和独立回源回执，再生成 Markdown 与 Word；`status.seal_accepted` 仅验证封签，正式取文件看 `completed=true` 和 `bundle.files`。旧 `start`、`lifecycle`、`admission` 流程仍可用于 legacy 诊断/兼容，但不能把 legacy task 或手工写入的报告当作新版 cworkbench publish 的 sealed artifact。

### 原生客户端配置

Claude Code 从项目目录运行以下命令。将示例中的 Python 和脚本路径换为本机绝对路径。

```sh
claude mcp add-json --scope local drl '{"type":"stdio","command":"/usr/bin/python3","args":["/opt/skills/deep-research-loop/scripts/drl.py","cworkbench"],"env":{"DRL_WORKBENCH_ROLE":"main","DRL_HARNESS":"claude-code"}}'
claude mcp list
```

Codex 在当前客户端的 `config.toml` 中配置 stdio 服务。Windows 可使用 `C:/...` 形式的绝对路径。

```toml
[mcp_servers.drl]
command = "/usr/bin/python3"
args = ["/opt/skills/deep-research-loop/scripts/drl.py", "cworkbench"]
env = { DRL_WORKBENCH_ROLE = "main", DRL_HARNESS = "codex" }
```

专用审稿客户端使用独立配置，将服务名改成 `drlrev`，角色改成 `reviewer`。两个进程的 `DRL_STATE_HOME` 须指向同一目录。Claude 项目级共享配置使用 `.mcp.json`，Codex 使用 TOML，Agent Plugin 分发清单使用 `mcp.json`。安装与发现规则见 [Claude MCP](https://code.claude.com/docs/en/mcp)、[Codex MCP](https://developers.openai.com/codex/mcp) 和 [Codex Skills](https://developers.openai.com/codex/skills)。

### 读取验收结果

`publish` 和 `status` 返回 `acceptance_scope=workbench-seal` 时，`seal_accepted=true` 表示稿件、grounding、审稿记录和本地回执链均通过核验。旧字段 `accepted` 在此范围内同义。CLI 和 MCP 仍返回 `delivery_status=unattested_draft`、`e2e_accepted=false`。

需要宿主交付证明时，先以外部受信任策略和 review 阶段回执核验审稿，再封签制品。delivery 阶段的独立回执还须绑定最终 manifest 和展示路径。运行 `gateway admit` 查看结果。缺少任一阶段证明时保持 `advisory`。测试套件只在临时目录模拟签发。

历史记录：Claude Code 2.1.285 测过 MCP 连接；Codex CLI 0.180.0 测过旧工具集。当前角色清单以 `cworkbench --self-test` 或 MCP `tools/list` 为准，主角色 10 项、审稿人仍为 2 项。共享 profile 是调用模板，并非完整工具清单。

## Host journal 与失败边界

```powershell
python scripts/drl.py hostjournal --input host.jsonl --schema auto --out receipts/host-events.jsonl
python scripts/drl.py hostjournal --input host.jsonl --schema journal --task-dir TASK
```

`hostjournal` 只把宿主原始记录投影为 `drl-host-events-v1` 事件，不声明 enforcement，也不替宿主补事件。可用 `--schema auto|generic|claude|codex|journal`，省略 `--input` 读 stdin，`--out` 保存 JSONL。旧 `admission` / `gateway admit` 的端到端宿主验证需要真实 journal；缺事件不能声称 `host-enforced`。新版 `cworkbench` 的 `publish` 验证当前版本对应的受控封签，不以旧 journal 文件为前提；成功只证明该发布通道，不替代宿主强制执行或独立 E2E 证据。`status.ok`、工具可用、单独的审稿 pass 均不等于 `publish.accepted`。

## Host bridge 的 web-open 失败信封

`scripts/research_host_bridge.cjs` 保留旧版 web-open failed envelope 的默认匹配行为，并允许受信任宿主在 `runOne({ ...adapters, webOpenFailurePatterns })` 传入额外正则列表（RegExp 或正则源字符串）。例如：

```js
const webOpenFailurePatterns = [/^TIMEOUT (?<url>https?:\/\/\S+)$/];
const { failedTransport } = require("./scripts/research_host_bridge.cjs");
const action = {capability: "web", payload: {open: [{ref_id: "https://example.org"}]}};
const failure = failedTransport("TIMEOUT https://example.org", action, webOpenFailurePatterns);
// {kind: "complete_web_open_failure", count: 1}
```

pattern 必须匹配完整 record；可用命名捕获 `(?<url>https?://...)`，或保持旧的 `[source JSON, URL: error]` 两捕获格式。只有每一个 requested `open` 都被一一对应地完整匹配时，`useful` 才改成 `failed`；部分记录、未知记录、混合成功、URL 不匹配和非 web capability 均保持原分类。配置在 dispatch 前校验，错误不会触发 host tool；一次 run 仍只允许一次 host invocation，不自动 replay。

## 从任意宿主启动受控审稿

需要一个不经聊天窗口重写的显示端时，在下列命令末尾加 `--reader --output final.html`，然后直接用浏览器打开该文件。这个离线阅读页显示封签稿的字面文本，不执行稿件中的标记，不加载外部资源。标题的 SHA-256 指向原稿字节，不是 HTML 文件哈希。此模式控制自己的阅读页，不宣称接管原生聊天界面。

需要直接交付文件时，在下列命令末尾加 `--output final.md`。父目录须已存在。控制器核验本轮票据及稿件字节后原子替换目标文件，审稿失败时保留已有文件。客户端可直接展示此文件，省去主代理重写稿件的步骤。

先在工作台选模式建案、取证、写稿并使 `ground.review_ready=true`。将 `TASK_ID` 替换为实际任务 ID。控制器与工作台须共用状态目录，勿重复申请票据。加 `--bundle` 返回两份受控成品及校验报告的 JSON 清单；不与 `--output` 或 `--reader` 混用。命令失败先查 `status`：退修处理 `pending_findings`，导出失败在修复后重试工作台 `publish`，会话中断且不能恢复时才 `restart_round`。

```sh
python scripts/drl.py controlled-review TASK_ID --adapter claude
python scripts/drl.py controlled-review TASK_ID --adapter codex
python scripts/drl.py controlled-review TASK_ID --adapter cli --base-url http://127.0.0.1:8000/v1 --model MODEL_NAME
```

Claude 路径启动专用 Claude Code 进程，使用指定的会话 UUID、空工具列表和私有标准输出。控制器核对返回的会话 ID，再代审稿人提交意见。纯 CLI 路径使用操作者选定的回环 Chat Completions 服务，控制器持有本次会话和工作台权限。两者均由控制器从工作台读取封签稿件，核对本次票据及内容摘要，再写入标准输出。宿主需要把这份输出直接用作交付内容。宿主如把输出作为聊天上下文并让主代理重新撰写答复，该答复经过了额外的生成步骤，需单独核验。

Codex 路径通过 app-server 创建独立线程，在 `turn/start` 之前绑定真实 `thread.id`。客户端须明确确认 `isolatedDynamicTools=true`，并确认只读沙箱和网络限制。模型在此线程内只能请求 `review_read` 和 `review_submit`。回环 Responses 服务可通过 `--base-url` 指定。已用 Codex 0.179.0 和临时本地模型端点验证工具发现与调用。原生聊天界面若另行显示或改写文本，需在该界面接入交付控制器并单独验收。

Claude Code 2.1.285 的文件交付实测使用临时用户目录和本地 Messages SSE 测试端点。通过 `controlled-review --adapter claude --output` 启动真实客户端，端点收到一次请求，工具列表为空。工作台核验本次审稿并完成封签，目标文件与冻结稿的 UTF-8 字节完全一致，命令的标准输出为空。

Codex 原生交付回归（`tests/test_native_codex_delivery.py`）使用真实 app-server 和本地 Responses 端点。连续三个模型请求均仅收到两个审稿工具；真实工作台完成读取、提交和发布。客户端最后生成的私有文本未写入交付文件或标准输出。文件只含冻结稿件。

**交付范围**：任意支持运行该命令的宿主都可以调用上述受控入口。`--output` 仅是附加的单文件或阅读页出口，双成品在 `bundle.files` 中；不带 `--bundle` 时也可通过工作台 `status` 读取清单。原生聊天 UI 并不因此自动受控；不得将 `DRL_HARNESS`、适配器名或这组测试当作整个宿主强制执行的证明。Claude 的 [Stop hook](https://code.claude.com/docs/en/hooks#stop) 决定是否继续回合，而非替换已生成的回复。

## 历史 RFC 的移植边界

| RFC | 需求 | 当前实现与验收边界 |
| --- | --- | --- |
| 0002–0004 | 审稿发现、来源回读、证据包闭包 | 文件与内容摘要可在 CLI 核验。涉及工具时序时，由 transcript adapter 解析宿主记录。 |
| 0005–0007 | 审稿交接、回读链、终稿版本绑定 | 公共入口统一校验稳定会话 ID。旧 RFC-0006 脚本保留原始 UUID 诊断，跨宿主调用走 `drl.py closure6`。 |
| 0008–0010 | 生命周期、宿主事件、最终准入 | CLI 可投影事件并核验案卷。受信任的签发端需另行部署，审稿和交付分别验收。 |
| 0011–0013 | 外部网关、受控入口和输出拦截 | 网关可通过 CLI、JSON-RPC 或 stdio MCP 调用。能否拦截宿主自身的最终输出，取决于宿主能力与交付凭据。 |
| 0014–0016 | 会话身份、冻结稿件、唯一交付出口、精简工具集 | 工作台提供快照、票据及分角色接口。受控入口统一负责会话绑定、审稿工具授权与封签稿交付。独立接入的客户端须分别配置角色与权限。 |

本次历史材料覆盖 RFC-0002 至 RFC-0016。历史 RFC 的原始验收记录保留在工作区。

## 平铺 SKILL.md 与 Agent Plugin 分发

直接把本目录作为 skill 使用时，入口是根目录 `SKILL.md`，相对路径解析到本目录，适合开发 checkout 与本地 CLI。作为 Agent Plugin 分发时，客户端会在根读取 [plugin.json](../plugin.json) 和 [mcp.json](../mcp.json)，只在 `skills/<name>/SKILL.md` 发现技能。当前平铺布局可提供 MCP，但不自动注册根技能；如需同时发现技能，在分发目录内提供 `skills/deep-research-loop/SKILL.md` 及其相对依赖，保留根 `scripts/drl.py` 入口或同步调整分发清单。本仓库的 `plugin.json` 使用 Agent Plugins 1.0.0 `$schema`，`mcp.json` 默认只启用 `drl` main stdio server。reviewer 不放进默认 MCP 配置，必须由独立 reviewer 进程设置 `DRL_WORKBENCH_ROLE=reviewer` 后单独启动。

主角色的 stdio 服务启动命令为 `python scripts/drl.py cworkbench`（不带 `--call`）；审稿人独立客户端仅配置同一命令的 `drlrev` 实例并在其进程环境设 `DRL_WORKBENCH_ROLE=reviewer`。分别检查 `initialize` / `tools/list`：main 不能看到 `review_submit`，reviewer 只看到 `review_read` 与 `review_submit`。这些是服务器内的操作名，实际工具前缀由客户端决定。

`plugin.json` 中的 `displayName`、`suggestedPrompts` 归入 `extensions["org.deep-research-loop.ui"]`；旧客户端如仅认顶层 UI 字段需调整读取位置。对应 [Agent Plugins 1.0.0 Manifest Schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) 和 [MCP Schema](https://agent-plugins.org/schemas/1.0.0/mcp.schema.json)。`mcp.json` 的 `${PLUGIN_ROOT}` 只由 Agent Plugin 客户端展开；平铺 checkout 直接运行 `python scripts/drl.py ...`，不要把 plugin placeholder 当作 shell 路径。
