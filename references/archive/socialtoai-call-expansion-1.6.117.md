# SocialToAI 平台特定接口补全（1.6.117）

SocialToAI 的 237 个能力中有 110 个是平台特定 `call` 接口（标准 6 动作之外）。本轮把其中与表中缺口最相关的 7 个接入 `research_socialtoai.py`，仍默认只规划、不花钱，需用户自己的 `SOCIALTOAI_API_KEY`。

## 新增 gap

| gap | price_key | credits | 用途 |
| --- | --- | --- | --- |
| `zhihu_question_answers` | `zhihu.question_answers` | 2 | 按问题 ID/链接取前 20 个回答；匿名 API 在本机出口被 403 unhuman 挡住，这是授权补全 |
| `x_thread` | `x.thread` | 9 | 按线程内任一帖 ID 取根帖、作者续帖和其中回复，补 X conversation 边界 |
| `x_article` | `x.article` | 2 | 取 X 帖附带长文的标题、全文和计数 |
| `wechat_channels_live_replays` | `wechat_channels.live_replays` | 12 | 视频号账号直播回放列表（第一页，最多 48） |
| `tiktok_product_reviews` | `tiktok.product_reviews` | 2 | TikTok Shop 商品前 10 条买家评价（美国） |
| `xiaohongshu_product_reviews` | `xiaohongshu.product_reviews` | 12 | 小红书店铺商品第一页买家评价 |
| `weibo_likers` | `weibo.likers` | 2 | 最近约 50 个点赞账号的资料 |

## 通用 call 模式

```text
python scripts/research_socialtoai.py --call <price_key> --param KEY=VALUE --output-dir <目录> [--send]
```

`--call` 从随包 capabilities 快照按 `price_key` 精确解析，路径为 `/v1/call/<price_key>`。实测规划：`zhihu.question_answers` credits=2、`x.thread` credits=9、`weibo.likers` credits=2，`paid_calls=0`、`anonymous=false`、`complete=false`。

## 重要边界

`x.following` 端点是"某账号关注了哪些账号"（`username` 必填），**不是登录后的关注流时间线**。因此 `x_following_timeline` 继续映射为空元组，返回 `no_licensed_endpoint`，与 DataXAPI 的判断一致。不能用公开关注列表冒充登录后关注流。

这些都是授权补全，不是匿名突破。交付保留 `Data source: SocialToAI, fetched at <实际取数时间>`，单页样本不写成完整树。
