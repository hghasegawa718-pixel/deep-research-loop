# Agent Reach 1.6.1 本地 Jina 入口补丁

上游 `agent_reach/channels/web.py` 的 Web 通道把读取地址硬编码为
`https://r.jina.ai/<url>`。Jina 项目在公开的 reader issue #1237 中说明
`jina.ai` 域名在中国大陆受到 DNS 污染，并建议 Reader 用户改用等价接口
`r.jinaai.cn`；本包在 2026-11-20 的实测也复现了全局入口 ConnectTimeout、
国内镜像 HTTP 200。

因此随包 wheel 仅改动 `WebChannel.read` 的入口选择：先请求
`https://r.jinaai.cn/<url>`；仅在连接、超时、SSL 或 URL 传输错误时再请求
`https://r.jina.ai/<url>` 一次。HTTP 4xx/5xx 与业务拒绝不触发回退；不读取
Cookie、令牌或浏览器 profile。wheel 版本号保持上游 1.6.1，`RECORD`、
`SHA256SUMS` 和本说明同步更新，MIT 许可不变。
