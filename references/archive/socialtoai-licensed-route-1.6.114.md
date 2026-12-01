# SocialToAI 授权补全路线（1.6.114）

这是**按次付费的授权数据服务**，不是匿名突破：不需要我们的登录态，但需要用户自己的 `SOCIALTOAI_API_KEY` 和额度。默认只做免密目录读取和请求规划，不调用收费接口。它补齐 DataXAPI 未覆盖或匿名路线到顶的部分平台。

## 线上免密证据

2026-11-20 通过公开免密接口取得，原始回执在 `assets/socialtoai-catalog-1.6.114/`（`key_used=false`、`paid_calls=0`）：

- `capabilities.json`：451839 字节，price_version `pv_0f22059fed3e`，237 个能力，每个带 `params`（含 required）、`credits`、`status`、`example_call`。
- `status.json`、`openapi.json`、`probe-report.json`：状态、路由合同与逐文件 SHA-256。

`capabilities/status` 无需 Key；`find/OpenAPI` 也无需 Key。失败调用不收费；成功的空结果可能收费（服务规则）。

## 覆盖的缺口（与本目标表相关）

| 缺口 | platform/action | credits |
| --- | --- | --- |
| 微信视频号评论 | `wechat_channels.comments` | 12 |
| 微信视频号子回复 | `wechat_channels.comments:replies` | 9 |
| 微信公众号文章评论 | `wechat.comments` | 12 |
| 小红书评论 | `xiaohongshu.comments` / `:replies` | 12 |
| 抖音评论/子回复 | `douyin.comments` / `:replies` | 2 |
| 知乎评论 | `zhihu.comments` | 2 |
| 快手评论 | `kuaishou.comments` | 2 |
| X / Instagram / Facebook / TikTok / YouTube / Reddit / B站 / 微博评论 | 各自 `comments` | 见 capabilities |

`capabilities.json` 共 18 个平台、237 个能力，其中 `wechat_channels`、`wechat`、`xiaohongshu`、`douyin`、`zhihu`、`kuaishou` 的 `comments` 均为 `available`。这是规划可用性，不证明账户余额或调用成功。

## 适配器

```text
python scripts/research_socialtoai.py --query "wechat_channels comments" --output-dir <目录>
python scripts/research_socialtoai.py --gap wechat_channels_comments --param "id=<公开视频ID或链接>" --output-dir <目录>
python scripts/research_socialtoai.py --gap wechat_channels_comments --replies --param "id=<视频ID>" --param "reply_of=<评论ID>" --output-dir <目录>
```

默认输出 `socialtoai-plan.json`：方法/路径/body、`credits` 与 `max_cost_credits`、幂等键、目录哈希、`licensed_route=true`、`anonymous=false`、`complete=false`。缺参数时 `incomplete`，不能发送。

只有用户自行设置 `SOCIALTOAI_API_KEY` 且显式 `--send`，才会向 `https://api.socialtoai.com` 发一次 POST。密钥只从环境读，不打印、不写文件、不进 URL；输出只保存脱敏响应。402（余额不足或超 `max_cost_credits`）停止，不重试；401 核对密钥，不重放。每页是独立计费调用，适配器不自动翻页，也不把单页写成全量树。

无 Key 的 `--send` 实测：`attempted=false`、`paid_calls=0`、`key_used=false`（回执 `assets/live-receipts-1.6.114/` 由测试覆盖）。测试中另验证密钥不出现在响应回执和结果 JSON 中。

## 与匿名路线的分工

匿名可达的部分继续用 DRL 现有适配器；SocialToAI 只在用户明确要求授权补全、且自行配置 Key 时使用。交付保留来源句：`Data source: SocialToAI, fetched at <实际取数时间>`。不把授权样本写成匿名结果，也不把有界样本写成完整树。
