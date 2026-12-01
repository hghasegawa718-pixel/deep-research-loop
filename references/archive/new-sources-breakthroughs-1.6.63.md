# 1.6.63 搜狗微信 UA 修复与逐类新证据

`research_sogou_wechat.py` 此前固定发送 `Chrome/126.0` 短版本 UA。本轮同一查询做请求头矩阵：旧 UA 稳定得到 5566 字节 antispider 页，完整桌面 `Chrome/131.0.0.0 Safari/537.36` 得到 33762/33486 字节真实结果页。已把 UA 改为当前完整桌面 UA，并集中到 `request_headers()`；新增离线测试锁定该请求头。修复后“人工智能”两页读到 20 条结果、10 条/页，原始页面与 SHA-256 保存在 `assets/live-receipts-1.6.63/sogou_wechat_fixed/`。`/link` 跳转仍 302 到 antispider，文章正文继续走百度 site: 路线。

同时复查了候选仓库 `WICKII/dianping-reviews-skill`：README 与 `SKILL.md` 明确要求扫码登录，`mtgsig` 由页面 JS 签名、`shopuuidencrypt` 会话绑定，Cookie 单独使用返回 403；因此不封装为匿名路线，仓库文本和 1.6.63 边界回执一并保留。

16 类的本轮新请求结果见 `references/final-audit-1.6.63.md` 与 `assets/live-receipts-1.6.63/manifest.json`。本轮没有新增全量树，所有样本仍 `complete=false`。
