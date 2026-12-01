# 1.5.70 X 公共 timeline / conversation 默认深分页

`research_x_public.py` 原先 `--pages` 默认 1，所以 FxTwitter 公共 bottom cursor 基本没有被跟随。只影响 `timeline` 和 `conversation` 两种可分页模式，其他模式不变。

实测同一公开帖 `2122750124543926515`：

| 页数预算 | 实际读取页 | 会话回复 |
| --- | --- | --- |
| 5 | 5 | 62 |
| 20 | 20 | 110 |
| 50 | 50 | 103 |

50 页没有继续增长，说明 20 页是较合适的默认预算；快速探测可显式传更小的 `--pages`。回执仍记录 `paging.pages_read`、`duplicate_rows_skipped` 与末次 cursor。

只用公开 FxTwitter 路由；不登录、不读 Cookie/profile、不绕验证码。公开窗口仍是有界样本，关注流和受保护推文不在范围内。
