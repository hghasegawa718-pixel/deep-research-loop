# 1.5.69 微博 PC AJAX 回复游标分页

## 关键发现

公开 PC AJAX 回复接口 `/ajax/statuses/commentList` 返回体里的 `max_id` 与评论主列表属于不同游标族。把它直接放到下一页的 `max_id` 会得到 `ok=1, data=[]`。实测同一根评 `5352434353571174`：

| 请求游标 | 结果 |
| --- | --- |
| 响应自带 `max_id=142743593381973` | 第二页 0 条 |
| 批次最后一条回复 ID | 第二页 20 条，提示仍 70 |
| 继续用最后一条回复 ID | 第三页 20 条，第四页 1 条重复后终止 |

因此适配器改为用批次中最后一条回复 ID 推进；`is_reload` 首页为 1、后续为 0，`max_id_type=0`，`flow=0`。

## 实测与边界

- 独立游标探针：4 页累计 **41 条唯一回复**（提示 70）。
- 安装前源码适配器：根评 `5352434353571174` 的 4 页里新增 31 条回复；另外 10 条已在嵌入回复/子评里，去重后不重复计数。`complete=false`。
- 回执新增 `ajax_reply_pages` 参数（默认 10）和每个根评的 `pages`、`returned`、`stop_reason`、`complete`。
- 只使用站点匿名访客会话，Cookie 只在内存，不落值、不读用户 profile，不绕验证码或登录。

证据：`work/social-platform-audit-20261118/weibo-reply-pages-1812/`、`weibo-reply-lastid-1812/`、`weibo-reply-variants-1812/`、`weibo-reply-pages-adapter-1812/`。

## 仍未解除

更深层回复、隐藏/删除评论、登录态回复仍不在匿名窗口；平台提示数只作线索。
