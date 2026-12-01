# 1.6.49 匿名路线突破与边界

本轮继续在“不登录、不读 Cookie/令牌/browser profile、不绕验证码、不轮换身份”的前提下实测 16 类信息源。所有结果 `complete=false`。

## B站弹幕分段接口（新增可复用突破）

`research_bilibili_danmaku_segments.py --bvid BV1xx411c7mD --oid 62131 --output-dir <目录>` 在全新非持久匿名浏览器打开公开视频页，由页面自己的 fetch 请求 `api.bilibili.com/x/v2/dm/web/seg.so?type=1&oid=<cid>&segment_index=<n>`，遇到两个连续空段停止。每段在浏览器内用 `crypto.subtle` 计算原始 protobuf SHA-256；适配器解析字段 1 的消息和字段 3/7 的文本，字段 7 为属性数组时取第 5 槽正文。

线上实测：cid 62131，8 个段（6 个实际数据 + 2 个空段），1824 条消息，归一化后 1345 条唯一弹幕；之前 legacy XML 端点 1200 条。原始浏览器回执与结果均保存 SHA-256。网页内 fetch 可正常到达分段接口，直接 urllib 请求在快速扫描后触发 B站 `-352` 风控，因此适配器只走页面自身客户端，不做自动重试。隐藏/删除弹幕未证明，仍为有界窗口。

命令：`python scripts/research_bilibili_danmaku_segments.py --bvid <BV> --oid <cid> --output-dir <dir> [--timeout 90 --max-nodes 20000]`

## 大众点评评论页：真实浏览器边界

`m.dianping.com/review/389771018` 在真实匿名浏览器里最终落到 `account.dianping.com/pclogin?redir=...`，DOM 是“APP扫码/扫描二维码登录”，网络出现 `/account/ajax/checkLogin`、`getQrCodeImg`。PC 页是 4953 字节的验证壳。三个 reviewId（389771018、289602482、197120686）都是同样结果。不能用这些页伪造评论内容。

## 京东问大家与评价：接口级边界

移动商品页 SSR 能看到“问答 / 暂无提问信息，去提问”，但站点自身的 `api.m.jd.com/ware/qa/getInfo?functionId=ware_qa` 返回 HTTP 200 + JSONP `code=601`（活动太火爆）。PC 商品页落到 `pc-frequent-pro.pf.jd.com/?from=pc_item&reason=403`；旧 `club.jd.com/comment/productPageComments.action` 直连 444，在商品页内 fetch 失败。601/444 都不证明没有评论。MTOP 旧问大家 API `mtop.taobao.ocean.quest.list.pc` 返回 `FAIL_SYS_API_NOT_FOUNDED`；新 `mtop.taobao.social.feed.aggregate` 返回 `RGV587_ERROR` 登录链。

## 快手段点

在公开作品页内用页面 fetch 请求 `visionCommentList`，返回 HTTP 200 + `result=400002` 与 `captcha.zt.kuaishou.com` 挑战 URL。匿名 DOM 仍是可读评论的唯一路线，窗口 0–16 条波动。

## 马蜂窝与旅行平台

`m.mafengwo.cn/poi/comment_form/index?poiid=1309&mddid=10030&source=4` 在真实浏览器里返回 WAF 拦截页（“您的请求已中断”），请求 UUID 已保存。携程先前已读的 SSR 点评样本保持为替代路线，不冒充大众点评原始数据。

## 回执

`work/new-sources-20261119/boundary-1737/receipt.json` 列出 7 个原始浏览器/HTTP 回执及 SHA-256；B站线上结果在 `work/new-sources-20261119/live-1736/bili-segments/danmaku-segments-result.json`。
