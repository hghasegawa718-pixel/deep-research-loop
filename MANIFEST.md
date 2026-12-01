# 交付与仓库分包清单（MANIFEST · v3.1.0）

本文件说明 `deep-research-loop` GitHub 仓库与 GitHub Releases 离线运行时包的分层边界。**仓库保留 100% 脚本、子代理定义、参考文档与测试，未删减任何功能脚本。**

## 目录与分层对照

| 路径 | 类别 | Git 仓库 | Release 运行时包 | 说明 |
|---|---|:---:|:---:|---|
| `SKILL.md` / `plugin.json` / `UNRESTRICTED.md` | 核心技能与插件清单 | ✅ | — | 3.1 研究循环主指令、插件配置与解锁引擎说明 |
| `agents/` | 子代理与宿主接口 | ✅ | — | `red-team-auditor.md` 独立红队盲审代理与 `openai.yaml` |
| `scripts/`（352 个文件） | 研究枢纽与适配器脚本 | ✅ | — | `drl.py` 21 命令枢纽及全部采集/一手源/定量/审计脚本（逐字节完整保留） |
| `references/`（584 个文件） | 研究方法与边界文档 | ✅ | — | 4 套研究模式、状态合同、搜索循环、边界矩阵与历史规范 |
| `assets/` 轻量脚本、契约与清单 | 运行时脚本/配置 | ✅ | — | `pw.mjs`、`kuaishou-amagi-runtime/run.mjs`、`douyin-abogus`、`SHA256SUMS`、目录注册表与补丁 wheel `agent_reach-1.6.1-py3-none-any.whl` |
| `tests/`（461 个文件） | 离线测试套件 | ✅ | — | 裸克隆直接全绿；解压运行时包后全量二进制校验用例自动激活 |
| `assets/agent-reach/` 大体积浏览器与工具链 | 预编译运行时归档 | `.gitignore` | ✅ | `cloakbrowser-windows-x64.zip`、FFmpeg、Node.js、OpenCLI 与离线 wheels |
| `assets/runtime-tools/` & `*-cli/*.exe` | 媒体与平台 CLI 二进制 | `.gitignore` | ✅ | Whisper ASR 模型、Tesseract OCR、`yt-dlp.exe`、`x.exe`、`fb.exe`、`tt.exe` |
| `vendor/scrapling-runtime/`、`vendor/curl_cffi*`、`node_modules/` | 预编译扩展与节点依赖 | `.gitignore` | ✅ | Windows 运行时扩展与 Amagi `node_modules` |

## 一键还原完整离线运行时

Release 附件名称：`deep-research-loop-runtime-win-x64-v3.1.0.zip`（随附 [`runtime-manifest.json`](runtime-manifest.json) 逐文件 SHA-256 校验表）。

```bash
python setup_runtime.py --repo hghasegawa718-pixel/deep-research-loop
# 或本地离线包：
python setup_runtime.py --from-file ./deep-research-loop-runtime-win-x64-v3.1.0.zip
```
