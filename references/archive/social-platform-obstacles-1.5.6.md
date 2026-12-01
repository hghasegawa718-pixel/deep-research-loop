# 1.5.6 社区搜索路径修复

针对“12 平台都搜了，但多数失败”的问题，新增 `scripts/research_platform_search.py`，把能修的公开搜索路径统一成有证据的适配器：

- B站 412：Python urllib 触发 WAF；改用带 UA 与 Referer 的 `requests` + 用户代理，公开 search API 实测返回 20 条视频候选。
- YouTube 超时：直连超时、普通代理 SSL EOF；用包内 `curl_cffi` 的 Chrome 指纹读取 `/results?search_query=`，解析 `ytInitialData`，实测 18 条候选。
- Tumblr 读取失败：`/tagged/<tag>/rss` 已 404；改读 `/search/<query>` 的 `___INITIAL_STATE___`，实测 14 条帖子。
- 微博跳登录：`s.weibo.com` 和 m.weibo.cn container search 在无账号时确实不可用；匿名访客会话只能读热搜榜，脚本返回 `need_login` 或 `fallback_results`，不再把失败写成成功。
- 小红书/TikTok 无站内结果：保留各自原有适配器；没有拿到结果时按真实分类登记，不伪装成平台无内容。

结果状态分为 `native_results`、`fallback_results`、`no_results`、`need_login`、`blocked`、`delegate`。计数和候选条目分开保存，便于上层判断社区证据占比，而不是一句“已检索”带过。
