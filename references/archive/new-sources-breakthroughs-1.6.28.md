# 1.6.28 QQ频道公开帖子与频道列表

`scripts/research_qq_channel.py --url <公开 pd.qq.com 频道或帖子URL> --output-dir <目录> [--proxy ...]` 按 URL 自动选择模式：

- 帖子：线上 `pd.qq.com/g/tianshengshop/post/B_6726...` 直接请求返回 EO_Bot_Ssid 校验脚本；公开 reader 渲染同一 URL，读到标题、发布时间、637 字正文和 13851 浏览提示。
- 频道 feed：`https://pd.qq.com/g/tianshengshop` 通过 reader 读到 10 条帖子链接及作者、预览和点赞提示，可作为详情读取入口。

原始 markdown 与 SHA-256 保存在 `work/new-sources-20261119/live-1628`。这是第三方渲染投影，不是腾讯一手 API 证明；成员可见板块、评论和回复树不读，所有结果标 `complete=false`。适配器不读取 Cookie、登录态或浏览器 profile，也不尝试执行站点的反自动化脚本。
