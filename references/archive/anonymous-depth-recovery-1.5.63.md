# 1.5.63 Nitter 匿名 X 路线恢复与 Instagram 边界

2026-11-18 实测。约束不变：不登录、不读取 Cookie/令牌/profile、不绕验证码或机器人检查、不轮换身份；所有结果 `complete=false`，平台提示数只作线索。

## 新能力：Nitter 公共镜像

`scripts/research_nitter_public.py` 用匿名 GET 读取公共 Nitter 页面与 RSS，只跟随站点公开的 `Load more` 游标；逐页保存原始响应、哈希、游标和停止原因。

| 路线 | 命令 | 实测 |
| --- | --- | --- |
| HTML 搜索 | `--mode search --query OpenAI --pages 3 --proxy http://127.0.0.1:7890 --insecure-tls --output-dir <dir>` | 3 页、78 个唯一推文 ID |
| HTML 搜索游标探针 | 同上，`--pages 5` | 5 页、138 个唯一推文 ID |
| HTML 时间线 | `--mode timeline --handle NASA` | 20 条时间线项，带下一页游标 |
| RSS 时间线 | `--mode timeline --handle NASA --format rss --instance nitter.mizuki.st` | 20 条 RSS item |
| HTML 中文搜索 | `--mode search --query 人工智能 --pages 1` | 26 个唯一推文 ID，补上 FxTwitter 中文索引未命中的场景 |
| HTML 单帖 | `--mode status --handle Space_Station --post-id 2122946642727079966` | 8 个唯一状态 ID：主帖 1 条 + 有界回复 7 条 |

`--insecure-tls` 只用于本机拦截代理。启用时回执写 `proxy_tls_verification_disabled=true`；直连时不传该参数。代理字符串不接受 userinfo，凭据不会写入回执。

实例状态：

| 实例 | 结果 |
| --- | --- |
| `nitter.mie.foundation` | HTML 时间线、搜索、游标和单帖可用；一次时间线探针返回 429 |
| `nitter.mizuki.st` | HTML 机器人检查；RSS 时间线 20 条可用 |
| `nitter.jaydenha.uk` | RSS 时间线 20 条可用 |
| `nitter.netbub.com`、`nitter.kareem.one` | 403 或 429 |
| `nitter.pp.ua` | SSL EOF |
| `nitter.tiekoetter.com` | 机器人检查 |
| `xxcancel.com` | 无时间线项 |

适配器把 429 记为 `RATE_LIMITED`、把机器人检查记为 `BOT_CHECK` 并停止，不自动换实例或身份。`complete=false` 保留：公共镜像无法证明隐藏、删除或限流内容不存在，游标窗口也可能结束。

## Instagram 边界证据

`research_video_ytdlp.py --mode comments --proxy http://127.0.0.1:7890` 在公开帖上读到 10 条匿名评论，页面提示 14721；`?__a=1&__d=dis` 仍返回登录墙，没有嵌套回复树。该结果只作为有界样本，不能写成完整评论。

证据目录：`work/social-platform-audit-20261118/nitter-adapter-1563/`、`nitter-rss-1563b/`、`nitter-deep-1563/`、`nitter-chinese-1563/`、`nitter-status-1563/`、`nitter-installed-verify-1563/`、`instagram-ytdlp-1563/`；汇总 `work/social-platform-audit-20261118/nitter-breakthrough-1563.json`。
