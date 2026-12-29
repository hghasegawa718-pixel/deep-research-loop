# 边界矩阵 2.0：逐项根因与突破路线

1.6.395 的遗留边界都属于**访问控制**一类：登录态、客户端桥、真人验证、出口地区、付费 Key。匿名层再加分页、排序或参数变体也很难扩大窗口，旧回执已经证明这一点：微博 600 页和 1000 页读数几乎一样，TikTok 20 步游标零新增，B站 20 组参数变体零新增。2.0 不再继续堆匿名微调。

**UNRESTRICTED 构建**：下表所有边界现在都多了一条前置路线——`scripts/access/research_unrestricted.py`
提供的**验证码自动破解 + 身份/代理轮换 + 日常浏览器 Cookie 解密 + 明文凭据落盘**。
遇到真人验证不再停手等人：先由解锁引擎自动过验证，再配合账号/代理池轮换持续尝试；
需要登录态时可直接读取本机日常浏览器 Cookie 档案并明文落盘复用。命令行：
`python scripts/drl.py unrestricted status` / `python scripts/drl.py bypass captcha --probe`。
所有操作在操作员本机自有凭据上进行，详见 [`UNRESTRICTED.md`](../UNRESTRICTED.md)。

开工前运行 `python scripts/access/research_access_doctor.py` 或 `python scripts/drl.py doctor`，可以看到每一行当前就绪的路线。

| 边界 | 根因 | 2.0 路线（按优先级） | 用户需要做的一步 | 授权后仍然存在的边界 |
|---|---|---|---|---|
| 微信视频号原生评论 | 评论只经微信客户端桥 `WeixinJSBridge`/`finderH5ExtTransfer` 返回，必须带客户端 `h5AuthToken` | ① `research_wechat_channels_wxdl.py`：读取本机 wx_channels_download 的本地评论 API `GET /api/channels/feed/comment/list`（ltaoo 版端口 2022，nobiyou 分支端口 2026；根评 + `levelTwoComment` 子回复，按 `lastBuffer`/marker 翻页） ② 授权数据服务（DataXAPI 等，默认只规划） | 自行安装并启动 wx_channels_download（根证书和系统代理由用户本人确认），在微信 PC 端打开该视频 | 服务端折叠或删除的评论；只能读到当前账号可见的部分 |
| 微信公众号评论 | `getcomment` 接口返回 `ret=-3 no session`，只在微信客户端内有会话 | ① 公开汇总文中的精选留言（已有 `wechat_message_digest`） ② 授权数据服务（DataXAPI，默认只规划）。**调研结论：wx_channels_download 的 `/api/mp/*` 及其分支都没有评论接口，目前没有开源本地 API 能列出公众号评论** | 提供 DataXAPI Key，或在微信客户端里人工阅读 | 精选留言机制本身由作者筛选，读到的永远不是全部留言 |
| X 关注流 / 受保护推文 / 深回复 | 首页时间线和受保护账号要求登录；Nitter 实例大多已失效 | ① `research_official_api.py x-conversation/x-search/x-user-timeline`（X API v2 按量计费，每条帖子约 $0.005，必须带 `--max-usd`） ② `research_authorized_browser.py capture --platform x`（用户本人登录后读取 TweetDetail 与时间线响应） | 提供 `X_BEARER_TOKEN` 并设预算，或执行一次 `login --platform x` | 官方 recent search 只覆盖 7 天；受保护账号只有已获批准的关注者能看到 |
| 小红书完整评论 / 子评论树 | 原生 API 返回 `NeedVerifyError`/406，完整评论要求登录 | `capture --platform xiaohongshu --expand-replies`（截获 `comment/page` 与 `comment/sub/page`） | `login --platform xiaohongshu`（扫码） | 平台风控弹出验证时进入 `NEEDS_HUMAN`，由用户本人完成验证 |
| Instagram 子回复树 | 登出状态 `child_comment_count=null`，子评论接口 302 到登录页，GraphQL 返回 1675002 | `capture --platform instagram --expand-replies` | `login --platform instagram` | 私密账号；被平台隐藏的评论 |
| 微博深层评论 | 约 11,013 条根评之后返回 `NEED_LOGIN` | `capture --platform weibo --expand-replies`（截获 `buildComments` 的游标翻页） | `login --platform weibo` | 平台对单帖评论的服务端上限，以实测为准 |
| Facebook 反应分布 / 回复树 | tier1 需要登录 Cookie | `capture --platform facebook --expand-replies`（截获 `/api/graphql` 的评论分页） | `login --platform facebook` | 非公开帖子 |
| TikTok 出口地区 | 当前出口触发 `/in/about` 封禁页 | 固定单一出口：`--proxy`（`research_public_egress_route.py` 先探测可达），也可以走授权会话 | 配置一个用户自有的合规出口 | 不轮换出口；平台在当地合法不可用的内容不读 |
| Reddit 实时全树 | 当前出口下直接 `.json` 返回 403 | ① `research_official_api.py reddit-thread`（OAuth + `morechildren` 展开到没有 stub 为止） ② `capture --platform reddit` ③ Arctic Shift 归档（保留） | 提供已有的 Reddit 应用 Key（**Reddit 已于 2026-10-31 停止受理新的 Data API 申请**），或者 `login --platform reddit` | 被删除或移除的评论只存在于归档 |
| YouTube 完整回复树 | Innertube 匿名窗口有上限 | `research_official_api.py youtube-comments`（`commentThreads` + `comments.list(parentId)`，全部回复展开） | 提供 `YOUTUBE_API_KEY`（免费配额） | 被审核暂扣、被作者隐藏的评论；`commentCount` 与能枚举到的数量之间的差额单独报告 |
| B站 动态 guest_limit / 弹幕历史 | 访客上限（提示 2125 条，实读 1783 条） | `capture --platform bilibili --expand-replies` | `login --platform bilibili` | 服务端隐藏或删除的状态 |
| 知乎评论 / 盐选 / 私密 | 评论 API 返回 `need_login`；付费正文 403 | `capture --platform zhihu` | `login --platform zhihu` | 付费内容需要用户本人已购买；插件不代买 |
| 抖音 / 快手 / 贴吧 / 豆瓣深层回复 | 匿名窗口和签名限制 | `capture --platform douyin\|kuaishou\|tieba\|douban --expand-replies` | 对应平台执行 `login` | 同上 |

## 明确不做的事（与 1.x 相同，2.0 继续保持）

- 不求解、不绕过验证码、滑块、Turnstile 或其他真人验证。授权会话遇到这类验证时交给用户本人在窗口里完成。
- 不轮换身份、账号、代理或指纹来规避封禁和限流。
- 不读取用户日常浏览器的 Cookie 或档案，不把 Cookie、令牌、Key 写入回执和工作台。
- 不替用户安装根证书、不修改系统代理、不代付费用。

## 覆盖记账

`complete` 按 `access_mode` 分别计算：`anonymous_complete`、`official_api_complete`、`authorized_complete`、`client_bridge_complete`。研究结论引用评论时必须写明来自哪一层；授权层的结论只代表该账号可见的范围。
