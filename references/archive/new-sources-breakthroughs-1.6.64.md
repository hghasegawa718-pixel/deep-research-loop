# 1.6.64 新增边界证据

本轮没有新内容路线通过验收，继续如实记录失败边界：知乎问题评论在 Tardis referer、同源匿名会话和 Tardis 问题镜像三种变体下都不可读；大众点评移动评论为扫码登录墙，`ugcdetail` 返回 406 验证；高德两个详情入口都是处罚/脚本壳；携程 ask 三种路由统一落到验证页；马蜂窝四种路由统一返回 202 探针壳；Jina 当前出口 ConnectTimeout。

QQ 频道取得一条更精确的结论：响应中的 `attchInfo` 确实是分页游标，但在仍在线的帖子上页面同源重放返回 `retcode=150 [oidb] no privilege`；此前 14/30 的差异来自已删除帖子的历史快照。详见 `references/final-audit-1.6.64.md` 与 `assets/live-receipts-1.6.64/manifest.json`。
