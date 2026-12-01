# 1.6.53 新来源探针：接口级失败证据

本轮没有把旧结论当作新突破。对淘宝、京东、高德、大众点评、飞猪重新联网搜索并实测量新匿名入口，结果如下。

- 淘宝：`rate.taobao.com` 两个评价列表 HTTP 200 但正文是登录跳转壳；匿名浏览器 H5/PC 也未加载评价响应。
- 京东：`getLegoWareDetailComment` 在 `item-v3` 得 403，`getCommentList` 等返回 `no access`；移动页滚到「商品评价」没有评论请求，PC 页是频控页。
- 高德：`ditu.amap.com/service/poiInfo` 返回处罚页 HTML，不是 POI JSON。
- 大众点评：搜索页扫码登录；PC 评论跳美团验证，移动评论跳登录。
- 飞猪：同一详情再次访问显示验证码拦截；1.6.52 的成功回执保留，不重放、不绕验证。

新增原始回执保存在 `assets/probe-receipts-1.6.53/`，每个文件都有对应的 SHA-256 清单。所有类别仍 `complete=false`。
