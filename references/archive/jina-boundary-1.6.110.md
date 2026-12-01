# Jina 公共阅读器匿名边界复核（1.6.110）

2026-11-20 用 `https://r.jina.ai/` 对表中受阻平台做匿名复核，原始正文与逐文件 SHA-256 保存在 `assets/live-receipts-1.6.109/jina-boundary/`，汇总 `jina-boundary-report.json`（`key_used=false`、`paid_calls=0`）。HTTP 200 只说明阅读器返回内容，按 `final_url` 分类，不把登录/验证页算作正文。

## 本轮可读取原文

| 平台 | 测试链接 | 结果 |
| --- | --- | --- |
| 豆瓣小组话题 | `douban.com/group/topic/<id>` | 跳到带 `_i` 参数的原话题页，返回 5235 字节正文（已有 `research_douban_group_topic.py` 覆盖） |
| 闲鱼商品 | `goofish.com/item?id=<id>` | 返回 15184 字节商品正文与图片（已有匿名商品读取覆盖；聊天是私信，仍不在范围） |

## 本轮确认受阻（接口级证据）

| 平台 | 测试链接 | `final_url` | 分类 |
| --- | --- | --- | --- |
| 大众点评 | `dianping.com/shop/<id>` | `account.dianping.com/pclogin?redir=...` | 登录墙，匿名不可读评论 |
| 知乎 | `zhihu.com/question/<id>` | `zhihu.com/account/unhuman?need_login=true` | 真人验证 + need_login |
| 高德地图 | `amap.com/place/<poi>` | `amap.com/ssr/search` | 重定向到搜索页外壳，无 POI 评论原文 |
| 马蜂窝 | `mafengwo.cn/i/<id>.html` | 空 final_url，390 字节 iframe 提示 | 阅读器只拿到 iframe 外壳，无正文 |

这些是平台当前匿名边界，本轮不登录、不读 Cookie、不绕验证码、不轮换身份；Jina 是公共阅读器，不提供登录态。点评/知乎/高德/马蜂窝的完整评论或回复树仍依赖用户授权数据服务或本人登录，插件不会把搜索摘要或验证页写成原文。

## 与此前结论一致

本轮再次确认：扩大 DataXAPI 免密目录搜索（1.6.109）对豆瓣、QQ频道、点评、高德、淘宝/京东、闲鱼聊天、飞猪/携程/马蜂窝、贴吧、X 关注流、Threads 均 0 匹配；知乎官方评论 API 在本机出口返回 `403 need_login/unhuman`。剩余障碍的结构性原因仍是登录墙、真人验证、出口 IP 风险和授权数据服务计费，均为接口级可说明的边界，而非适配器缺陷。
