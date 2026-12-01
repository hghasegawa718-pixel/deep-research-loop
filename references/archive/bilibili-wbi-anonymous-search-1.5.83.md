# 1.5.83 B站 WBI 匿名搜索

新增 `scripts/research_bilibili_wbi_search.py`：从站点公开的 `/x/web-interface/nav` 取 WBI 密钥，在内存里为 `x/web-interface/wbi/search/type` 请求签名。未签名的 `search/type` 返回 HTTP 412；签名后同一查询返回 200、`code=0` 和真实视频列表。支持 `--query`、`--pages`、`--page-size`、`--orders pubdate click dm stow default`，按 bvid 合并排序窗口，每页保存原始 JSON 回执和 SHA-256，正文去掉站内 `<em class="keyword">` 高亮标签。不读取用户 Cookie、登录态、令牌或浏览器 profile。

线上实测（2026-11-18，查询 `Qwen3.7`，pubdate+click 两排序，29 页请求）：

- 426 条唯一视频，`numResults` 提示 427，覆盖率线索 0.9977。
- 默认排序单窗口 22 页恰好 424 条，与提示数一致；加入 click 排序后多 2 条。
- 标题、作者、发布时间、播放/弹幕/点赞/收藏、时长、简介与视频链接均保留。

结果仍标 `complete=false`：提示数不等于完整集合，删除、会员专享和地区受限视频不在匿名窗口内。

证据：`work/social-platform-audit-20261118/bili-wbi-search-1624/probe.py`、`pages.py`、`bili-wbi-search-adapter-1624/bilibili-wbi-search-result.json`。