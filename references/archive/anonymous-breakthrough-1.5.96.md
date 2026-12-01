# 1.5.96 匿名突破：打包 x-cli 的 X guest 深时间线

2026-11-19 在本机代理出口复核 `x-cli 0.5.0`（AGPL-3.0，commit `ff9aa9e`，Windows/amd64）。发布 ZIP SHA-256 为 `97d249f4e690ba96a00b125c3d8a1bc13d3aba8c6928f3842d256291e4ef7834`，其中 `x.exe` SHA-256 为 `d2de422a7d7efd169d07fcdc59e2060392190874b81bb55db5d5881a2c61bb92`，与发布物 SBOM 一致。LICENSE、NOTICE、README 和 SBOM 均随包保存。

`x doctor` 实测：tier 0 syndication tweet、oEmbed 与 app-only trends 可用；syndication profile 当前限流；启用 `--guest` 后 guest GraphQL 可用，报告 499/500 配额。搜索、home、关注流、followers/following、书签等明确属于 tier 2，适配器不暴露这些命令，也不调用 `auth`。

`scripts/research_x_cli.py --mode timeline --handle OpenAI --guest --limit 100 --proxy http://127.0.0.1:7890 --output-dir <目录>` 线上读到 100 条真实公开帖文；随后提高预算到 500 条仍成功读到 500 条，全部 tier 1、surface s4，正文、作者、时间、互动指标和实体均保留。此前同一工具的匿名时间线约 19 条，当前 x-cli 用站点实时 `UserTweets` 操作 ID 沿 guest 游标取得 100 条。回执在 `work/social-platform-audit-20261119/x-cli-guest-2/` 与 `x-cli-guest-500/`。AGPL 对应源码包 `assets/x-cli/x-cli-0.5.0-source.tar.gz` 的 SHA-256 为 `a546ad90f5b9788ba52cc7ebeada6d79e68cd5228ee5daae55b8d93e6f20be8c`。

x-cli 输出的 `sources` URL 带站点签发的短时 token；适配器在写盘前把每个 URL 压到 scheme/host/path，证据中没有查询串凭据。命令摘要遮蔽临时数据目录，不写代理凭据。结果是公开有界窗口，`complete=false`；不把 100 条说成账号全部历史。

测试帖的 `tweet` 模式可由 tier 0 读取；`thread`/`replies` 遇到站点 relay/microdata 缺失或父帖删除时如实失败，没有伪造回复树。`search --guest` 返回明确要求 tier 2 session cookie 的错误，因此搜索仍按登录边界记录。
