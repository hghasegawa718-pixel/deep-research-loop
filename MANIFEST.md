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
若需要重装浏览器运行时，可运行 `scripts/research_agent_reach_setup.py`。

## 2026-12-20~21 侦探模式新增与文档整理

- `scripts/engine/research_provenance_trace.py`：失传媒体/物证溯源工具箱（`inspect` / `compare` / `wayback` / `sources` / `add` / `report` / `version`）；由 `scripts/drl.py detective ...` 路由，双包同步。
- `scripts/adapters/baidu/research_tieba_aiotieba.py`：贴吧只读适配器（aiotieba 4.8.4；`threads` / `search` / `thread`），配套 `tests/test_tieba_aiotieba.py`。
- `scripts/adapters/sohu/research_sohu_author_feed.py`：搜狐公开作者页 feed 捕获（CloakBrowser），滑块返回 `WALL_SLIDER`；旧 rVideo/旧播单边界属人工取证，不在该适配器内。
- `references/lostmedia-bilibili-fieldnotes.md`：领域档案，收纳平台接口边界与第二至第五辑 B站失传媒体案例（27条视频的蒸馏）；`README.md` 仅保留 Agent 工具编排与防呆索引，不再按日期追加研究日志。
- `scripts/INDEX.md` 重新生成（2026-12-21，319个脚本入口）；`references/INDEX.md` 增加领域档案入口。
- 回归：`tests/test_provenance_trace_detective.py` + `tests/test_tieba_aiotieba.py` 共15项通过；`drl.py detective version`、两适配器 `--help` 可用。

## 证据保全

精简档只在打包时排除 `live-receipts-*` 与未引用的历史归档；工作区
`~/.codex/skills/deep-research-loop/assets/live-receipts-*` 完整保留，未删除任何回执。
