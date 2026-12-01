# 1.5.34 X 会话回复翻页

FxTwitter v2 `/2/conversation/<id>?ranking_mode=recency` 的响应含 `cursor.bottom`。把该值作为 `cursor` 参数再次请求，会返回下一批回复；适配器现在对 `timeline` 与 `conversation` 都启用 `--pages`，分别合并 `results` 与 `replies` 并按 ID 去重。

实测帖 `2122750124543926515`：5 页全部成功，回复数从单页 25 增至 62，重复 0。搜索模式的游标下一页返回 404，因此不对 search 启用自动翻页。

仍不是完整树：登录后的关注流、受保护推文不在匿名范围；结果继续标 `complete=false`。208 个离线测试通过。
