# 1.5.42 匿名多平台评论与 X 深层游标

## Adlicio 公开评论 BFF

Adlicio 的公开工具页调用同源 `POST /api/tools/<tool>`，无需登录、账号或邀请。适配器 `scripts/research_adlicio_comments.py` 发送单个公开帖子 URL，读取返回的评论数组。支持 `instagram`、`tiktok`、`youtube`、`facebook` 的 comment-viewer，以及 `reddit`、`x` 的 viewer。

线上实测（2026-11-18，经本机代理）：

| 平台 | 测试对象 | 实际读取 | 平台提示总数 | 回复 |
| --- | --- | --- | --- | --- |
| Instagram | `DfajF1zvsbl` | 95 | 14705 | 29 |
| TikTok | `7304809083817774382` | 497 | 3026 | 0 |
| YouTube | `LF9sd-2jCoY` | 100 | 804 | 0 |
| Facebook | NASA 公开帖 | 80 | 未给出 | 0 |

这是目前 Instagram 匿名评论的最大真实样本，且含 29 条回复。服务自己声明只展示窗口，`hasMore` 与 `totalComments` 是线索；适配器一律 `complete=false`，不声称完整树。没有读取用户 Cookie、登录态或 profile，也没有绕验证码。

## anonTweet 深挖与游标修正

同一帖子 `2032649981690261684` 继续翻页，30 页读到 173 条唯一回复，第 13 页起返回空批次但仍给出新游标。适配器现在遇到空批次就结束，不再空转；`AI safety` 搜索 20 页读到 400 条唯一推文且仍有游标。二者仍是有界第三方窗口。

## 仍未解除的边界

X 登录后关注流和受保护推文、Instagram 原生会话与远端剩余评论、小红书原生 API 验证码与深层回复、微博窗口外评论、Tumblr 裸短链验证、TikTok 地区出口与匿名窗口上限、各平台完整回复树仍需登录、验证或干净出口。本轮继续搜索并以公开匿名路线实测，未采用人工介入。
