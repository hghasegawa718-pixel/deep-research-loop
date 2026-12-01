# 1.5.93 TikTok 浏览器与游标复核

## TikTok SSR/浏览器路线不增加评论节点

无登录 Edge 页面（本机代理，新加坡出口）能取得约 490 KB HTML，`__UNIVERSAL_DATA_FOR_REHYDRATION__` 含真实视频描述与 `commentCount=2950`，但没有 `comment-item`、评论列表或评论请求；headless 与 headed 的 `window.scrollBy` 和 `mouse.wheel` 都没有触发 `comment/list`。REA `capture_browser_scenario`（正确 `action`/`wait_for_timeout` 契约）取得证据 `ev_3e33f60211124ae943cb45912c287c20fbc8543bf62f10791aa801e6e8220f20`：页面、网络与 DOM 均捕获，但没有评论接口。直连 TikWM 返回 `UPSTREAM_ERROR`，代理下才可用。

## TikWM 游标扫描复核此前 2419 根节点天花板

以 `url` + `video_id` + `count=50` 对 cursor 0 到 3150 每 50 一跳做完整扫描，共 64 页，得到 2419 个唯一根评论 ID；cursor 2750 起空批但 `next` 继续递增。与安装版 `tiktok-installed-deep-1571` 的 2419 根节点完全重合。旧记录中的 932 是早期较小预算，不是当前上限。提示数在不同运行中分别为 2750 与 2957，只作覆盖线索。所有样本仍 `complete=false`，回复线程是有界样本。

本轮没有登录、Cookie、令牌、profile、验证码绕过或身份轮换。