# 1.6.29 新信息源突破与边界

本轮只记录实际线上验证的路线；所有结果 complete=false。

## 微信视频号

- 适配器：`scripts/research_wechat_channels.py --target <sph URL 或 sph id> --output-dir <目录> [--proxy ...]`
- 匿名 POST `https://channels.weixin.qq.com/finder-preview/api/feed/get_feed_info`，请求体只含 `baseReq.generalToken=""` 与 `shortUri`，带正常 Origin/Referer。测试视频返回 HTTP 201，公开正文 176 字、作者、点赞/收藏/转发/评论计数、封面、创建时间与 dynamicExportId 提示。
- `https://api.bugpk.com/api/wxsph?url=<公开 sph URL>` 公共解析器另读到完整描述、作者、1080p 媒体地址、372.69KB 和发布时间；签名 URL 与 token 只在内存使用，不写回执。
- 原始失败：`baseReq.generalToken` 带值时返回 401 `permission verification failed`，保留为接口级证据。
- 边界：测试帖评论计数为 0，评论树未验证；不声明完整。

## 微信搜一搜 / 公众号检索

- 适配器：`scripts/research_wechat_search.py --query <关键词> --page <页码> --output-dir <目录> [--proxy ...]`
- 匿名 GET `https://weixin.sogou.com/weixin?type=2&query=...&page=N&ie=utf8`，UTF-8 解码。每页 10 条结果，含标题、摘要、公众号名、Unix 时间戳；page=1 与 page=2 标题集合不同，分页有效。
- 搜索结果的 `/link?url=...&token=...` 是站点签名参数，仅内存解析。解析得到 mp.weixin.qq.com 链接后，微信返回“当前环境异常，完成验证后即可继续访问”；不绕验证。已知公开 `/s/<id>` 链接继续用 `research_wechat_mp_article.py` 读取正文。
- 边界：公众号正文不能由签名搜索链接可靠取得；搜索索引本身只是有界样本。

## 新增接口级边界

- 快手：`live.kuaishou.com/graphql` 评论查询 502；`www.kuaishou.com/graphql` 与 `c.kuaishou.com/rest/wd/photo/comment/list` 对真实 photoId 均返回 `result=2`。
- 知乎：`comment_v5/answers/.../root_comment`、`api/v4/answers/.../comments`、`comment_v5/articles/...` 直连和代理均 403；Jina 可读回答正文，但评论 API 回 433 字节警告页。
- 豆瓣：主题页本体可读，`?start=100`、`?start=200` 均 403，更深层回复未获得。
- 什么值得买：`/p2/` 到 `/p15/` 的 HTML 不含 `comment-content__text` 节点，未增加评论；首屏 SSR 仍为有界样本。
- 所有回执在 `work/new-sources-20261119/boundary-1630` 与 `live-1630`，保留 SHA-256；没有读取 Cookie、登录态或浏览器 profile，没有执行验证码或反自动化脚本。
