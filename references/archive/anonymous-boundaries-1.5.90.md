# 1.5.90 微博 fetch_level 与 Reddit Redlib 边界

## 微博 reply fetch_level 可配置，但仍无新增匿名窗口

`research_weibo_comments.py` 新增 `--ajax-reply-fetch-level {1,2,3}`，默认 1；参数进入 PC AJAX reply 请求并写入回执，便于逐档复核。

线上测试帖 `5352434046339577`、根评论 `5352434286985545`：直接请求 `fetch_level=1/2/3` 都得到 `ok=-100` 并跳 `login.php`；适配器使用站点自签发的匿名 visitor（只在内存）后不再跳登录，但 `fetch_level=2` 的 10 个 reply 请求都是 HTTP 200、0 行、`EMPTY_BATCH`。因此两种现象要分开记：无 visitor 是 `NEED_LOGIN`，有匿名 visitor 是空批；都不能当作更深层回复。回执：`weibo-fetchlevel2-1832`。

## Reddit Redlib 新实例与匿名天花板

本机代理下 `safereddit.com`、`redlib.ducks.party`、`redlib.tiekoetter.com` 首次请求返回真实帖子 DOM（单页 200 条评论），已加入 `research_reddit_redlib.py` 实例表；Anubis/Cloudflare 的 `Verifying your browser`、`Making sure you're not a bot`、`Just a moment` 等页面现在识别为 challenge 并跳过，不尝试解答。

公共阅读器读取 Redlib 同一帖子得到 200 条评论及 `more_cursor`（提示剩余 4193）。该 cursor 经 Jina 继续请求遇到 Cloudflare，按边界停止，不绕验证。把 cursor 直接喂给 Reddit 公开 GQL 得到 193 条评论，但全部已存在于 8976 节点并集中，没有新增。Redlib 首屏并入归档并集只新增 5 个节点。原始证据：`redlib-px-*.html`、`redlib-jina.txt`、`redlib-jina-more-raw.txt`、`reddit-redlibcursor-gql-probe.json`。所有结果仍 `complete=false`，提示数只作覆盖线索。

本轮没有取得新的登录态、Cookie、令牌或浏览器 profile，也没有绕过验证码或地区封禁。