# 1.6.89 YouTube 同题并集与跨视频防串

`research_youtube_comment_union.py` 新增 `--invidious-tree <receipt>`（可重复）。Invidious 树回执的 `nodes` 按评论 ID 并入匿名 yt-dlp、Innertube、Adlicio 样本；同一 ID 若当时没有父子边而树里有，就保留更完整的那条。没有重新运行采集器时也能把结构样本与正文样本合并。

## 同题实测

视频 `dQw4w9WgXcQ`：本轮匿名 Innertube 读到 29 条（`youtube-innertube-dqw.json`），此前匿名 Invidious 树有 541 个节点和 241 条父子边。并集结果 **542 条唯一评论、241 条父子边**，比单用 Invidious 树多 1 条。平台提示 2462498 只是 hint；不同采集器的 hint 不按一个比例计算，因此本次 `coverage_hint=null`，仍 `complete=false`。

回执 SHA-256：`youtube-union-dqw.json` `e5efaf64c953ba7c8e68525dd8ee0c7edd81a63a4b42e0e4aca0da5f0df00c8b`；`youtube-innertube-dqw.json` `4acd213d194ed2b0b29e06ab86dd2801336766fdff7177f1c4c329e9541eaacc`。

## 防串修正

在加入树输入前，把 `LF9sd-2jCoY` 的 Innertube 样本与 `dQw4w9WgXcQ` 的 Invidious 树合并会静默得到看似更大的并集。1.6.89 从每个回执读取 `video_id`/`videoUrl`，声明不一致直接返回 `video_id_mismatch` 并停止；本轮真实复核返回 `declared=[LF9sd-2jCoY, dQw4w9WgXcQ]`，见 `youtube-union-mismatch.json` SHA-256 `640ce410a7fcfe341f3f153ba23647a51a2a65473a7bd08f01953aa1c1bdcca5`。`LF9sd-2jCoY` 自己的 Invidious 树新读数 157 节点，与原有 804 条 Innertube 样本并集仍是 804，说明同题窗口高度重叠，不虚报增量。

所有样本继续标 `complete=false`；不登录、不读 Cookie/令牌/浏览器 profile，也不绕验证码。
