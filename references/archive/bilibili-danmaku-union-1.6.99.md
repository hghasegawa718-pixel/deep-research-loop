# B站互动弹幕与分段弹幕并集（1.6.99）

新增 `scripts/research_bilibili_danmaku_union.py`，把两个既有匿名回执按 `oid` 绑定：元数据 `DmWebViewReply` 中的命令弹幕，以及 `dm/web/seg.so` 分段弹幕。两类内容是同一公开弹幕面的不同视图，不把计数相加为总数。

## 实测

公开视频 `BV1TZ4y1C7T5`，oid `530027054`：

- 元数据结果 [bilibili-danmaku-meta-result.json](../../work/evidence/bili-dm-meta-1699/bilibili-danmaku-meta-result.json)，SHA-256 `4abd8d9932ca2293f1f5b4192b34ff70c32bf5177537f5c7ca66ad9e9e7604a9`：提示 377 条，读到 3 条命令弹幕，类型 `#LINK#`（2700ms）、`#VOTE#`（17500ms，含问题和选项计数）、`#ATTENTION#`（62200ms）。`special_danmaku_urls` 为空，因此不能说存在特殊弹幕 URL；命令弹幕本身已由该接口给出。
- 分段结果 [danmaku-segments-result.json](../../work/evidence/bili-dm-segments-1699b/danmaku-segments-result.json)，SHA-256 `9ec040ed3fb88e9fbe3dfcbca992d14877e084212fd0b421594d2de05d166d2c`：3 段、80 条消息、75 条唯一普通弹幕。
- 并集结果 [bilibili-danmaku-union-result.json](../../work/evidence/bili-dm-union-1699/bilibili-danmaku-union-result.json)，SHA-256 `6b46fcf7dd354df04911b516fce910ca48338df3f7c56f932ec1a0421f4a9aa0`：75 条普通弹幕 + 3 条命令弹幕，保留命令类型、时间点和白名单内的 payload 摘要，丢弃未列入白名单的 payload 键。

运行命令：`research_bilibili_danmaku_union.py --meta-dir <元数据目录> --segments-dir <分段目录> --output-dir <目录>`。输入 `oid` 不一致时直接拒绝合并。

## 边界

元数据端点的提示数 377 与 75+3 不相等，差额未获匿名证据解释，可能是隐藏、删除或未渲染内容；结果仍为 `complete=false`。`special_danmaku_urls` 为空时不能凭空补出特殊弹幕链接。未读取 Cookie、令牌或浏览器 profile，也没有自动重试。
