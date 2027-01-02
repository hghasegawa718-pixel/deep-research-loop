---
name: deep-research-loop
description: "深度研究、技术综述、事实核查、尽调、舆情和公开史料溯源。新研究先确认模式，续案先 status；建案后按工作台 workflow 取证、复核、独立盲审与发布。普通链接查阅转 agent-wholly-reach；技能维护不建案。"
---

# Deep Research Loop｜研究工作台

只找链接、读帖、导出公开数据用 `agent-wholly-reach`；排错、审计、维护不建案；形成研究结论、比较或报告走本工作台。

## 硬性流程
- 每个任务先跑 `python -B awr.py doctor`（也可 `python -B scripts/drl.py preflight`）；任一 required 项失败先修复重跑，未通过时业务命令会被 preflight 拦。DSH Go 宿主是 linux/arm64 rootfs。
- 新研究先选模式：`forensic` / `academic-tech` / `due-diligence` / `opinion-quant`（可组合，可加 `detective`）；`task_open` 保存任务 ID、模式、范围。续案、恢复先 `status`，不重建案卷。
- 每步看 `workflow.output/action/gaps/stop_count`；`progress_only` 只报进度，`review_only` 只审稿；只按 `release_verified_bundle` 交付；聊天结论、表格、附件同样受约束。
- 取证：`search` → `investigate`（区分 required/exploratory）→ `source_read`；必要时 `artifact_submit` 绑原件。索引只兜底找链接，不算原件或匿名站内成功。
- 写作：必需缺口清零后 `article_write` → `ground`；主张绑来源、原句、定位，列竞争解释、反证、局限；`review_ready=true` 才送审。
- 独立盲审：`controlled-review`，或 `review_request` → `review_bind` → 独立会话 `review_read` → `review_submit` → `status` → `publish`；不重复票据、不自签、不猜会话；退修订正后升版重跑 `ground` 再审。
- 发布：核 `publish`/受控 `--bundle`：`completed=true`、`seal_accepted=true`、`delivery_blocked=false`，且 md/docx/verification 齐全；只发该包；无独立审稿条件保持待审。
- 选脚本先跑 `python -B capabilities/plan.py route --text "任务短句"` 或结构化 `plan`（不联网）；只执行 `next_steps`，`show --path` 核依赖、验收、失败分支；`--have` 只填已观察类型；互斥组只取一个；结果够用即停；审计失败停。详见 [ROUTING.md](capabilities/ROUTING.md)。
- 豆瓣等平台遇 `need_permission`/登录/验证/限流/付费：记录边界后按下方「反爬与多源调度」继续匿名访客 Cookie、移动端/嵌入页、公开索引/镜像、渲染等回退，保留 attempts 与失败回执；全部失败才记 `stop_reason` 并保留 partial；已存原件可离线核验。
- 信号：`clarify` 补上下文；`waiting_input` 看 `missing_options`；`manual_gap`/`recheck_required` 记缺口；普通失败用 `--failed NEED=PATH`；`blocked_by_facts` 停该对象。

## 回合约束
- `investigate` 每批 2–8 个不同公开 HTTPS 原件，至少 1 个 `web` + 1 个 `primary`/`platform`；`FETCH_INCOMPLETE`/`notify_user_now`/复取失败先向用户报失败数、来源、归档、下一步。
- `search.plan.awr` 只收 1–40 条成功回执（URL/标题，`external_unverified`、`evidence=false`）；partial/受阻/混停止来源不能删字段变成功。
- `ground.packet` 按 [研究回合合同](docs/research-rounds.md)：逐句主张、真实引用、至少两个来源、3–5 假说、反证、信息增益、`mode_evidence`；数值可复算；同名实体逐跳核实；只有摘要就明确限度。
- 交接只给案号/轮次/版本/阶段/有效原件/缺口/失败码/下一步。接入：`python -B scripts/drl.py harness`；MCP 用 `cworkbench`，无 MCP 用 `cworkbench --call ...`；禁改回执或签发结果。

## 反爬与多源调度
`PLATFORM_BLOCKED`/`LOGIN_REQUIRED`/captcha/429/空壳页不得直接放弃：记录边界后继续匿名访客 Cookie、完整头、移动/嵌入页、公开索引/镜像、渲染代理、浏览器渲染、内置爬虫、二手源；全部失败才写 `stop_reason`，保留 partial。
- `fetch_with_bypass` 失败后走 `bypass_kernel.anti_bot_fetch`，`classify_anti_bot_wall` 按墙型选链：
  - Cloudflare/Turnstile/captcha：Scrapling solve → CloakBrowser → Crawl4AI → browser render → Jina
  - DataDome/PerimeterX/Akamai：curl-impersonate → Scrapling → CloakBrowser → Crawl4AI → browser render
  - js_shell：Crawl4AI → Scrapling → CloakBrowser → browser render → Jina
  - login：curl-impersonate → Scrapling → CloakBrowser → Crawl4AI → Jina
  - 429：curl-impersonate → Jina → fetch_fallback；region：egress_route → Jina → fetch_fallback；api_signature：browser_render → Scrapling solve → CloakBrowser → Crawl4AI
- 结果写 `bypass.anti_bot`（category/plan/attempts/via/text）；按实际来源标注，不伪造成功。
- 平台自动回退、`target` 模式遇墙继续其余路由、union 单 provider Stop 不终止其余，已由调度器实现。
- 可选运行时维护：`python -B scripts/setup_antibot_runtimes.py --check` 或 `--install`（xvfb / Patchright Chromium / nodriver / scrapper-tool，清单 `references/antibot-runtime.json`）；缺失层自动降级。

## 运行时与视频
- `python -B setup_runtime.py --check`；版本看 doctor。通用运行时按当前 OS+CPU 安装，缺失不伪造成功，不静默改 PATH。
- ASR/OCR 需 ffmpeg/ffprobe/whisper-cli + 校验模型 / tesseract 语言包；Linux ARM64 whisper 在 `assets/runtime-tools/asr/whisper-linux-arm64`，Windows x64 看 [ASR 来源](assets/runtime-tools/asr/ASR-SOURCES.md)。缺依赖保留 `MISSING_DEPENDENCY`/`UNVERIFIED`。
- `yt-dlp` 用 `python -B setup_runtime.py --install-yt-dlp`；`runtime_facts` 要实测，`--have yt-dlp` 无效。搜索用 `research_youtube_video.py`，下载用 `research_video_ytdlp.py`；遇墙走多客户端、嵌入页、索引回退，全部失败才报；字幕/元数据不等于理解视频。
- 平台与资产见 [docs/runtime-platforms.md](docs/runtime-platforms.md)。

## 结构
`drl.ps1` → `scripts/drl.py` → 工作台与 `scripts/tools/`；`scripts/engine/` 分析、`scripts/adapters/` 来源、`scripts/runtime/` 共享实现；`vendor/`、`assets/`、`tests/` 不参与选路。
- [来源和失败分支](docs/adapter-audit/current/workflow.md) · [逐脚本索引](capabilities/SCRIPT_CATALOG.md) · [脚本规划合同](capabilities/README.md) · [历史长文回退](references/self-written-longform-fallback-1.6.375.md)
