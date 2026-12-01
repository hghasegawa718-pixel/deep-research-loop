# 1.5.20 十二平台缺口复核

本页只记录本轮实际返回与可复用路线。所有评论/回复适配器仍标 `complete=false`；平台提示总数仅作线索。

| 平台 | 本轮实测 | 仍有边界 |
| --- | --- | --- |
| 抖音 | 5 根 + 1 内嵌子回复，提示 6；独立 reply endpoint 60 秒仍超时 | 未读到的子回复不伪造 |
| 小红书 | 匿名 DOM 滚动 15 步仍 10 根 + 10 子；页面显示“登录查看全部评论内容”；原生 API 直连/代理均 NeedVerifyError | 深层回复与原生会话登录墙，不绕验证码 |
| 贴吧 | aiotieba 可读公开主题和有界楼中楼 | 独立浏览器可能遇百度验证码 |
| B站 | WBI 双排序 20 页 + 20 子页：172 根 + 204 子 = 376/378 节点 | 2 个节点未在公开窗口出现 |
| 微博 | PC AJAX 双排序各 100 页：2144 根、203 回复、96 子评 | 13646 提示总数下更深层 NEED_LOGIN |
| X | 公开搜索/时间线/conversation 可用；中文 miss 有公开索引回退 | 关注流和受保护推文需登录 |
| YouTube | 搜索、元数据、有界评论/回复可用 | 完整树不保证 |
| TikTok | 新加坡出口镜像恢复：短跑 59 条、深跑 883 条 | 镜像窗口会耗尽；出口地区限制仍会因 IP 变化出现 |
| Tumblr | `<blog>/<post_id>` SSR 与站内 apiFetch notes 可读；裸短链在 Jina 返回 404/验证页 | 私密博客与完整嵌套树 |
| Instagram | 公开 embed 元数据可读；`i.instagram.com` 返回 `login_required`/`status=fail` | 评论与原生会话登录墙 |
| Facebook | tier0 10 条评论含反应分布；Jina 公共阅读器回退取回可见评论文本和 3 个 reply id | tier1 要求已登录 Cookie，不读取 |
| Reddit | Arctic Shift + PullPush 归档并集可读；直接 `.json` 本轮直连超时、代理 403 | 归档非实时完整树 |

证据目录：`work/social-platform-audit-20261117/retries/` 中 `xhs-native-direct-1518`、`xhs-native-proxy-1518`、`xhs-dom-scroll-1518`、`tiktok-sg-recheck-1518`、`tiktok-sg-deep-1518`、`weibo-deep-100-1518`、`bilibili-union-deep-1518`、`douyin-reply-retry-1518`、`public-reader-fb-1518`。
