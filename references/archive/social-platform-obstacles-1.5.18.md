# 1.5.18 平台缺口续攻与边界

## 新增实测突破

- B站：`scripts/research_bilibili_union_tree.py` 合并 WBI 热度/时间双排序根评论与 fresh visitor session 下的公开子回复端点。访客会话只在内存创建，不读用户 Cookie，只记录站点签发的匿名 cookie 名称。对 `av117629809328977` 实测 167 根、196 子回复，共 363 个节点，服务提示 376，覆盖率 99.45%。此前 2 页镜像/无访客会话的 180 根或 203 节点不再代表当前能力。证据：`work/social-platform-audit-20261117/retries/bilibili-union-tree-visitor-1517/bilibili-union-tree-result.json`。
- TikTok：`research_tiktok_comments.py` 记录 `hasMore` 提示但在空批次或页数上限才停止。该提示在 cursor 500 曾经短暂为 false，但显式请求仍返回真实评论。同一测试视频 20 页读到 957 条评论、26 条回复，提示 2957。证据：`work/social-platform-audit-20261117/retries/tiktok-1000-1517/tiktok-comments-result.json`。

## 仍未解除的边界

- 抖音：公开页读有界主评和嵌入回复；独立子回复树匿名探测超时。
- 小红书：匿名展开 DOM 可读 10 主评和 10 子回复；原生 API 触发 `300012 IP at risk`，更深层评论登录墙。
- 贴吧：aiotieba 可读公开主题和有界楼中楼；独立浏览器可能遇验证码。
- 微博：公开 AJAX/旧版分页可读数百根评论和部分回复，更深层 `NEED_LOGIN`。
- X：关注流和受保护推文需要登录；中文索引 miss 现已自动接公开索引候选，但候选不是原帖全文。
- YouTube：有界预算内可读，完整树不保证。
- TikTok：出口地区影响可达性；957/2957 仍是匿名镜像的有界窗口。
- Tumblr：conversation 可读 278 notes，replies 74/96；私密博客和完整嵌套树不在范围。
- Instagram：匿名网页 shell 不给评论正文；GraphQL 请求得到 403/HTML，移动 API `status=fail`，embed 只有元数据。
- Facebook：tier0 正文/反应/首屏评论可读；续页与回复树绑定会话。
- Reddit：direct `.json` 在多个宿主 403；Arctic Shift/PullPush 归档 union 是匿名可用路线，但不是实时完整树。

插件不读取用户 Cookie、令牌、登录态或浏览器 profile，不绕验证码，不开付费接口；所有结果继续 `complete=false`。REA/mitmproxy/APIReGen 只提供页面/网络/接口结构证据，不能代替登录、验证码或干净出口。
