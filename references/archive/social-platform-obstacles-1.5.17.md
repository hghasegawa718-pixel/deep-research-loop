# 1.5.17 平台缺口续攻与边界

本轮继续按用户 12 平台表格逐项复核。所有新增路线仍只用匿名、公开、只读来源；不读取用户 Cookie、登录态、令牌或浏览器 profile，不绕验证码，不把服务提示总数写成已读完整树。每个适配器继续返回有界样本并标 `complete=false`，平台提示总数只是 hint。

## 新增实测突破

- TikTok：`research_tiktok_comments.py` 此前的镜像路线固定只读两页，即使传入 `--pages 12`。现在镜像翻页使用请求页数（上限 20），并优先对带回复数的评论根展开回复。通过 `http://127.0.0.1:7890` 出口，对视频 `7304809083817774382` 实测读到 461 条公开评论和 26 条回复，服务提示 2957 条；原生 `/api/comment/list/` 仍返回 HTML 挑战，镜像 `hasMore=false` 后停止。证据：`work/social-platform-audit-20261117/retries/tiktok-mirror-replies-1517/tiktok-comments-result.json`。
- 小红书：`research_xhs_browser.py` 现在按页面顺序点击临时匿名 context 中可见的“展开回复”控件，重新提取同一 DOM 中的 `.reply-container .comment-item-sub`。此前只记录诊断字符串、把结果写成 0 条回复；现在对公开测试笔记读到 10 条主评与 10 条真实展开回复，并仍登记登录墙。证据：`work/social-platform-audit-20261117/retries/xhs-expand-dom-1517/xhs-browser-result.json`。
- X 中文搜索：`research_x_public.py` 对精确查询 404 记录一次更短查询尝试；仍未命中时调用包内 `research_public_index.py` 的 `site:x.com` 搜索，最多保留 10 个候选，分别保存 X 与 public-index 回执。中文“人工智能 医疗 诊断”从只有 404 变为 `fallback_results` 且有 10 个可继续阅读的候选。候选仍只是发现线索，不是原帖全文或完整回复树。证据：`work/social-platform-audit-20261117/retries/x-chinese-union-1517/x-public-result.json`。
- Tumblr：保留 1.5.16 的匿名 notes 翻页。进一步实测 `conversation` 模式可读 278 条 notes，`replies` 模式仍为 74 条 reply note（提示 96）。证据：`work/social-platform-audit-20261117/retries/tumblr-notes-allmodes-1517/tumblr-notes-result.json`。

## 仍未解除的边界

- 抖音：公开页可读有界主评和嵌入回复；独立子回复树匿名探测超时，不声称完整。
- 贴吧：aiotieba 可读公开主题和有界楼中楼；独立浏览器仍可能触发百度验证码。
- B站：WBI 热度和时间双排序各约 180 根，union 后仍约 180；服务提示 374，更多根评论和完整子回复树未得。
- 微博：PC AJAX 双排序与旧版公开分页可读数百根评论及部分子回复，更深层返回 `ok=-100 NEED_LOGIN`。
- X：关注流与受保护推文要求登录；公开索引候选仍需逐条打开原帖验证。
- YouTube：预算内的评论/回复可读，完整树仍不做保证。
- TikTok：出口地区影响可达性，匿名镜像在 455 左右停止，`complete=false`。
- Tumblr：裸 `/post/<id>` 先解析博客，私密博客和完整嵌套回复不在范围内。
- Instagram：匿名移动 API 返回 `status=fail`，网页 API 跳登录，embed 只有元数据；当前公开页面不给匿名评论正文，完整回复树需用户授权的合法数据服务。
- Facebook：公开搜索和 tier0 正文/反应/首屏评论可读，评论续页与回复树绑定会话，匿名不使用。
- Reddit：Arctic Shift/PullPush 归档 union 可补公开 JSON 挑战，归档快照不是实时完整树。

## 继续使用 REA / mitmproxy / APIReGen

三条逆向工具链只用于已获授权的公开页面及自制模拟，证据与真实线上能力分开。已有浏览器场景、网络事件和接口结构证据不能替代用户本人登录、验证码或干净出口 IP。不要把捕获到的会话令牌、Cookie 或认证头写入插件包。
