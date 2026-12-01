# 1.5.2 Apify 授权数据服务适配器

抖音的临时 CloakBrowser 直连视频页能读标题、描述、发布时间和指标，但评论区明确要求登录；搜索页也提示登录后查看更多。公开仓库 `zen-studio-labs/douyin-mcp` 提供由 Apify 承载的只读 Actor，公开 README 明确说明不需要抖音账号、二维码、Cookie 或中国手机号，按结果计费，Apify 免费层可试用少量预览。

新增 `scripts/research_apify_actor.py`：默认只规划，不联网；`--send` 时才从 `APIFY_TOKEN` 读取用户自己的 Apify token，调用 `https://api.apify.com/v2/acts/<owner>/<name>/run-sync-get-dataset-items`，保存原始 dataset 响应和回执。token 不写入包、参数、输出或日志，不自动重试。示例 actor `zen-studio/douyin-comments-scraper` 来自公开 README，但具体输入字段和价格以 actor 当前页面为准；插件没有替用户注册或付费，也没有发真实请求。

这条路线不改变 X 关注流、Instagram 原生会话、TikTok 出口、Tumblr 私密内容、微博更深层和 Reddit 挑战的边界。它把原本“需要抖音登录”的评论读取变成“用户可选择授权数据服务”，前提是用户自己配置 Apify token 并接受其计费。
