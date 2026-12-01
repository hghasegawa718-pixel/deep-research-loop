# 1.5.7 微博匿名搜索突破

桌面 `s.weibo.com/weibo?q=...` 无论用 Chrome 指纹、匿名访客会话还是 CloakBrowser，最终都会跳 `passport.weibo.com/sso/signin`，这是真实登录边界。

但 `https://m.weibo.cn/search?containerid=100103type%3D1%26q%3D<query>` 的移动端搜索页在临时 CloakBrowser 里对匿名访客渲染真实结果。实测“人工智能”返回 15 条可读微博，含作者、正文片段和详情链接。新增 `scripts/research_weibo_search.py`：临时 context、无 Cookie/profile 读取、可加用户代理，输出 `weibo-search-result.json` 并登记 `desktop_search_requires_login=true`。`research_platform_search.py` 的 weibo 分支已改为调用这个适配器，状态从 `need_login` 改为 `native_results`。

这不等于全量搜索：只保留当前渲染的卡片，不自动滚动无限页；桌面端搜索仍需登录。证据在 `work/social-v150-probe/live-157/weibo-search/weibo-search-result.json`。
