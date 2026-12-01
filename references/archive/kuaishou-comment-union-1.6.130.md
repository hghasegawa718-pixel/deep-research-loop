# 快手匿名评论双路线并集（1.6.130）

公开视频 `3x939pzdn2kawvw` 上，1.6.127 的 `teslaCommentList` GraphQL 路线匿名读到 25 根评 + 7 子回复（32 节点，根评提示 51），游标 `no_more`。2026-11-20 用同一视频改跑包内已有的 amagi H5 签名路线 `research_kuaishou_amagi_comments.py --photo-id 3x939pzdn2kawvw --number 100`，匿名取得 **32 根评 + 17 子回复 = 49 节点**，根评提示同为 51；它覆盖了 tesla 的全部 32 节点，并新增 7 根与 10 子回复。

原始结果、amagi 的 `video.json`/`comments.json` 回执和并集结果均留在 `assets/live-receipts-1.6.130/kuaishou-comment-union/`。新增 `scripts/research_kuaishou_comment_union.py` 按评论 id 合并两条匿名结果，保留真实 root/parent 边，逐份校验并复制回执 SHA-256，输出新增节点列表。

```text
python scripts/research_kuaishou_comment_union.py \
  --tesla <tesla-result.json> --amagi <amagi-result.json> --output-dir <目录>
```

实测并集：49 节点、32 根、17 子回复、相对 tesla 新增 17，结果 SHA-256 `ee842431e6f52804f58292547db5e61ffad757f12bda2f1326a0432cccf128ff`。旧的 `visionCommentList` 直接匿名请求仍需验证码，不重试、不解aptcha。平台提示 51 根，本轮 32 根仍是有界窗口；没有读取登录态、Cookie、令牌或浏览器 profile，所有结果 `complete=false`。
