# 快手子回复匿名门（1.6.100）

新增 `scripts/research_kuaishou_sub_gate.py`。公开视频页在桌面 UA 下渲染根评和“查看更多回复”控件；适配器点击这些控件，保存页面自己发出的 GraphQL 请求与响应，不重放签名、不读 Cookie/令牌、不解验证码。

## 实测

目标 `https://www.kuaishou.com/short-video/3x939pzdn2kawvw`。回执 [kuaishou-sub-gate-result.json](../../work/evidence/ks-sub-gate-adapter-1700/kuaishou-sub-gate-result.json)，SHA-256 `27d609f41cd84b25d62f4e9d49e5cf37cd2fda129c043cba13973c6b03333f1f`。

- 页面渲染后点击了 10 个 `.more-sub-expand` 控件。
- 站点自身发出 10 次 `visionSubCommentList` 请求，变量只包含 `rootCommentId` 与 `pcursor`。
- 10 次响应的 `subComments` 与 `subCommentsV2` 都是空数组，合计 0 条子回复，`complete=false`。
- 同一轮独立抓包 [network-summary.json](../../work/evidence/ks-sub-live-1700/network-summary.json) 也记录到相同空批次；这些是站点返回的真实响应，不是适配器伪造的空结果。

## 边界

这条路线证明子回复控件会触发真实匿名 RPC，但在当前匿名上下文里返回空数组。页面可能把更深内容放在登录或验证之后；适配器不据此声称端点全局不可用，也不把已有内嵌预览当成完整回复树。原始 GraphQL 正文按回执保存并附 SHA-256，不保存请求头值或用户状态。
