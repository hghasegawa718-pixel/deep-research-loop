# 1.6.140 匿名路线扩展与接口级边界

本轮所有请求均匿名：没有登录、没有读取 Cookie/令牌/浏览器 profile、没有绕验证码、没有轮换身份。所有结果都是 `complete=false` 的有界样本，平台提示总数只作线索。

## 实际突破：ZocialComment 公共游客导出扩展到 100 条

已有 `scripts/research_zocialcomment_comments.py` 在本轮重新实测，新增可复用证据在 `assets/live-receipts-1.6.140/zocial-expanded/`。

| 平台 | URL | 本轮样本 | 提示总数 | 其他字段 | 结果 SHA-256 |
| --- | --- | --- | --- | --- | --- |
| Facebook | `https://www.facebook.com/NASA/posts/1587860636042640` | 100 条 | 686 | 主评 `reply_count` 合计 62，reaction 合计 404 | `f9b97aabca6fc48624156b8531ba3e684bcf0af830169f9caed908ed9b9abc54` |
| Instagram | `https://www.instagram.com/p/DdG4RIxIPyf/` | 100 条 | 590 | `reply_count` 合计 66 | `07629eccdf5a0a66992de862c5084963e1eaf2c4d7d502d049d8308788308c14` |
| X | `https://x.com/NASA/status/2111180963661435219` | 100 条回复 | 193 | 无 `reply_to_id`，不声称树结构 | `b25bd6f5c02187ffca6207bce4dab0b9cc87286306c892219f0036be79e8ff43` |

 Facebook 从此前 Adlicio 的 50 条提升到 100 条，Instagram 从此前 Adlicio 的 21 条提升到 100 条，X 从此前 conversation 的 15 条提升到 100 条。原始导出文件已做 token 脱敏，只保留短生命周期下载令牌的 SHA-256；没有保存令牌值、Cookie 或认证头。

第四轮 Reddit 导出返回 `Sign in (free) to keep exporting.`，说明同一游客额度已用尽。回执在 `ecom-boundary/zocial-reddit-limit.json`，SHA-256 `659a39d0eadf8dfc8f6668af58cf0c5d797448fcd093df4d3b938ed8122006f8`。不重试、不注册、不轮换身份。

## GetXAPI 免费 X viewer：验证页边界

公开工具页 `https://www.getxapi.com/tools/twitter-viewer` 的前端脚本显示无账号调用：

- `POST /api/tools/twitter-viewer`，JSON `{handle:"..."}` 或 `{q:"...",product:"Latest"}`；
- 返回 `tweets`、`hasMore`、`nextCursor`，页面另有付费 API URL 提示。

但是本轮两次匿名请求都被站点人机验证拒绝：

- 普通 HTTP 客户端带正常 Origin/Referer：`HTTP 401`，正文 `{"error":"Please verify you're human and try again."}`，SHA-256 `0a6f69d202f7205c999bb44d00ccc76764cbe16b191a3d49ac46ab70b58f3340`；
- 新匿名浏览器加载同源页面后由页面自身 `fetch()`：`HTTP 401`，同一错误正文，回执 SHA-256 `3f2b0504570f93ab2439188e8b68598048863f740c4ec799ad3a2009b6d2abf0`。

这解释了接口的真实形状，也说明当前出口/时刻需要站点正常验证；按约束不绕过。

## JD / 淘宝：旧评论接口与搜索索引外壳

- `club.jd.com/comment/productCommentSummaries.action` 返回 `HTTP 444 The Request Forbidden`；`sclub.jd.com/comment/productPageComments.action` 返回 `HTTP 404`；`club.jd.com/comment/productPageComments.action` 返回 `HTTP 444`。回执 `assets/live-receipts-1.6.140/ecom-boundary/jd-taobao-result.json`，SHA-256 `e79eb5711f33bb973e5e5b0c570306c02b66158c78dc527ae95c63e3c4ef9f7f`。
- 商品页 `item.jd.com/<sku>.html` 确实发出一次带 `h5st` 的 `api.m.jd.com/?functionId=getLegoWareDetailComment`，但页面与随后同源 replay 都是 `HTTP 403`，还可能跳 `pc-frequent-pro.pf.jd.com`，证据在 `assets/live-receipts-1.6.140/jd-boundary/`。这是站点频率/验证边界，不把签名 URL 当作可用凭据。
- 搜索引擎索引中的 `item.jd.com/product/<opaque-id>.html` 摘要含买家评价片段，但匿名浏览器打开跳 `www.jd.com/?from=pc_item&reason=403`，页面正文没有评价节点。索引摘要不能替代原文。
- `rate.taobao.com/feedRateList.htm` 返回 `HTTP 200` 但正文是 `login_jump` 脚本，不是评价列表；回执同上。
- Qovia `https://api.qovia.ai/v1/raw/jd/comments?sku_id=...` 匿名请求 `HTTP 401`，回执 SHA-256 `a5a7d0dbb1361abca1bd5a184bbecf5553c8f5fca395bab0c1d3b15b12732d31`。该服务的完整参数与官方合同未核实，只记为付费候选，不宣称适配器可用。

## ExportComments

公开页面 `https://exportcomments.xyz/export-instagram-comments` 的表单直接把 URL 路由到 `/register?next=/export?url=...`。页面脚本没有暴露匿名导出 BFF。回执 `assets/live-receipts-1.6.140/ecom-boundary/exportcomments-gate.bin`，SHA-256 见 `exportcomments-gate.json`。注册账号属于身份/登录，不在本轮允许范围。

## 边界口径

本轮没有把任何标注总数写成已读条数，也没有把 ZocialComment 的 100 条写成完整回复树。Facebook/Instagram 样本带 `reply_count`，但导出没有返回经服务端确认的父子 reply ID；X 样本没有 `reply_to_id`。这些字段只可作为覆盖线索和互动证据。
