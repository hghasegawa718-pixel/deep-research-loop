# 1.5.91 XHS 签名重放与匿名公开阅读器边界

## 小红书：页面签名函数可见，但跨请求重放仍被拒绝

在无登录、无用户 Cookie、无浏览器 profile 的临时 Edge 页面里，`window._webmsxyw` 存在且可生成 `X-s`；站点自身的首次 `/api/sns/web/v2/comment/page` 请求返回 HTTP 200，并携带 `x-s`、`x-t`、`x-s-common`、`xy-common-params`、`x-b3-traceid` 与 `x-xray-traceid`。把捕获到的完整请求头原样在页面内 replay，即使只改 `cursor`，首页和新游标都返回 406 `{"code":-1,"success":false}`；只用 `_webmsxyw` 重新签名也一样 406。说明签名与一次性页面请求上下文绑定，公开游标不能直接匿名跨请求续页。

页面 `.show-more`（例如“展开 6 条回复”）点击后只把已内嵌的 `sub_comments` 展开，不产生新的 `comment/page` 或 `comment/sub/page` 网络请求。安装版 `research_xhs_browser.py --try-expand --expand-clicks 12 --scroll-steps 6` 复核：10 根评论、10 条内嵌回复、提示 6911、登录墙可见，5 次展开尝试的回复数始终 10。所有样本 `complete=false`。

证据：`xhs-sign-probe-1910/result.json`（签名函数与首次 200 请求）、`headers.json`（站点请求头，Cookie 已剔除）、`replay-captured.json`（406）、`click-expand.json`（展开无新请求）、`xhs-expand-recheck-1930/xhs-browser-result.json`（安装版复核）。

## 新工具评估：anonTweet、socialfetch、Crawlfeed、LurkAPI

- anonTweet 公网实例可匿名读取 X 搜索、单帖、回复分页与 IG 帖子元数据；已由 `research_anon_tweet.py` 封装，本轮复核单帖回复 12 页 173 条唯一节点、中文搜索有真实结果、IG 仅元数据无评论端点。自托管需要运营方自己的上游凭据，不能被描述为零配置匿名工具。
- socialfetch（MIT，stdlib）克隆后实测：X 单帖可用但直接调用 `api.vxtwitter.com` 经本机出口为 403，FxTwitter 已覆盖；IG `web_profile_info` 404、Reddit `.json` 403、Facebook oEmbed 400，均未增加现有 12 平台覆盖范围。未纳入插件包。
- Crawlfeed 的 Instagram 评论 API 无 key 请求返回 401；LurkAPI 对应路径 404。两者都不作为匿名路线封装。
- 未读取或导出任何用户 Cookie、登录态、令牌或浏览器 profile；未绕过验证码、Turnstile、地区封禁或身份轮换。

## 结论

本轮没有把任何既有缺口改写成已解决。它确定了 XHS 的匿名窗口为何无法从页面自身签名扩展到全量评论，并把四个新候选工具的真实边界写入包内，避免后续重复试验。