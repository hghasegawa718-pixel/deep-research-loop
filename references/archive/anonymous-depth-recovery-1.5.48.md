# 2026-11-18 21:10 匿名路线复核（1.5.48）

本轮继续在“不登录、不读取用户 Cookie/令牌/profile、不绕验证码、不轮换身份、无需人工介入”的约束下复核剩余缺口。所有计数都是公开可见样本或平台提示，不代表完整树。

## Reddit：公开归档并集达到提示总数

测试帖：`https://www.reddit.com/r/ArtificialInteligence/comments/1khbx7l/eli5_the_different_types_of_ai/`

- `research_reddit_archive_union.py --limit 120`：Arctic Shift 42 行、PullPush 44 行、按评论 ID 去重后的并集 42 条。
- 上一轮 Redlib 匿名浏览器路线得到 39 条；与归档并集按 ID 去重后仍是 42 条，Redlib 是归档并集的子集。
- 测试帖页面提示 42 条评论；并集覆盖了这个提示数。仍标 `complete=false`，因为提示数不能证明已删除、折叠或归档外节点不存在。
- 证据：`work/social-platform-audit-20261118/reddit-archive-union-2110/`。

## X：新一轮公开 Nitter 实例实测

用全新非持久匿名浏览器逐个访问 `/OpenAI`，只读取页面可见状态，不尝试解 Anubis/Cloudflare 挑战：

| 实例 | 结果 |
| --- | --- |
| `nitter.meowing.monster` | 跳到 `ruf.st/OpenAI`，Anubis 拒绝访问 |
| `nitter.xitter.cc` | Anubis 拒绝访问 |
| `xnologin.com` | Anubis 拒绝访问 |
| `goyimx.com` | 返回无关随机词页面，没有 `.timeline-item` |
| `teapaw.org` | Cloudflare “Slow down” 真人检查 |
| `nitter.mie.foundation` | `Instance has no auth tokens, or is fully rate limited` |

全部 0 条时间线项。上一轮已测实例也不可用；X 关注流仍是登录态内容，公开账号的搜索/时间线/单帖/会话仍由 FxTwitter、syndication、anonTweet 和公开索引路线覆盖。

## 小红书：RedNote 国际站路线受阻

`https://www.rednote.com/explore/<note_id>?xsec_token=...` 先跳到 `/discovery/item/...`，再落到 `website-login/error`，显示 `300031 当前笔记暂时无法浏览` 与 `300011 账号异常，请稍后重试`。这是匿名出口的安全限制，不使用登录态或换出口身份绕过。国内站带有效 `xsec_token` 的公开页仍是有界可读路线。

## TikTok：出口地区仍是硬边界

- 直连匿名浏览器：视频页跳 `https://www.tiktok.com/in/about`，显示印度封禁公告。
- 显式使用本机 `http://127.0.0.1:7890` 代理：同样跳 `/in/about`，出口仍落在受限地区。
- 没有切换出口身份；TikWM/公开评论接口路线保留为匿名可读路线，地区与匿名窗口上限照实记录。

## Tumblr 裸短链

- 三种公开 oEmbed 路径（`oembed/1.0`、`services/oembed`、`oembed`）在当前网络下超时。
- Bing 以数字 post id 搜索没有返回可解析的 `<blog>/<post_id>` 规范链接。
- 现有 `research_tumblr_resolve.py` 公开索引解析与 `<blog>/<post_id>` SSR 路线继续作为可用路径；裸 `/post/<id>` 的真人验证不绕过。

## 抖音滚动容器复核

匿名页面里唯一满足“类名含 comment/route/scroll 且可滚动”的容器是 `.parent-route-container.route-scroll-container`，正是 `research_douyin_native_scroll.py` 当前滚动对象。3 页后请求窗口停止、回复展开落入登录覆盖层，因此注释树边界不是选错容器造成的。

证据文件：`work/social-platform-audit-20261118/reddit-archive-union-2110/`、`work/social-platform-audit-20261118/probe_nitter_instances.py`、`work/social-platform-audit-20261118/rednote-task.json`、`work/social-platform-audit-20261118/tiktok-state-task.json`、`work/social-platform-audit-20261118/tiktok-proxy-task.json`、`work/social-platform-audit-20261118/douyin-scroll-dom-task.json`。
