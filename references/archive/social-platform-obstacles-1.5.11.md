# 1.5.11 平台缺口回退记录
生成时间：2026-11-17。所有路线保持只读、匿名、不读取用户 Cookie/登录态/浏览器 profile，不绕验证码，不把有界样本写成完整评论树。

## TikTok：评论镜像回退
代理出口落新加坡时，`https://www.tiktok.com/api/comment/list/` 返回非 JSON，被适配器记为 `INVALID_UPSTREAM_RESPONSE`。现新增 Tikwm 公共只读镜像回退：`https://www.tikwm.com/api/comment/list`，输入仍为公开视频 URL，无凭据。
线上实测视频 `7566511546436685087`：原生接口失败；镜像 `code=0`，`total=1`，返回 1 条真实中文评论正文、作者与时间。回执在 `work/social-platform-audit-20261117/retries/tiktok-tikwm-live/`。
`result.route=tikwm_public_mirror`，`mirror.pages` 保留 HTTP 状态、字节数和 SHA-256；`complete=false`。同一适配器在原生评论失败时还调用 `https://www.tikwm.com/api/` 读取详情，实测取得视频标题、地区 US、时长、播放/赞/评/分享数与作者；官方 `https://www.tiktok.com/oembed` 在代理下返回 86223 字节 HTML 页面而不是 JSON，因此不作为可用元数据路线。镜像没有公开子回复接口，继续不伪造嵌套树。

## Instagram：公开 embed 元数据回退
yt-dlp 对测试帖 `DfzQCOGkoWh` 与 `DTQ1lQDEnqv` 返回失败/无评论；公开 embed 页 `/p/<shortcode>/embed/captioned/` 与 `/embed/` 可读。新增 `research_instagram_embed.py`：用简单 `Mozilla/5.0` UA 与可选显式代理读取公开 embed HTML，解析 `data-media-id`、`data-owner-id`、媒体类型、账号名和预览图；预览 URL 去掉查询参数中的令牌/签名。
线上实测 `DfzQCOGkoWh` 返回 `owner=ysklimited`、真实 media id，`comments=[]`、`comments_status=no_comments_in_public_embed`、`complete=false`。回执在 `work/social-platform-audit-20261117/retries/instagram-embed-adapter-live3/`。
`/p/<id>/?__a=1&__d=dis` 返回 404，embed 页面不暴露评论/回复；第三方 Picuki/Dumpor/Imginn 本轮均为 403 或 TLS 失败。

## Reddit：直接 JSON 失败后回退公开网页读取
Reddit `.json` 在直连和代理下均报 URLError/403。新增 `research_reddit_read.py`：先调用原有 `research_reddit_public.py`，失败后调用 `research_agent_reach.py --platform web --action read`，保留 two-stage 回执。
线上测试帖 `https://www.reddit.com/r/ArtificialInteligence/comments/1khbx7l/eli5_the_different_types_of_ai/`：直接 JSON `UPSTREAM_ERROR/URLError`，回退 Exa 公开网页读取成功，得到正文和 15 条可见顶层评论样本；`complete=false`。回执在 `work/social-platform-audit-20261117/retries/reddit-fallback-adapter2/`。
Redlib 实例本轮返回 429/403/502/Cloudflare，Jina 也只带回 Reddit 的 403 页面，未作为可用评论树来源。

## X：搜索 404 的分类与回退提示
FxTwitter `/2/search` 对不同查询词结果不同：`中国`、`OpenAI`、`AI`、`人工智能` 返回 200 和 20 条结果；`测试`、`test`、`中文` 返回 HTTP 404 `{"code":404,"results":[]}`。这是公开镜像的查询索引命中失败，不是“X 上不存在”。
`research_x_public.py --mode search` 现在把这种结果标成 `error.classification=PUBLIC_INDEX_MISS`，给出 `research_public_index.py --platform x` 回退建议，并把 `not_a_platform_hard_limit=true` 写进回执。Nitter.net 本轮返回的是 `nitter.net is offline.` 静态页；xcancel 451、nitter.space 403，继续不宣称可用。

## 仍未解决且有明确边界
- 抖音子回复匿名探测 timeout；主评 5 条、提示 6，仍是有界窗口。
- 小红书原生 API 触发验证码/IP 风险，浏览器 DOM 只能读可见样本。
- B站、微博、YouTube、Tumblr、Facebook 的评论/回复仍是有界样本；公开计数不等于完整树。
- X 关注流与受保护推文仍需用户本人登录；公开镜像不能替代。
- TikTok 出口地区仍由调用者选择的代理决定，印度出口会跳封禁说明页。
- Instagram 原生会话和完整回复树仍被登录/GraphQL 授权边界挡住，公开 embed 只补元数据。
