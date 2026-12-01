# 1.6.50 匿名路线复核与接口级边界

本轮没有新的可读评论路线；对上一轮留下的四个缺口做了新的联网实测，结论都写成可复核的回执，全部 `complete=false`。硬约束不变：不登录、不读 Cookie/令牌/browser profile、不绕验证码、不轮换身份。

## 高德地图

匿名浏览器打开 `https://www.amap.com/place/B000A8UIN8` 后被 302 到 `https://www.amap.com/ssr/place/B000A8UIN8`；网络里只有 `service/checklogin` 与天气请求，DOM 是地图外壳加扫码/短信登录面板，没有 POI 详情、评论或问答。搜索页同样 302 到 `/ssr/search` 并显示登录面板。详见 `boundary-1755/amap-place-1753.json` 与 `amap-probe-1752.json`。百度地图的公开 `choicepage` 路线不受此影响，仍是该类的实际可读来源。

## 飞猪

`https://www.fliggy.com/content/note`、`/content/d-2018072322172304621`、`/content/d-210106832183` 直连均在 25 秒后读超时；`https://m.fliggy.com/content/d-2018072322172304621` 返回 200 但标题是「淘宝网 - 淘！我喜欢」，无游记正文、评论或问答节点。携程问答/点评和马蜂窝公开短笔记仍保留为该类已验证的替代路线，不冒充飞猪原始内容。

## 知乎

`api/v4/comment_v5/articles/<id>/root_comment` 对六个不同文章 ID 都返回 HTTP 200、`data` 为空数组，paging 的 `next` 指回同一 offset，继续跟随不产生评论；`comment_v5/questions/...` 和 `comment_v5/answers/...` 返回 403 `need_login`。旧的 `api/v4/answers/<id>/comments` 路线此前读出 6/6，仍是回答评论的实际可读来源；文章评论、问题评论、圈子、盐选仍不可得。

## 快手

`https://m.kuaishou.com/short-video/3x939pzdn2kawvw` 返回「找不到该页面」，无网络评论请求；桌面公开页的匿名 DOM 评论仍是唯一路线，窗口 0–16 条波动；页内 `visionCommentList` 返回 400002 验证码挑战。

## 回执

`work/new-sources-20261119/boundary-1755/receipt.json` 列出五个原始文件及 SHA-256；`boundary-1750` 保留上一批知乎/飞猪/B站动态证据。
