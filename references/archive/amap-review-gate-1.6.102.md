# 高德地图 POI 评论接口边界（1.6.102）

此前猜测的 `/service/poiComment`、`/service/valueadded/deepinfo/review_list.json` 都返回 `{"status":"8","data":"404 Not found!"}`，不能据此说明站点评论接口的真实形态。

本轮从高德公开 POI 页面自身加载的 JavaScript 中找到站点实际使用的只读端点：`GET /ssr/api/getPoiComment?id=<poi>`，与 `/ssr/api/getPoiInfo?id=<poi>` 成对调用。新增 `scripts/research_amap_review_gate.py`，用一次性匿名浏览器打开公开 POI 页，只记录页面自己发出的这两个请求。

## 实测

POI `B00155E7A7`：页面自身发出的 `/ssr/api/getPoiInfo` 与 `/ssr/api/getPoiComment` 都返回 HTTP 200 JSON，但正文为 `ret=["FAIL_SYS_USER_VALIDATE","RGV587_ERROR::SM::哎哟喂,被挤爆啦,请稍后重试"]`，`data.url` 指向 `_____tmd_____/punish?...action=captcha...`。评论响应 SHA-256 `ebce1047e39c779aa109df2782e4b45a120cf90b3b82310a493e54d28ec77756`；完整结果 SHA-256 `9b2b7733fcdf62865353bfa290c933660382b7c55563c4822a65eea696fe1980`，保存在 `assets/live-receipts-1.6.102/amap-review-gate-result.json`。

公开 Reader 对同一 POI 页和同一评论端点都跳到 `/ssr/search`，没有返回评论正文；移动端 `m.amap.com/place/<poi>` 也只落到通用首页外壳。

## 边界

这是接口级证据：匿名请求被阿里反自动化系统拦截并要求验证码。适配器只保存脱敏后的正文（签名值 `x5secdata` 在落盘前替换为 `<redacted>`），不解验证码、不换身份、不读取 Cookie、令牌或浏览器 profile，也不重放签名请求。`complete=false`，平台提示的评论数只算线索。百度地图评论仍是可用的同类替代来源，但不能写成高德原文。
