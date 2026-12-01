# 1.5.88 Reddit 完整归档树与 YouTube 覆盖上限

## Reddit

`research_reddit_archive.py` 现在接受 `--limit` 到 30000、`--start-breadth` 与 `--start-depth`，并把实际请求参数写入回执。`research_reddit_archive_union.py` 的响应上限同步提高到 30 MB，避免大树响应在 12 MB 处被截断成 `invalid_json`。

线上 `1xtzyoo` 的 Arctic Shift 树用 `limit=25000 --start-breadth 1000 --start-depth 1000` 读到 7938 个节点、最大深度 28，无折叠 `more` 节点；PullPush 同帖返回空数据，不能算作新增覆盖。把它和原有三种公开 GQL 排序并集后得到 8976 个唯一节点（原 8744，新增 232），平台提示 9072，`complete=false`。

同时修正 `research_reddit_receipt_union.py` 的 ID 归一：GQL 的 `t1_` 前缀与归档裸 ID 现在视为同一节点，`parent_id` 同样归一。修正前把两种写法当不同 ID 会得到 16682 的虚高计数，已保留错误回执 `reddit-union-arctic-1819` 作为反例，不能采用。

回执：`reddit-arctic-adapter-1819`、`reddit-archive-union-full-1823`、`reddit-union-arctic-canonical-1820`。

## YouTube

`research_youtube_comments_api.py` 在同一视频 `LF9sd-2jCoY` 上用 `--pages 400 --max-reply-threads 2000 --reply-pages 30` 读到 803/804 个节点（688 根、115 回复、179 页、0 失败页），低于此前 108 条的历史结果。提高回复线程预算后结果不再变化，continuation 队列已耗尽；剩余 1 条与平台提示的差额保留为边界，不伪造补齐。回执：`youtube-innertube-max-1816`。