# 1.6.46 边界复核

快手：用普通桌面 UA 直接请求公开作品页，得到 75 KB 外壳，里面没有评论正文、`comment-item` 节点或 `__INITIAL_STATE__`。评论只在浏览器渲染后的 DOM 里出现，且是否渲染随轮次波动，这解释了 1.6.44/1.6.45 中 0–16 条的读数差异。

B站专栏：公开文章页的站点自身 `reply/wbi/main` 请求可用，但测试文章 `cv10879485` 只有 3 条评论，提示也是 3，没有超出既有专栏适配器的深度。

证据在 `work/new-sources-20261119/boundary-1701/evidence.json`，对应输入在 `ks-ssr-1699.html` 与 `bili-article-browser-1700/`。没有登录、Cookie 读取或验证码绕过。
