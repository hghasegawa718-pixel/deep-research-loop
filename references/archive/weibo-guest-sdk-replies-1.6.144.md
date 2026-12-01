# 微博访客 SDK 子回复扩展（1.6.144）

本轮只使用公开接口的访客身份，不登录、不读取用户 Cookie/令牌/浏览器 profile、不绕验证码、不轮换身份或出口。所有输出标 `complete=false`，平台提示数只作线索。

## 新工具与封装

联网检索发现 `@chilfish/weibo-sdk` 0.8.0（MIT）支持 `auth: 'guest'`，公开声明可读评论和楼中楼。已把其自包含的 `dist/browser.mjs`、MIT 许可证和包元数据放进 `assets/vendor/weibo-sdk-0.8.0/`，并新增 `scripts/research_weibo_sdk_replies.mjs`。包装器只调用 `fetchRawReplies`，用 `is_reply=1`、`fetch_level=1` 和上游 `max_id` 翻页；每页原始 JSON 写入带 SHA-256 的 `raw-replies.ndjson`，另有 SDK 字节、输入和结果的哈希清单。包装器不提供 Cookie 参数，也不从环境读取凭据文件。

站点可能在内存中签发匿名访客会话给 SDK；本适配器不读取、不导出、不持久化任何用户 Cookie 或令牌，结果只记 `auth=guest`、`cookie_file_read=false`、`token_read=false`、`browser_profile_read=false`。

## 线上实测

公开帖数字 ID `5352434046339577`（人民日报发布的主题 MV）先用旧适配器已有回执 `weibo-deep-1000-1518/weibo-comments-result.json` 取得 11013 条根评，其中 729 条根带 `reply_count>0`、提示 2193 条回复；旧适配器读到 848 条内嵌回复和 576 条子评。

- 冒烟：5 条根、提示 161、读到 125 条回复、8 页、0 错误，原始回执在 `assets/live-receipts-1.6.144/weibo-sdk-smoke/`。
- 访客 SDK 的根评流 `flow=1` 60 页读到 1181 条、`flow=0` 60 页读到 318 条，并集 1361 条；和旧 11013 条根评 ID 重合 1360 条，只多 1 条。根评窗口没有实质扩展，因此本轮只用 SDK 做子回复扩展。
- 子回复抽样中，提示 2 条读到 2 条、提示 7 条读到 7 条、提示 13 条读到 12 条、提示 1 条读到 1 条，证明 `is_reply=1` 的公开端点可独立读取楼中楼，不依赖登录。
- 直连同一个 `weibo.com/ajax/statuses/buildComments` 请求而缺少 SDK 访客上下文时返回 `ok=-100`，说明可复现性依赖站点签发的匿名访客上下文；适配器只能通过随包 SDK 访客模式取得，不能写成普通无会话 GET。

## 边界

729 条根的完整结果、页数、错误和覆盖数见本目录结果 JSON 与 `goal-progress-1144.json`。即使读数高于旧样本，也不是全量树：被隐藏、删除、审核中或落在匿名窗口外的回复仍未知；提示总数不等于覆盖数。任何后续“全量回复树”说法都必须重新取得原始回执并核对哈希。

完整回执在 `assets/live-receipts-1.6.144/weibo-sdk-full/`：729 条带回复提示的根评，704 条实际读到回复，提示 2193，读到 1938 条唯一回复，741 页公开原始 JSON，0 错误。`raw-replies.ndjson` 24,231,384 字节、741 行，SHA-256 `974d10f6de9651395ad1111d3bae47d9a63bebcc98e047dacaa2fa7936369383`；SDK、输入和结果哈希见同目录 `manifest.json`。和旧回执的 1218 个唯一内嵌/子评 ID 相比，旧 ID 全部被覆盖，另有 720 个此前未读到的回复 ID。平台仍提示 13647 条评论，本结果只是更宽的匿名有界样本，`complete=false`。
