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

## 证据保全

精简档只在打包时排除 `live-receipts-*` 与未引用的历史归档；工作区
`~/.codex/skills/deep-research-loop/assets/live-receipts-*` 完整保留，未删除任何回执。
