# 1.6.40 新来源突破：QQ 频道匿名评论

QQ 频道公开帖子页此前只有正文投影，评论与成员区未覆盖。本轮在真实匿名浏览器里抓到页面自己发出的请求：

```text
POST https://pd.qq.com/qunng/guild/gotrpc/noauth/trpc.qchannel.commreader.ComReader/GetFeedComments
```

请求体包含 `feedId`、`guild_number`、`listNum=20`、`attchInfo` 游标等。直接在没有站点匿名会话的脚本里重放会返回 `code=150 no privilege` 或 `code=10005 backend error`，所以适配器不猜测令牌，也不用登录：它用非持久浏览器打开公开帖子，让站点自己发请求，并保存收到的完整 JSON 响应体。

线上帖子 `B_a44ffc6a17930b001441152193706684680X60` 的响应包含 `vecComment` 13 根评论和 12 条内嵌回复，`is_finish=1`，站点 `totalNum=65`。适配器 `scripts/research_qq_channel_comments.py --url <公开帖子URL> --output-dir <目录>` 逐条投影作者、正文、时间与回复，原始响应和 SHA-256 在 `work/new-sources-20261119/live-1675/qq_comments/`。没有读取 Cookie、令牌或浏览器 profile；提示计数与读数不一致，深层回复未证明，`complete=false`。
