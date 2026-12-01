# QQ 频道评论游标窗口（1.6.96）

本轮只测试匿名公开读取。目标帖为 `https://pd.qq.com/g/tianshengshop/post/B_a44ffc6a17930b001441152193706684680X60?subc=678095896`，回执目录为 `work/evidence/qq-cursor-1696/`，结果文件 SHA-256 为 `be35bf1317c832d8d55ca907259f051ccba9b9a9508261aa6537e76bd6fbc534`。

## 站点请求形状

包内浏览器桥新增可选的 `requestBody` 与 `headerNames` 观察，只记录目标 RPC 的公开请求字段和请求头**名称**。站点发出的 `GetFeedComments` 请求体为：

- `feedId`：公开帖子 ID
- `listNum=20`、`from=1`、`src=0`、`rankingType=1`、`replyListNum=1`
- `attchInfo=""`（首次请求为空）
- `channelSign.guild_number`：频道公开标识
- `extInfo.mapInfo`：空 tab/page 标识

回执只保存 `attchInfo` 是否出现及其 SHA-256、请求头名称列表，不保存请求头值、Cookie 或令牌。请求头名称包含 `x-oidb`、`x-qq-client-appid` 与 `traceparent`，说明这个 RPC 依赖站点自身客户端上下文。

## 实测结果

- 首次匿名响应：`retcode=0`、`totalNum=65`、`isFinish=1`，13 条根评和 12 条内嵌回复；原始响应 90,870 字节，SHA-256 `aa414c05ef0a31042b1ca413697e08ee1c971a076f06807b5f92f90aba5668b7`。
- 响应中的 `attchInfo` 含 `pageNum=2&offset=20` 与评论 ID 列表，但正文游标只以哈希记录在结果中。
- 使用同一站点 RPC，让页面自身请求在内存中把公开字段改成 `from=2` 并填入该游标：响应 `retcode=0`，`vecComment=[]`，新增 0 条根评；原始响应 2,059 字节，SHA-256 `094f79c4c51e5e840c41d78cd0496ad948918cc105f5d2716df4d0f892b12f37`。
- 不带站点请求头的普通匿名 HTTP POST 返回 HTTP 501；在页面里用缺少 `x-oidb` / `x-qq-client-appid` 的最小 `fetch` 重放返回 `retcode=150 no privilege`。
- 点击页面的 `.content-fold`（“展开回复”）没有产生新的评论 RPC，回复来自首次响应已携带的 `vecReply`。
- REA 浏览器场景观察记录了同一页面加载和站点请求头名称，但网络事务预算在评论 RPC 前耗尽，证据 ID `ev_fe91624b920bbf9ef4b5cf87538237950fc9124067d5f4a8a8104ed78be70706` 明确标为不完整，只用于确认该页面存在匿名浏览上下文，不作为完整评论证据。

## 边界

`totalNum=65` 是服务计数提示，和已读 13 根 + 12 回复并不相等；`isFinish=1` 与游标重放空批次共同表明当前匿名窗口已经到顶。更深层内容、隐藏评论和子回复树没有匿名公开端点可用。适配器对每条结果仍标 `complete=false`，不把提示数当作覆盖量，也不登录、不读取 Cookie、不绕验证码或轮换身份。

后续若平台公开接口变化，可用 `research_qq_channel_comments.py --probe-cursor` 重新做一次相同的匿名游标测试；新回执必须替换本页的证据 SHA-256，不能继承旧结论。
