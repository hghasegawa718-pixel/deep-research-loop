# 1.5.33 X 公开时间线翻页

## 发现

FxTwitter v2 的 `/2/profile/<handle>/statuses?count=100` 响应含 `cursor.top` 与 `cursor.bottom`。把 `cursor.bottom` 原样作为下一次请求的 `cursor` 参数，会返回更早一批公开推文；`bottom_cursor`、`max_id` 等猜测参数不会翻页。

适配器新增 `--pages`，只对 `timeline` 模式自动跟随 `cursor.bottom`：每页原始响应保存为 `x-public-page-<n>.json`，页回执记录 URL、HTTP 状态、哈希和响应码；按推文 `id`/URL 去重，重复数写入 `paging.duplicate_rows_skipped`。没有游标、上游错误或游标停滞时停止并记录原因。

## 实测

`@OpenAI`、`count=100`、`pages=10`：10 页全部成功，9 个游标，合计 178 条唯一公开推文，5 条重复被跳过，首条 `2122750124543926515`。同一账号此前单页只读到 19 条。

这只是公开镜像的匿名窗口，不是账号全部历史；关注流、受保护推文和登录后的首页时间线仍不可匿名读取。207 个离线测试通过。
