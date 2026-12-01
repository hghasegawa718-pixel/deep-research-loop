# 1.5.29 匿名深度恢复：抖音同源公开评论接口

## 关键发现

直接对 `https://www.douyin.com/aweme/v1/web/comment/list/` 发外部请求会因签名或会话不足失败。临时匿名浏览器先加载公开视频页，再由页面内 JavaScript 用 `fetch(..., {credentials:"include"})` 调同一路径，返回真实 JSON：

```text
/aweme/v1/web/comment/list/?aid=6383&device_platform=webapp&aweme_id=<id>&cursor=0&count=20
```

这不是读取用户 Cookie：浏览器是 `persist:false` 的临时会话，适配器不导出、不保存任何 cookie、token 或 profile 值；它使用站点页面自身的请求上下文。

## 实测

视频 `https://www.douyin.com/video/7387714210857372940`：5 页各 20/20/20/20/15 条，`has_more=0`，平台 `total=152`；去重后 71 条根评论。更多页请求会重复部分评论，所以适配器按 `cid` 去重并记录原始页回执。

独立回复端点 `/aweme/v1/web/comment/list/reply/` 在页面上下文仍长时间无响应，已停止等待并记录为未解决；当前只保留评论响应内嵌的 `reply_list` 预览，`complete=false`。

## 验证

`tests/test_douyin_browser_api_1529.py` 覆盖正常读取、无凭据标记、非法 URL 和桥接失败三种情况。全量 204 个离线测试通过。
