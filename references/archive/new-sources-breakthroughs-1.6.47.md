# 1.6.47 QQ 频道匿名窗口边界

在站点自身匿名会话里用响应给出的 `attchInfo` 继续请求 `GetFeedComments` 第二页，返回 `code=0` 但 `vecComment` 为空；`rankingType` 取 0、1、2、3 也全部返回同一组 13 根评论（`listNum=50` 会被参数错误拒绝，`listNum=20` 可用）。因此 `totalNum=65` 很可能混合了点赞等互动计数，不能当作可读评论总数。

证据：`work/new-sources-20261119/boundary-1706/evidence.json`，输入为 `qq-paging-1703.json` 与 `qq-ranking-1705.json`。没有登录、Cookie 读取或令牌复用；深层回复树仍未证明，`complete=false`。
