# 1.6.3 匿名边界与接口级证据复核

本版没有把登录墙包装成突破；以下每项都在当前出口或已保存的匿名原件上复核。

- **B站**：`BV1izsg6XELY` 用 20 页 × 49 根的 WBI 双排序与所有声明子回复读到 423 节点，提示 427，覆盖 99.06%。原始子页中每个根的 `page=2` 为 0 行，所有 237 个声明回复都已取回；旧版 `reply/main` 以 `ps=49` 返回 `upstream_code=-400 ps out of bounds`，不能替代 WBI。剩余 4 条不出现在当前匿名节点集合，样本仍 `complete=false`。
- **YouTube**：`LF9sd-2jCoY` 在 400 页、10000 节点上限、`top+new` 双排序下仍为 803 节点，其中 688 根 + 115 回复，提示 804；179 页后 continuation 结束。差额不是预算问题。
- **Tumblr**：`nostalgebraist/682571098666205184` 匿名 notes API 读到 2 条回复，提示也是 2，规范路径可达；裸 `/post/<id>` 的真人验证与私密博客仍不纳入。
- **Facebook**：tier0 读到 10 条公开评论和 7 个反应分布，移动页展开读到 6 条回复，提示 686。`plugins/comments.php` 的各参数变体都跳到 `feedback.php`；REA 场景 `ev_84754fe59c26076ae29c480b6bf3c134cdc654f5b1f70d4a2a147e184db457bd`（场景 SHA256 `6821c4b2c7118cb6f2b7f2ecdb9f5da73a97439d3b9c1dc148459fbc8eadd75e`）显示渲染后只有空插件壳，没有评论节点或评论列表请求。
- **抖音**：`7387714210857372940` 的页面原生签名流只读到 3 页/12 条根评，提示 152；原始回执记录 9 个“展开回复”按钮和 `login_cover=true`，页面只发 `comment/list`，没有 `comment/list/reply`。新候选 `douyin-comments-local` 明确要求用户自己的已登录 Chrome，不符合当前匿名前提。
- **XHS**：REA 场景 `ev_4b9f456d4d65ec5298b822a678e64e54b25343170fc1ca04d99f6a5959ad646f` 保留公开页 DOM/网络结构；APIReGen 对保存的匿名 HAR 重新生成 184 端点模型，`/api/sns/web/v2/comment/page` 只有 1 个首发样本，参数为 `cursor/image_formats/note_id/top_comment_id/xsec_token`，没有成功的下一页样本。旧探测中复制首发签名换 cursor 得到 406，不能把站点签名函数存在等同于可匿名翻页；不绕验证码。
- **Reddit**：同一测试帖 Arctic Shift 42 节点、官方匿名 Android GraphQL 40 节点，均为游标耗尽；归档/官方两个匿名窗口不同，不把 42 当实时全量。
- **授权路线排除**：Bright Data、Guaikei、EveryInfra、Crawlora 的 IG/FB/抖音/XHS scraper 仓库都要求用户提供的 API key；`rednote-trending-scraper` 需要 Apify token。它们保留为授权候选，不能计作匿名突破。

原始回执分别位于 `work/social-platform-audit-20261119/` 的 `bili-tree-recheck-162/`、`youtube-deep-recheck-162/`、`tumblr-notes-162/`、`facebook-tier0-162/`、`facebook-mobile-162/`、`facebook-feedback-rea-162/`、`douyin-native-scroll-162/`、`xhs-rea-evidence-162/`、`reddit-gql-1khbx7l-1600/`、`anonymous-boundaries-1600/`。XHS APIReGen 模型 SHA256：`eeaac4d4e2267249370ef5375399cb8089a48c7e1ac0e21e274cc1c6c5e30975`。所有样本继续标 `complete=false`，平台提示只作覆盖线索。
