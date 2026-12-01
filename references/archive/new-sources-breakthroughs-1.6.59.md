# 1.6.59 B站动态与专栏 WBI 评论

新增 `scripts/research_bilibili_wbi_typed_comments.py`：用公开 nav 密钥对 `/x/v2/reply/wbi/main` 签名，支持 `--type 1|11|12` 与 `--oid`，双排序并集加公共子回复页；不读取 Cookie 或登录态，原始响应与 SHA-256 逐页保存。

- 图文动态 oid=415253806：163 根 + 75 子 = 238 节点，提示 243。
- 专栏 cv10879485：4 根、提示 4。
- 再次深跑子回复端点遇到 `code=-352`，如实记录并停止，不把限流当成功。
- 公共阅读器对本轮 5 个国内站点入口全部 ConnectTimeout；高德、淘宝、京东仍为验证壳或搜索壳。

结果一律 `complete=false`。回执见 `assets/bilibili-typed-wbi-1.6.59/` 与 `assets/probe-receipts-1.6.59/`。
