# 1.5.65 Instagram 匿名 Relay 评论分页突破

旧结论「Instagram 登出态 GraphQL 只能返回 1675002」只在请求缺少页面自身匿名元数据时成立。公开帖子页在登出状态下会自己发出带完整元数据的 GraphQL 请求（例如 `fetchPolarisLoggedOutExperimentQuery`），服务器正常返回 JSON。新适配器在全新的非持久浏览器上下文中读取这些自动生成的匿名请求元数据，仅保存在内存，改换公开的评论分页 operation 与游标后继续翻页；没有登录、Cookie、令牌文件、浏览器 profile、验证码绕过或身份轮换，任何凭据值都不写盘。

## 路线

```
python scripts/research_instagram_anon_comments.py \
  --url https://www.instagram.com/p/<shortcode>/ \
  --output-dir <新目录> --proxy http://127.0.0.1:7890 --max-pages 250
```

- `--max-pages` 默认 200，范围 1–1000。
- `--proxy` 只接受无 userinfo 的 `http(s)://host:port`。
- 输出目录已存在回执时拒绝运行，不覆盖原尝试。
- 每页原始 JSON 留在 `raw/page-###.json`；`browser-summary.json` 只写公开评论、游标状态与计数，不写请求头或令牌。

页面 SSR 载荷中 `comments_connection` 所在对象的 `id` 形如 `POLARIS_<media_id>`，用它和 SSR 的 `end_cursor` 作为分页起点。之后每次请求把公开 operation `PolarisLoggedOutDesktopWWWPostCommentsPaginationQuery`、doc_id `29066632289630283` 与 variables `{after, first:24, media_id}` 放进同一份匿名请求模板。响应 `data.xig_polaris_media.comments_connection` 提供 `edges` 与下一页 `page_info`。遇到 `errors`、游标不前进或 `has_next_page=false` 即停止并记录原因，不自动重试。

## 实测

同一公开视频帖 `DfajF1zvsbl`，本机 7890 代理出口：

- 20 页探针：338 条唯一评论，`stop_reason=MAX_PAGES`。
- 250 页上限的完整运行：141 页后 `has_next_page=false` 自然结束，得到 **2462 条唯一评论**（全部有作者，2460 条有正文），`stop_reason=CURSOR_EXHAUSTED`。仍记 `complete=false`。
- 此前同一帖的匿名窗口：SSR 10 条、yt-dlp 10 条、Adlicio 95 条、ZocialComment 100 条。新路线把匿名可见评论提升到两个数量级以上。
- 旧路线复核：`instaharvest-v2 1.1.29` 的 `public.get_comments` 只使用旧 `query_hash bc3296d1…`，本机代理下返回 HTTP 401；embed/captioned 页的 `comment` 命中是 CSS 变量，没有评论节点；`/api/v1/media/.../comments/` 跳登录页。这些失败已作为证据保留，不写成可用路线。

## 边界

- 平台提示约 14721 条，匿名分页窗口结束后仍有巨大差额；提示数只作线索，不能据此声称全量。
- 匿名窗口 2462 条远低于提示约 14721 条；隐藏、删除、仅登录可见评论和完整嵌套回复树不在该路线范围内。`child_comment_count` 在该响应变体中为空，本适配器不提供子回复计数。
- `complete=false` 与 `cookies_read=false`、`token_file_read=false`、`credential_values_persisted=false` 同时保留在回执里。
