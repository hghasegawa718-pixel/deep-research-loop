# 1.5.21 十二平台缺口复核（第二部）

| 平台 | 本轮新增证据 | 结论 |
| --- | --- | --- |
| 微博 | `weibo-deep-1000-1518`: 11013 根 / 848 回复 / 576 子评，提示 13646 | 公开 AJAX 窗口接近全量，更深层 NEED_LOGIN |
| YouTube | `youtube-deep-1000-1518`: 108 条评论（此前 8 条） | 提高预算可显著扩展公开样本，仍是有界树 |
| B站 | `bilibili-union-child50-1518`: 376/378 节点 | 50 子页无新增，2 节点不在匿名窗口 |
| TikTok | 60 页上限内新加坡出口短跑 59、深跑 883 | 订阅备用出口全部失效，仅保留当前出口 |
| 小红书 | Jina 阅读器返回登录页；原生 API NeedVerifyError | 登录墙不变 |
| Instagram | Crawlfeed 免账号入口带 Turnstile；官方匿名 API login_required | 不绕验证码，仍用授权服务路线 |
| Facebook | Jina 可读公开评论样本，reply permalink 只剩登录页 | 回复树需登录 |
| Reddit | 归档并集 42 唯一评论，limit=1000 不增加 | 快照上限 |
| 抖音 |  yt-dlp 需 fresh cookies；即使从临时匿名浏览器注入 s_v_web_id 仍失败 | 视频用已封装浏览器签名路线，评论用 web API 样本 |
| X | Jina 可读公开主页时间线；搜索跳登录 | 关注流/受保护推文仍需登录 |
| Tumblr | 裸短链 404/验证页；规范 `<blog>/<post_id>` 可读 | 短链路线保留解析回退 |
| 贴吧 | 公开主题与有界楼中楼 | 独立浏览器仍可能验证码 |

所有结果 `complete=false`；本轮没有读取用户 Cookie、登录态、令牌或浏览器 profile。
