# 1.5.81 匿名搜索与评论边界复核（2026-11-18 晚）

本轮没有新增可用的匿名公开路线；以下负面结果来自实际请求，保留以避免重复尝试。

## 微博 max_id_type 0 到 9

用匿名访客会话请求 `weibo.com/ajax/statuses/buildComments`，测试 `max_id_type=0..9` 与 `flow=0/1` 的首页：0 和 1 返回相同公开评论窗口；2、3 首屏无新 ID；4 的 flow=0 首屏只多 1 条。对 type=4 flow=0 深挖 200 页预算，实际 15 页后 `max_id=0` 游标停住，299 条评论全部已在此前 11674 节点并集内。结论：不存在通过切换 max_id_type 扩展匿名窗口的路径。

证据：`work/social-platform-audit-20261118/weibo-maxtype-probe-1612/probe.py`、`weibo-maxtype4-deep-1613/result.json`。

## X 匿名搜索

通过内存访客令牌对以下端点分别带/不带站点签发的 `guest_token` Cookie 测试，全部返回 HTTP 404 `{"errors":[{"message":"Sorry, that page does not exist","code":34}]}` 或 404 空体：

- `api.x.com/1.1/search/tweets.json`
- `x.com/i/api/2/search/adaptive.json`
- `api.x.com/1.1/search/universal.json`
- GraphQL `SearchByRawQuery`（当前 bundle operation id）

结论：公开账号单帖与时间线仍可匿名读，但匿名搜索在这些入口上不可达。

证据：`work/social-platform-audit-20261118/x-guest-search-cookie-1614/probe.py`。

## 第三方网页 viewer

- GetXAPI `POST /api/tools/twitter-viewer`：匿名请求 401 `Please verify you're human and try again.`，不绕真人验证。
- UnifAPI `GET /tools/x/search`：402 `This URL no longer serves free X data to scripts and agents`；浏览器页面里填词提交后，页面同样显示“This URL no longer serves free X data to scripts and agents”，没有返回结果。
- 两家官方 MCP/API 路线都要 OAuth 或工作区密钥，不属于匿名公开路线。

## 抖音楼中楼第三方路线

- 免费工具站点的公开页只能读主评；GitHub 上 douyin-comments 全评方案明确要求在用户已登录的真实 Chrome 中运行。
- SandBase `video-sub-comment` 与 DataXAPI `comments/replies/list` 无密钥请求均 401，需注册或付费密钥。
- 模板派生探针（复制页面主评请求参数，替换 reply 路径和 comment_id，由页面 SDK 签名）在匿名浏览器里等待 180 秒后桥接超时，没有取得正文。

## 不变边界

所有结果不支持“完整评论树”声明。没有读取用户 Cookie、登录态、令牌或浏览器 profile，没有绕验证码或轮换身份。