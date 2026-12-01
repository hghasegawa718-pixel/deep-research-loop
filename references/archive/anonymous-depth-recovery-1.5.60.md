# 2026-11-18 TikTok 镜像分页改进（1.5.60）

约束：匿名、公开、无需人工操作；不读用户 Cookie/令牌/profile，不绕验证码或地区限制。

TikWM 公共镜像的 `/api/comment/list` 对 `count=30/50/100` 的实测分别为 30/50/50 条，单页上限是 50。`research_tiktok_comments.py` 原先校验上限 30、默认 20；现改为校验上限 50、默认 50。

同一视频 `6718335390845095173` 的线上对比：

- 30 条分页：3672 条真实根评，提示 4890，约 75%。
- 50 条分页：4494 条真实根评，提示 4900，约 92%，没有中断或跳过的游标。

这减少了请求次数并扩大匿名窗口，但仍是有界样本；本次未请求回复，`complete=false` 保留。没有登录、签名、验证码绕过或出口轮换。

证据：`work/social-platform-audit-20261118/tiktok-page-size-1560.json`、`tiktok-count50-candidate-1560/tiktok-comments-result.json`。
