# 抖音回复接口边界与临时浏览器修复（1.6.126）

本页登记两件事：`research_douyin_abogus.py` 的浏览器上下文修复，以及新一轮对独立子回复接口的匿名探测。

## 临时浏览器修复

`pw.mjs` 默认 `task.persist !== false` 时复用 `~/.codex/browser-profile`。1.6.125 的抖音 a_bogus 适配器只删除了 `RESEARCH_PUBLIC_BROWSER_PROFILE` 环境变量，没有把 `persist` 设为 `false`，因此仍可能复用持久配置。1.6.126 在任务对象里显式加入 `"persist": false`，并增加回归测试检查生成任务不含 `userDataDir`、环境里不再有 profile 覆盖变量。此修复只限定浏览器上下文生命周期，不改变已取得的匿名评论结果。

## 新探测：页面 SDK 签名后的独立回复端点

视频 `7387714210857372940`，主评 CID `7389145149521085194`。在全新的匿名 Edge 上下文中，用页面加载前的 XHR/fetch 钩子捕获站点自己签出的 `comment/list` 模板，并推导出 `/aweme/v1/web/comment/list/reply/`：

- 由真实模板改写并发送的请求：`timeout15`，无状态码、无正文。
- 页面自身点击“展开5条回复”后捕获的 SDK 签名回复请求：HTTP 200，响应长度 0。
- 单独本地签名的完整参数：`timeout15`。
- 最小匿名参数：`timeout15`。
- 完整站点签名参数：HTTP 200，响应长度 0。

页面主评请求同轮返回 17152 字节 `status_code=0` 正文；回复请求没有返回可解析的 `comments/replies` 结构。结论是：站点自己的签名也不能让全新匿名上下文读到独立子回复列表。现有适配器继续只返回主评内嵌的子回复样本，`complete=false`。

原始回执保存在本机工作区 `work/social-v130/evidence-1126/raw-receipts/` 之外，未进入插件包；签名 URL、msToken、verifyFp、uifid 等瞬时值不写入文档。摘要文件 SHA-256 为 `1af65b85080360e8e62baa3d2c2b8606514bd0f97460ed0481ea835ed932b7c7`，原始回执哈希见同目录 `manifest.json`。任何后续“全量子回复”声明都必须重新取得非空接口正文并核对哈希。
