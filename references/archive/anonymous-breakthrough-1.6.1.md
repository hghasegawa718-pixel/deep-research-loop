# 1.6.1 TikWM 当前出口下的 TikTok 评论窗口恢复

1.5.97 记录的是 tiktok-cli 本机出口的 WAF 边界；1.6.0 的负面探针则误用了不存在的 `/api/video/comments` 路径：代理对无 `url` 的请求返回 `url is required`，直连返回 403。TikWM 实际公开接口是 `POST https://www.tikwm.com/api/comment/list`，表单字段为 `url`、`count`、`cursor`、`HD`；视频详情是 `POST https://www.tikwm.com/api/`，同样用 `url`。当前封装的 `research_tiktok_comments.py --mirror-first` 已使用这些真实字段，因此不需要为这次变化改代码。

2026-11-19 在 `http://127.0.0.1:7890` 出口对视频 `7304809083817774382` 实测：10 页 × 30 条读到 290 根评；120 页 × 50 条、展开 100 个回复线程读到 2419 根评和 177 条回复，提示分别 2750 和 189，镜像游标耗尽且没有跳过游标。样本继续标 `complete=false`，平台提示只作覆盖线索。

证据：`work/social-platform-audit-20261119/tiktok-tikwm-url-1600/` 与 `work/social-platform-audit-20261119/tiktok-tikwm-deep-1600/`。这条路线不读用户 Cookie、登录态或浏览器 profile，也不绕过站点挑战；更换出口仍可能触发 WAF，读数不可回算为固定成绩。
