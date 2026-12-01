# 1.6.20 新增 16 类信息源突破与匿名边界

本轮把用户列出的 16 类来源逐项复核。成功路线和受阻路线都保留原始回执，所有样本标 `complete=false`，平台提示数、价格与评论数只作 coverage hint。全程不登录、不读 Cookie/令牌/浏览器 profile、不绕验证码、不轮换身份。

## 新突破

- **B站专栏**：`scripts/research_bilibili_article.py --url https://www.bilibili.com/read/cv<id>/ --output-dir <目录> [--proxy ...] [--comment-pages 3]` 通过 `x/article/view` 与 `x/v2/reply/main?type=12` 读取公开正文和可见回复。线上 cv10879485 得到 1558 字正文、4 条回复；原始 JSON 与 SHA-256 留在 `work/new-sources-20261119/bili-article-1620b`。
- **豆瓣小组**：`scripts/research_douban_group_topic.py --output-dir <目录> [--proxy ...] --max-topics 8` 从 `group/explore` 取带 `_spm_id` 的一手公开链接，再读话题正文和回复。线上 8 个话题中 7 个正文可读，合计 337 条可见回复；裸 topic URL 会 403，所以不把直连失败写成普遍成功。证据 `work/new-sources-20261119/douban-topic-1620b`。
- **什么值得买**：`scripts/research_smzdm_article.py --article-id 9584794 --output-dir <目录> [--proxy ...]` 从公开文章 SSR 读取 20 条根评、26 条可见回复；父子关系由渲染顺序推断，原始 HTML 保留。证据 `work/new-sources-20261119/smzdm-comments-1620`。

## 匿名边界回执

`scripts/research_anonymous_boundary.py --target <名称> --output-dir <目录> [--proxy ...]` 对受阻来源做一次普通匿名请求，保存 bounded 响应、HTTP 状态和脱敏后的分类。目标：`kuaishou_graphql`、`zhihu_api`、`dianping_search`、`jd_comments`、`xianyu_item`、`ctrip_travel`、`mafengwo_note`、`wechat_channels`、`qq_channel`、`taobao_search`、`zhihu_circle`、`zhihu_salt`、`fliggy_home`、`amap_search`。线上回执在 `work/new-sources-20261119/boundary-1620b/`。

- 快手 GraphQL 匿名返回 `result=2`；在页面内由站点自行签名的请求返回 `400002` 并给出 captchaSession，说明评论/详情进入验证码或登录边界。
- 知乎答案 API 返回 403/40362，圈子列表与盐选专栏入口分别返回 404，公共阅读器跳 `unhuman`。
- 大众点评搜索跳登录、美团移动页跳验证；京东评论接口 `no access`，club 444/404；淘宝搜索跳登录。
- 闲鱼商品页返回登录/风控壳；商品列表仍可用 `research_public_source_reader.py` 读取有界卡片。
- 携程跳 `verify.ctrip.com`，马蜂窝返回 202 验证页，飞猪公开首页只有壳页。
- 微信视频号与 QQ 频道公开入口只到登录壳。
- 高德公开搜索进入 cookie probe 重定向，reader 只到 shell；同组的百度地图已由 `research_baidu_map_places.py` 覆盖公开 POI 与可见评论。

## 验收口径

`assets/new-sources-anonymous-audit-1.6.20.json` 把 16 类来源、路线、证据目录和边界逐项绑定。任何读到正文的适配器都不宣称全量；任何受阻项都必须有具体 HTTP 状态或页面标记，不能只写「不可用」。

## 1.6.23 后续突破

- **闲鱼商品详情**：`scripts/research_xianyu_item_mtop.py --url <公开商品URL> --output-dir <目录> [--proxy ...]` 先用匿名访客从 MTOP 网关获得短时 `_m_h5_tk`，在内存中计算签名并读取 `mtop.taobao.idle.item.info`。线上 item 843689572363 读到标题、完整描述、88.00 价格提示和 9 张图片；令牌与签名值不落盘，聊天区仍标登录边界。证据 `work/new-sources-20261119/xianyu-item-1622`。
- **快手作品元数据**：`scripts/research_kuaishou_h5_photo.py --url <公开视频URL> --output-dir <目录> [--proxy ...] [--probe-comments]` 用无需签名的 `c.kuaishou.com/rest/wd/ugH5App/photo/simple/info` 读标题、作者、时长、播放/点赞提示和媒体地址。线上 `3x5pf8ia4zc76tc` 得到播放提示 5129700、点赞提示 311370、2 个媒体地址；评论接口匿名直连 `result=2`，记为站点签名边界。证据 `work/new-sources-20261119/kuaishou-h5-1622b`。
- **边界补强**：高德公开搜索返回 `FAIL_SYS_USER_VALIDATE` 反自动化响应；QQ 频道公开帖子经站点 JS 校验后显示被删除/登录引导；搜狗微信 `/link` 进入 antispider 真人验证页；携程 `verify.ctrip.com`、马蜂窝 202 验证页、飞猪壳页均保留匿名回执。

## 1.6.24 受阻子表面复核

- 高德浏览器适配器 `research_amap_search_browser.py` 实测 `https://www.amap.com/search?query=火锅&city=110000`，在页面自签的 `/service/poiInfo` 响应里得到 `FAIL_SYS_USER_VALIDATE` 和脱敏后的 x5secdata 跳转；证据 `work/new-sources-20261119/amap-browser-1624`。
- `research_anonymous_boundary.py` 新增 `qq_channel_post` 与 `wechat_sogou_link`，QQ 公开帖返回站点 JS 挑战/帖子删除页，搜狗微信验证页返回真人验证要求。
- 16 类来源里所有仍受阻的子表面都在 `work/new-sources-20261119/boundary-1624/` 重新保存了本轮匿名回执，审计文件逐项绑定这些路径。
