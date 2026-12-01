# SocialToAI find 与搜索/时间线补全（1.6.116）

## 免密 find 复核

SocialToAI 的 `POST /v1/find` 无需 Key。本轮对表中缺口平台做免密查询，原始响应与 SHA-256 在 `assets/live-receipts-1.6.116/socialtoai-find/`，汇总 `socialtoai-find-report.json`（`key_used=false`、`paid_calls=0`）：

| 查询 | 结果 | 说明 |
| --- | --- | --- |
| douban | 0 | 无豆瓣接口 |
| dianping meituan | 0 | 无点评/美团接口 |
| amap baidu map | 0 | 无高德/百度地图接口 |
| tieba | 0 | 无贴吧接口 |
| taobao jd xianyu | 0 | 无淘宝/京东/闲鱼接口 |
| ctrip mafengwo fliggy | 0 | 无携程/马蜂窝/飞猪接口 |
| qq channel | 10 | 关键词误匹配：平台是 bilibili / telegram / wechat_channels，没有 QQ 频道接口 |

这些平台在 DataXAPI 和 SocialToAI 两条授权路线都没有端点，继续依赖匿名公开路线与接口级边界记录。不要因为 `find` 返回非零就宣称覆盖——要看结果里的 `platform` 是否真是目标平台。

## 新增 gap 映射

`research_socialtoai.py` 新增两类能力：

1. `--find <词>`：免密 POST `/v1/find`，输出原始响应、SHA-256 和结果投影，不发收费调用。
2. 15 个新的命名 gap，全部由随包 capabilities 快照解析、默认只规划：

| 类别 | gap |
| --- | --- |
| 搜索 | `wechat_search`、`wechat_channels_search`、`zhihu_search`、`weibo_search`、`douyin_search`、`xiaohongshu_search`、`tiktok_search`、`youtube_search`、`reddit_search`、`bilibili_search` |
| 账号内容 | `wechat_articles`、`x_user_posts`、`zhihu_user_answers` |

其中 `wechat_search` 对应用户表里的"微信搜一搜"：端点 `wechat.search`，12 credits，`params` 含必填 `query` 和可选 `sort/published_within/type/since/until`。实测规划回执：`status=planned`、`path=/v1/search`、`body={"platform":"wechat","query":...}`、`credits=12`、`paid_calls=0`。

`x_user_posts` 是公开账号的发帖列表，不是登录后的关注流，不能拿它冒充 X 关注流。

所有新 gap 仍是授权补全：`licensed_route=true`、`anonymous=false`、`complete=false`，需要用户自己的 `SOCIALTOAI_API_KEY`，默认不花钱。
