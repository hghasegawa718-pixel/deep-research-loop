# 1.5.47 Reddit Redlib 匿名评论树与抖音站点签名评论流

## Reddit Redlib

`research_reddit_redlib.py --url <公开Reddit帖子> --output-dir <目录> [--timeout 60]` 在全新非持久浏览器上下文中依次读取公开 Redlib 实例。2026-11-18 复核：`redlib.catsarch.com`、`redlib.freedit.eu` 出现 Cloudflare 真人验证；`redlib.hbubli.cc`、`redlib.zanity.net` 直接返回公开帖子页。测试帖 `1khbx7l` 两个实例各读到 39 条评论（14 根 + 25 子，提示 42），并集仍为 39 条。`research_reddit_gql.py` 与 Arctic Shift/PullPush 归档继续保留；新路线只补页面 DOM 中可见的公开树，不登录、不读 Cookie/profile、不绕验证码，结果 `complete=false`。

Tumblr oEmbed 裸短链解析复核失败：公开 oEmbed 端点重定向到站点首页，不能替代 `research_tumblr_resolve.py` 的公开索引解析或 `<blog>/<post_id>` 规范路径。

## 抖音站点签名评论流

`research_douyin_native_scroll.py --url <公开视频> --output-dir <目录> [--steps 30 --timeout 180 --proxy http://host:port]` 只记录页面自身在滚动中发出的同源 `comment/list` 响应 URL、状态与公开正文，不读 Cookie 值、令牌、登录态或浏览器 profile。测试视频 `7387714210857372940` 读到 3 页、13 条唯一评论，提示总数 152。`展开N条回复` 与 `点击加载更多` 按钮在本轮匿名上下文里落入登录覆盖层，独立回复端点仍不可读；响应内嵌子回复保留，`complete=false`。

## 边界

Tumblr oEmbed、Instagram 匿名分页按钮、抖音回复展开都已实测为死胡同或登录边界。所有新结果只代表可见样本；提示总数不作为覆盖证据。
