# 小红书/rednote 内联 SSR 状态读取（1.6.113）

`xiaohongshu-cli` 指出 note/feed 走服务端渲染 `window.__INITIAL_STATE__`，匿名可读；comments/search 需要登录 Cookie。本轮据此实测并封装纯 HTTP 适配器。原始回执在 `assets/live-receipts-1.6.112/xhs-ssr-state/`，汇总 `xhs-ssr-state-report.json`（`key_used=false`、`paid_calls=0`）。

## 适配器

```text
python scripts/research_xhs_ssr_state.py --url '<公开笔记URL，带xsec_token>' --output-dir <目录> [--proxy http://host:port]
```

只用 urllib 请求公开页面，解析内联 `window.__INITIAL_STATE__`；不启动浏览器、不读 Cookie/令牌/profile、不登录、不绕验证码、不轮换身份。HTML、原始 state 子串和解码结果都带 SHA-256 回执。JS 字面量清洗限于 `undefined→null`、`new Set/Map(...)→[]/{}`，不改变原文回执。

## 实测结果

同一公开笔记链接：首次 HTTP 200 拿到 363232 字节 HTML，`state.note.noteDetailMap.<id>` 含标题、正文（126 字）、作者、标签和互动计数（评论提示 147）。第二次同一链接落到 title 为「登录 - rednote」的空壳，没有 noteDetailMap；适配器返回 `login_shell`，不伪造正文。研究时遇到 `no_note`/`login_shell` 应换用已有的匿名浏览器路线 `research_xhs_notes.py` 或换新的公开分享链接。

## 评论边界（重要）

SSR 状态里 `comments` 为 `{list:[], cursor:"", hasMore:true, firstRequestFinish:false}`：正文在 HTML 里，评论列表是页面加载后由 JS 通过需登录的 API 取的。因此该适配器只读正文/元数据，评论仍返回 `complete=false`，不把 147 的提示当成已读 147 条。这解释了为何 `xiaohongshu-cli` 的匿名 note 能力不能补齐评论缺口。

## 与既有路线关系

- 正文/元数据：优先用这个轻量 HTTP 适配器；失败或登录壳时退回 `research_xhs_notes.py` 的浏览器 DOM 路线。
- 评论样本：`research_xhs_notes.py` / `research_xhs_browser.py` 的可见样本；完整树需授权数据服务或本人登录，不在匿名范围。
- 300012 IP 风险、`NeedVerifyError` 等按真实状态记录，不绕过。
