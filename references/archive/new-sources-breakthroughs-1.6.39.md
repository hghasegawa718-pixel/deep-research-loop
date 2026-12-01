# 1.6.39 新来源突破：百度地图公开评论接口

百度地图搜索响应 `map.baidu.com/?qt=s...` 中每个 POI 只附带一条评论，`content` 和 `user_name` 还是 base64 文本；此前适配器把编码串原样当成正文。1.6.39 先在 `research_baidu_map_places.py` 里安全地解码这类字段：只有完整 base64 且能解出 UTF-8 时才替换，其余保持原值。

进一步从公开评论页 `ugc.map.baidu.com/cube/comment/choicepage` 自带客户端脚本发现它调用的 JSON 接口：

```text
https://ugc.map.baidu.com/cube/comment/choicepage?data=1&uid=<POI uid>&tab=<1..5>&comment_sort=<tab>
```

注意 `new_data=1` 会让接口返回只有三条占位字段的空列表，正确的公开请求形状只带 `data=1`。五个 tab 并集在同一 POI `6b3f478ebf5dd0723310af64` 读到 **16 条唯一可读评论**，站点提示 `totalNum=28`。`pn`、`page`、`start`、`offset` 都不改变结果，所以这是有界窗口。

适配器：`scripts/research_baidu_map_comments.py --uid <POI uid> --output-dir <目录> [--tabs 1,2,3,4,5]`。每条 tab 响应原件和 SHA-256 保存在 `work/new-sources-20261119/live-1669/baidu_map_comments/raw/`；发现证据在 `baidu-comment-1667.html` 与 `baidu-comment-1668/main.js`。不读 Cookie、登录态或浏览器 profile，结果 `complete=false`。
