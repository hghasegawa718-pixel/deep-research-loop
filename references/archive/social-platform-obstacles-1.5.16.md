# 1.5.16 平台缺口续攻与边界

本轮按用户 12 平台表格逐项复核，所有新增路线都只用匿名、公开、只读来源；不读取用户 Cookie、登录态、令牌或浏览器 profile，不绕验证码，不把服务提示总数写成已读完整树。

## 新增实测路线

- Tumblr：帖子页自身的 `window.tumblr.apiFetch` 可按 `/v2/blog/<blog>/notes?id=<post_id>&mode=replies` 读取公开 notes，并沿服务端 `links.next.href` 翻页。脚本 `scripts/research_tumblr_notes.py` 使用插件包内浏览器桥和 playwright 运行时，以 `persist:false` 的临时匿名 context 打开 `<blog>/<post_id>`，只保存回执与 note 正文。对 `2025inreview/802394382071365632` 实测读到 74 条 reply note，服务提示 96 条；第四页仅 1 条且无 next，剩余部分不猜、不补。短链 `/post/<id>` 先用 `research_tumblr_resolve.py` 解析博客名。证据：`work/social-platform-audit-20261117/retries/tumblr-notes-full-live/tumblr-notes-result.json`。
- Reddit：`scripts/research_reddit_archive_union.py` 合并 Arctic Shift `comments/tree` 与 PullPush `search/comment`，保留两源原始回执并按 comment id 去重。同一测试帖两源各 42 条唯一评论，union 无新增，说明瓶颈是归档快照而非 adapter limit。证据：`.../reddit-union-live/reddit-archive-union-result.json`。
- B站：`scripts/research_bilibili_wbi_union.py` 合并 WBI mode 3（热度）与 mode 2（时间）排序窗口，按 rpid 去重。实测两模式各 180 根，union 180；服务提示 374，完整树仍未声称。证据：`.../bilibili-union-live/bilibili-wbi-union-result.json`。

## 仍未解除的边界

- 小红书：原生 API 和代理出口均触发 `300012 IP at risk`；公开 HTML 带有效 `xsec_token` 时只能读可见主评样本，子回复要求登录。不复用用户 Cookie。
- Instagram：匿名 `/api/v1/media/<id>/comments/` 返回 `status=fail`，网页 API 跳 HTML，embed 只有元数据；公开索引和 yt-dlp 只给有界样本，完整树需用户自备授权数据服务。
- 微博：匿名 visitor 握手可用，PC AJAX 双排序窗口实测 677 根、114 回复、79 子回复；更深层 `NEED_LOGIN`。
- X：公开时间线、搜索、单帖与 conversation 可用；关注流和受保护推文仍要求登录。
- Facebook：公开搜索和 tier0 帖子正文/反应/首屏评论可读，`comments_cursor` 续页绑定会话，按匿名约束不使用。
- TikTok：Tikwm 镜像与回复游标分页可用；原生端点在部分出口返回 `INVALID_UPSTREAM_RESPONSE`，出口地区仍影响可达性。
- YouTube、抖音、贴吧、B站、Reddit：现有适配器都返回有界样本，所有结果 `complete=false`。
