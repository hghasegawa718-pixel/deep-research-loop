# 1.6.41 新增边界：B站动态站点 WBI 请求

`api.bilibili.com/x/v2/reply/main` 直连持续返回 HTTP 412 时，公开动态页本身仍能正常打开，并由页面生成 WBI 参数调用 `api.bilibili.com/x/v2/reply/wbi/main`。适配器 `scripts/research_bilibili_dynamic_browser_comments.py --dynamic-id <动态ID> --output-dir <目录>` 用非持久浏览器打开 `https://www.bilibili.com/opus/<动态ID>`，捕获站点自己收到的评论响应，保存原始 JSON 与 SHA-256，只投影评论正文、作者、时间和内嵌回复。

线上动态 `1270116370284019812` 读到 3 根评论，服务提示 `all_count=1192`。这与此前 direct 接口瞬时读数不同，不能合并计算；浏览器匿名窗口本身只有这 3 条可用。没有读取 Cookie、令牌或 profile，也没有直接重放 412 请求。`complete=false`。

证据：`work/new-sources-20261119/bili-opus-1677/capture2.json` 与 `live-1679/bili_dynamic_browser_comments/`。
