# 1.6.119 抖音与红书回复树的公开 Actor 契约

匿名读取 Apify 公开 actor metadata/build API 得到的第三方契约证据，原件与 SHA-256 在 `assets/licensed-reply-actors-1.6.119/`。本轮没有 token、平台 Cookie、登录态或付费调用，也没有把这些候选写成已验证的全量树。

| 平台 / actor | 关键公开字段 | 证据 SHA-256 | 边界 |
| --- | --- | --- | --- |
| 抖音 `maximedupre~douyin-comments-scraper` | README 明写 `threaded replies` / `parent-child relationships`；inputSchema 有 `includeReplies`、`maxRepliesPerComment`、`commentOrder` | `9dd8b8b3eb7b7b7a691e36db9da510d2e0ae7d1c951812c4bf0655894ee27248` | 无抖音登录要求；但 inputSchema 自己说明访客在图文帖看到的评论更少、遇到登录提示即停。 |
| 小红书 `unitbytes~xiaohongshu-rednote-comments-scraper` | README 明写 cookie-free nested replies；inputSchema 接受裸 note URL、24 位 note ID、`xsec_token` 链接 | `84067277e5b4a0fb6baebef38dba81f9590205cd384f44aeeb82f57dbe480032` | 公开标题含 `$2`，按量/价格以 actor 当前页面为准；实际父子字段需回稿核对。 |
| 小红书 `parseforge~rednote-comments-scraper` | inputSchema 的 `includeReplies=true` 明写每行回复链接到父级，并带 `replyCount` | `a299e1a1f6f4faaa51b5dd7414779389ad9b4be9e546a90d56f84abe85ad49b1` | 只返回平台展示的前 3 条回复；免费用户限 10 items。不能当完整回复树。 |

## 规划命令

```text
python scripts/research_apify_actor.py --actor maximedupre~douyin-comments-scraper   --payload-json "{"postUrls":["<公开视频URL>"],"includeReplies":true,"maxRepliesPerComment":50}"   --output-dir writer/apify-douyin-replies-first

python scripts/research_apify_actor.py --actor parseforge~rednote-comments-scraper   --payload-json "{"noteUrls":["<公开笔记URL>"],"includeReplies":true}"   --output-dir writer/apify-xhs-replies-first
```

默认只写计划；用户自行开通 Apify、确认计费并设置 `APIFY_TOKEN` 后才可加 `--send` 执行一次。即使回稿带 parent/reply 字段，仍须与平台提示总数和去重后节点数核对，继续标 `complete=false`。Actor 宣称的匿名能力不等于本插件已完成匿名全量抓取。

红书匿名原生 API 的 `NeedVerifyError`/406、抖音子回复端点超时和点击展开的登录层没有因这些候选而解除；这一版只把可继续核验的授权补全路线与准确边界放进插件。
