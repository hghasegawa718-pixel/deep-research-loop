# deep-research-loop 交付清单 / MANIFEST

边界定义与 AWR 一致，详见 `agent-wholly-reach/MANIFEST.md`。本包要点：

| 路径 | 类别 | 完整档 | 精简档 |
|---|---|:---:|:---:|
| `SKILL.md` / `plugin.json` / `references/` / `scripts/` / `tests/` / `agents/` | 运行时与文档 | ✅ | ✅ |
| `vendor/`（scrapling-runtime / curl_cffi 等，精简档剔除 jedi/IPython/demo 等残留，许可证随附） | 运行时 | ✅ | ✅ |
| `assets/runtime-tools/`、`assets/public-archives/`、`assets/browser-bridge/`、`assets/tiktok-cli/` 等 | 运行时资产 | ✅ | ✅ |
| `assets/agent-reach/browser/cloakbrowser-*.zip`（约 536 MB） | 可重装运行时 | ✅ | ✅ |
| `assets/live-receipts-*`（约 1478 MB）及已验证零代码引用的历史 boundary/probe 归档、重复的 `assets/tiktok-cli-0.2.1/` | 历史证据/冗余 | ✅ | ❌ |
| `assets/cache/` / `.git*` / `.pytest_cache/` / `__pycache__/` / `*.pyc` / `*.bak*` | 本地缓存与开发残留 | ❌ | ❌ |

DRL 精简档不含 `.venv`（DRL 本身没有随包 venv；它复用 AWR 的环境或系统 Python）。
若需要重装浏览器运行时，可运行 `scripts/access/research_agent_reach_setup.py`。

## 2026-12-20~21 侦探模式新增与文档整理

- `scripts/engine/research_provenance_trace.py`：失传媒体/物证溯源工具箱（`inspect` / `compare` / `wayback` / `sources` / `add` / `report` / `version`）；由 `scripts/drl.py detective ...` 路由，双包同步。
- `scripts/adapters/baidu/research_tieba_aiotieba.py`：贴吧只读适配器（aiotieba 4.8.4；`threads` / `search` / `thread`），配套 `tests/test_tieba_aiotieba.py`。
- `scripts/adapters/sohu/research_sohu_author_feed.py`：搜狐公开作者页 feed 捕获（CloakBrowser），滑块返回 `WALL_SLIDER`；旧 rVideo/旧播单边界属人工取证，不在该适配器内。
- `references/lostmedia-bilibili-fieldnotes.md`：领域档案，收纳平台接口边界与第二至第五辑 B站失传媒体案例（27条视频的蒸馏）；`README.md` 仅保留 Agent 工具编排与防呆索引，不再按日期追加研究日志。
- `scripts/INDEX.md` 重新生成（2026-12-21，339个脚本入口）；`references/INDEX.md` 增加领域档案入口。
- **平台获取层对齐（2026-12-21）**：按“AWR=平台获取子集 / DRL=获取全套+研究引擎”补齐。50个AWR-only工具文件纳入DRL（23个获取适配器 + `awr.py`/`awr.ps1` + `agent_wholly_reach/` 核心模块 + `assets/wmn-data.json`）；25个DRL-only平台获取/解析/浏览器支撑文件回填AWR，并补齐AWR测试所需的`assets/public-archives/ctrip-comments-126481-source.json`（16.4MB公开归档）。纯研究/写作/证据综合脚本只留DRL。`scripts/sync_roots.py --check` 现同时审计共享漂移与AWR-only脚本缺失；当前DRL脚本339个、AWR脚本321个。另清理DRL根目录3个未被引用的MJS重复副本（AWR已有嵌套同名正本），并移除AWR核心包2个`.bak`备份文件，不计作工具。
- 回归：`tests/test_provenance_trace_detective.py` + `tests/test_tieba_aiotieba.py` 共15项通过；`drl.py detective version`、两适配器 `--help` 可用。
- **防呆补充（2026-12-21）**：README/SKILL 固化“B站视频双通道硬规则”（逐帧/高频抽帧逐张看图 + 独立音频转写+时间码对齐）；DRL README/SKILL/研究模式预设固化“开工前先问用户选模式、换线必须报告原因并由用户确认”。
- **红队闭环闸门（2026-12-21）**：README/SKILL/研究模式预设/`agents/red-team-auditor.md` 固化为强制流程——先过数据充分性闸门（原件、逐句可溯、一手源、竞争假说、反证/负面回执、机械质检、packet）；红队 `pass` 仅在无未解决 BLOCKER/MODERATE/MINOR_EVIDENCE 时成立；每轮审计后必须开展新一轮调查、升版并开新的红队轮次（不覆盖旧审计），循环直到无可挑剔；未过闸只能标 `red_team_pending`/`blocked`，主代理不得自签通过。

- **实体解析/别名桥闸门（2026-12-21）**：README/SKILL/红队agent/对抗验证文档新增“撞名为默认假说”：同名≠同人、账号互链≠项目归属；直接身份桥缺失时并列same-person/collision，未证明的桥不得用high/confirmed，红队pass仅绑定已审实体映射与修订，新证据挑战未审桥必须重开调查轮。

- **最终交付长文闸门（2026-12-21）**：README/SKILL/研究模式/对抗验证/red-team agent 固化——最终交付是 `research_manuscript.py` 装配的可发布长文，不是packet/回执/聊天摘要；长文须有完整论证链与章节结构。红队主审整篇全文（packet仅索引），输出逐章论证图/`manuscript_audit`；没成稿=not_ready，pass绑定长文修订与哈希且open logical gaps=[]；每轮后重写长文再开新红队。

- **红队prompt最小化（2026-12-21）**：README/SKILL/红队agent明确——派红队只给最终长文、证据入口与输出格式；禁止只给packet、禁止列F01–F07式指定考点或把主代理怀疑点喂给它；多轮给新版完整长文重审。红队唯一任务是开放判断整篇证据链是否严谨、环环相扣，不受清单限制。

## 证据保全

精简档只在打包时排除 `live-receipts-*` 与未引用的历史归档；工作区
`~/.codex/skills/deep-research-loop/assets/live-receipts-*` 完整保留，未删除任何回执。
