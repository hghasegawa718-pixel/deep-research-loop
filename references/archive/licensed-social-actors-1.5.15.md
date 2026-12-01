# 1.5.15 用户自备密钥的公开数据 Actor 候选

这些是第三方公开数据服务候选，不是插件随附凭据，也不代表本轮已线上调用成功。只有用户自行开通服务并提供环境变量 `APIFY_TOKEN` 时，才用包内 `scripts/research_apify_actor.py --actor <owner/name 或 owner~name> --payload-json <JSON> --output-dir <dir>` 规划，确认后加 `--send` 执行一次。适配器不打包、不打印密钥，也不自动重试。

| 平台 | Actor | 公开说明中的输入与边界 |
| --- | --- | --- |
| TikTok | `stanvanrooy6/tiktok-comments-scraper` | `{"urls":["<video>"],"maxCommentsPerVideo":0,"includeReplies":true,"maxRepliesPerComment":0}`；说明为匿名无 Cookie，`maxRepliesPerComment=0` 用于完整回复线程；评论总数含已删除/隐藏，返回行数会略低。 |
| Instagram | `scrapewise/instagram-comments-scraper` | `{"postUrls":["<post>"],"maxComments":500}`；说明为无登录，仅顶层评论，访客看不到回复，`replyCount` 只作线索。 |
| Instagram | `automly/instagram-comments-scraper` | `{"postUrls":["<post>"],"resultsPerPost":500}`；说明为无登录、按新到旧取顶层评论。 |
| Facebook | `foxlabs/facebook-post-comments-scraper` | `{"posts":["<post>"],"maxCommentsPerPost":50,"order":"all","includePost":true}`；说明为无登录、按 Facebook 访客顺序分页，含反应分解与回复深度。 |
| Facebook | `haketa/facebook-comments-scraper` | `{"postUrl":"<post>","maxComments":0}`；说明为无登录纯 HTTP 深分页，`depth`/`isReply` 字段可重建局部树。 |
| Instagram | `publicsignallabs~instagram-comments-replies` | `{"media":["<post>"],"includeReplies":true,"resultsLimit":100,"repliesLimit":100,"maxPages":10}`；公开 inputSchema 明确有 `includeReplies` 和父/子关联，无登录；按量计费，免费运行禁用回复。详见 [1.6.118 Instagram 回复树](instagram-reply-tree-1.6.118.md) 与 [1.6.119 抖音/红书回复树](licensed-reply-actors-1.6.119.md)。 |

| 抖音 | `maximedupre~douyin-comments-scraper` | `{"postUrls":["<post>"],"includeReplies":true,"maxRepliesPerComment":50}`；公开 README 与 inputSchema 明写 parent-child 回复，无登录要求；访客图文帖仍可能遇登录提示。 |
| 小红书 | `parseforge~rednote-comments-scraper` | `{"noteUrls":["<note>"],"includeReplies":true}`；回复链接到父级，但每条只取平台展示的前 3 条，免费用户 10 items。 |
| 小红书 | `unitbytes~xiaohongshu-rednote-comments-scraper` | `{"mode":"comments","startUrls":[{"url":"<note>"}]}`；公开 README 称 cookie-free 嵌套回复。 |

这些候选补的是匿名公开路线读不到的整段评论与回复，不改变插件“不读用户 Cookie、登录态或 profile”的约束。没有用户密钥时保持 `api_key_missing`，不宣称覆盖；有密钥后仍须逐条核对服务实际返回与平台提示总数，结果继续标 `complete=false`。
