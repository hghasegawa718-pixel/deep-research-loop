# 1.5.89 抖音公开评论窗口并集

`research_douyin_comments.py --count 50` 的匿名浏览器窗口在同一视频 `7387714210857372940` 上读到 50 条主评，平台提示 152，`has_more=1`，`cursor=50`；继续 `--cursor 50` 再读到 53 条，其中 29 条是新增。之后 `cursor=100/150` 的 web API `has_more=0`，只重复旧版 H5 的 10 条样本，没有新增。

新增 `research_douyin_window_union.py` 用公开 `cid` 确定性地合并多窗口回执：四个窗口得到 79 条唯一主评、提示 152，`complete=false`。此前 5 条主评、1 条内嵌回复的记录只是更小窗口，不是该视频的匿名上限。回执：`douyin-count50-1828`、`douyin-cursor-50-1828`、`douyin-window-union-1828`。

子回复仍未突破：`iesdouyin` 的 comment list 不返回 `reply_comment` 数组，正确形态的 reply endpoint 返回 `Url doesn't match`；浏览器页 reply 请求仍是 200/0 字节或超时，不伪造。

本轮另外两条负面复核：Facebook 逐个 `comment_id` 打开公共阅读器没有超过初始 13 节点和 3 个回复 ID；TikTok TikWM 镜像 `hot=1`、不同 `count` 与官方移动 `api.tiktokv.com` 都没有新增可用评论窗口。