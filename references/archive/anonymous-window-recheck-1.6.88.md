# 1.6.88 匿名窗口再复核：B站页面尺寸并集、快手端点与公共读取器边界

本轮仍只用匿名、无需人工操作的路线；不登录、不读 Cookie/令牌/浏览器 profile、不绕验证码。

## B站动态：页面尺寸并集多拿到 1 个节点

`research_bilibili_dynamic_reply_tree.py` 新增 `--page-sizes 20,49`，把两个匿名根评论窗口的根与子回复合并去重。同一动态 `1270116370284019812` 的两次真实回执分别是 1161 节点（ps=20，上一版）和 1135 节点（ps=49，本轮）；离线按评论 id 并集为 **1162 节点**，比单独 ps=20 多 1 个。平台总数提示 1200，仍标 `complete=false`。

随后用 `--page-sizes 20,49` 做一次新的在线并集运行时，根评请求遇到 HTTPError 限流，只得到 21 节点；这次受影响的运行不计入覆盖，也不把限流当作端点耗尽。并集能力本身保留了原来的单尺寸默认值。

回执：`assets/live-receipts-1.6.88/bili-ps49-result.json`，证据清单 `anonymous-boundary-and-union-evidence-1688.json` SHA-256 `c1acc405f55ae83e5ffe1771ec958ff005f89bf2311c4732679a48e9393827e7`。

## 快手：确认正确的子回复端点也需要验证码

依据公开 MediaCrawler 的 GraphQL 定义，子评论操作应写作 `visionSubCommentList(photoId, rootCommentId, pcursor)`。匿名 POST 到 `https://www.kuaishou.com/graphql` 后，服务端返回 `GRAPHQL_VALIDATION_FAILED Need captcha` 并给出 captchaSession；根评论 REST v2 端点则在同一出口返回 `result:2` 限流。此前用错参数名得到的 `Unknown argument` 不能说明端点不存在；现在有新回执证明端点存在但匿名窗口仍被验证码挡住。未尝试拖动或识别验证码。原始响应 SHA-256 `09d855b6a6228a264ecaf4140473bb2cbaa3d5572ae46e28d771f3d6227ee382`。

## Jina 公共读取器：换协议与换入口都不解决 Reddit/Tumblr 挑战

- Reddit 的 `.json` 目标分别用 `http://` 和 `https://` 经 `r.jinaai.cn` 请求，均返回 200 包装页但正文是 `You've been blocked by network security`，两个 scheme 的 SHA-256 分别是 `29fb917fe6d21907bd295c8be9a294f462ea63bb0b7da43e9ba4917e3e42871c` 和 `b8c75f0b932e8e289492615a30abfd40f443298580dc3b427727221367de1b53`。
- Tumblr 裸 `/post/<id>` 经 Jina 得到站点 404 页（SHA-256 `ffd110fe721eedbd4efc6a490546a801681c4f2649b5b771432669e52416d07d`），规范的 `<blog>/<post_id>` 路径仍可读正文（SHA-256 `e47e600c97ad5479baa39c242b6489a77571b3114c61feb0d4741976858d742c`）。

这意味着 Reddit 应继续走 Arctic Shift / PullPush / GQL / Redlib 并集，Tumblr 应先解析规范路径。所有原始回执在 `assets/live-receipts-1.6.88/`。
