# 视频号评论：用户本机客户端桥路线（2.0）

脚本：`scripts/adapters/wechat/research_wechat_channels_wxdl.py`（`probe` / `comments` / `setup-guide`）。结果标记 `access_mode: "user_client_bridge"`，**不计入匿名覆盖**。

## 为什么要客户端

视频号原生评论 CGI（`finderGetCommentList` → `pc_findergetcommentlist`）只在微信客户端内通过 `WeixinJSBridge` / `h5AuthToken` 调用；匿名 HTTP 返回 401 或 `Cannot POST`（见 1.6.387/1.6.394 回执）。开源工具 wx_channels_download 把脚本注入用户自己已登录的微信 PC 视频号页面，再经本地 WebSocket 暴露 HTTP API。

## 已核实的 API（2026-11-25 读源码）

**ltaoo/wx_channels_download**（MIT，commit `892cdf7`，2026-11-23）
- 默认端口：API `127.0.0.1:2022`（`api.port`），MITM 代理 `127.0.0.1:2023`。
- `GET /api/status` → `data.version`；`GET /api/channels/status` → `data.available`（是否有已连接的视频号页面）。
- `GET /api/channels/feed/comment/list?oid=&nid=&next_marker=&comment_id=`：`oid` 必填；一级评论需 `nid`；传 `comment_id`（根评论 id）取该根的回复（注入脚本用 `rootCommentId` + `lastBuffer`, `direction=2`）。
- 响应：`{code,msg,data:{errCode,errMsg,data:{commentInfo[],countInfo{commentCount},lastBuffer,downContinueFlag}}}`；评论字段 `commentId, nickname, username, content, createtime, likeCount, expandCommentCount, levelTwoComment[], continueFlag, ipRegionInfo`。未连接时 `code=400 "请先初始化客户端 socket 连接"`。服务端缓存 60 分钟。
- MCP：`/mcp`（`mcp.enabled` 默认 false），工具 `get_wxchannels_video_comments`。
- 首次运行**由工具自己**安装根证书、设置系统代理（README："以管理员身份运行，首次打开会自动安装证书"）。

**nobiyou/wx_channel**（fork，commit `e73a239`，2026-11-17）：API `127.0.0.1:2026`（代理 2025，MCP 2027 带 token），同一路径，兼容 `object_id|oid`、`nonce_id|nid`、`comment_id`、`next_marker`；另有 `POST /api/channels/feed/comment/export`。脚本同时发送两套参数名，端口 2022→2026 自动探测。

来源：
- https://github.com/ltaoo/wx_channels_download/blob/892cdf7a177c9dd7b4b10c617f590eb8d0d44559/internal/adapter/wxchannels/routes.go
- https://github.com/ltaoo/wx_channels_download/blob/892cdf7a177c9dd7b4b10c617f590eb8d0d44559/pkg/scraper/wxchannels/inject/channels.ws.js
- https://github.com/ltaoo/wx_channels_download/blob/892cdf7a177c9dd7b4b10c617f590eb8d0d44559/pkg/scraper/wxchannels/types.go
- https://github.com/ltaoo/wx_channels_download/blob/892cdf7a177c9dd7b4b10c617f590eb8d0d44559/docs/public/openapi/channels/feed_comment_list.json
- https://github.com/ltaoo/wx_channels_download/blob/892cdf7a177c9dd7b4b10c617f590eb8d0d44559/internal/config/config.go
- https://github.com/ltaoo/wx_channels_download/blob/892cdf7a177c9dd7b4b10c617f590eb8d0d44559/internal/mcpserver/wxchannels_tools.go
- https://github.com/nobiyou/wx_channel/blob/e73a23945c4d378d788a155406648ee825767f7b/internal/api/search.go
- https://github.com/nobiyou/wx_channel/blob/e73a23945c4d378d788a155406648ee825767f7b/docs/API_QUICK_START.md

## 采集与完整性

根评论按 `lastBuffer` 翻页直到 `downContinueFlag=0`/marker 为空（重复 marker 判 `marker_loop` 停止）；`--with-replies` 时对 `expandCommentCount > 已有回复` 的根按 `comment_id` 翻回复。`complete=true` 仅当根 marker 翻尽且每个根的回复数 ≥ `expandCommentCount`。`countInfo.commentCount` 含折叠/隐藏评论，差值只作 `hint_gap`。字段兼容 camelCase/snake_case 与多层/扁平信封。

## 用户同意声明

> 本路线只连接**用户本人**下载、安装并启动的本地服务（仅 127.0.0.1），使用用户自己已登录的微信 PC。安装根证书、修改系统代理属于用户对本机信任链的决定，研究助手**绝不**代为下载、安装证书、改代理或启动 MITM；`setup-guide` 只打印步骤。用户可随时关闭工具并删除其证书撤回授权。

## 没有用户仍不可能的事

- 视频号原生评论/回复：必须有用户已登录的微信 PC + 本地桥（或付费 DataXAPI 等第三方，需用户 key）。
- **公众号文章评论**：已检查 wx_channels_download 的 `wxmp` 适配器——只有 `/api/mp/list|msg/list|article/list|biz/msg/list|page/content` 与 RSS，**没有评论接口**（`types.go` 仅含 `comment_id`/`show_comment` 元数据）；fork nobiyou/wx_channel 也只做视频号评论。未找到开源本地 API 暴露公众号评论列表；`appmsg_comment` 需客户端 `key/pass_ticket`，只能用户在微信内查看，或走付费 `dataxapi:wechat_mp`。
- 已删除、被折叠且客户端本身也不展示的评论：任何路线都拿不到。
