# 1.6.95 Reddit 官方 JSON 与豆瓣话题窗口边界

## Reddit 官方 JSON 四个入口全部拒绝

同一帖子 `1khbx7l`，经本机代理出口、描述性匿名 UA，实测四个官方入口：

- `https://api.reddit.com/comments/1khbx7l?raw_json=1` → 403
- `https://www.reddit.com/comments/1khbx7l.json?raw_json=1&limit=500&depth=10` → 403
- `https://old.reddit.com/comments/1khbx7l.json?raw_json=1` → 302 到 `old.reddit.com/login/?reason=lor2`，最终 403
- `https://www.reddit.com/r/all/comments/1khbx7l/.json?raw_json=1` → 403

四个响应正文都是 189,908 字节，SHA-256 相同：`13bcba13bd1bad5aace04e8a76880b710337a8d595224967e874401832cc203c`。这说明是同一次网络层拦截，不是某个路径参数写错。原始回执与逐条 URL 在 `work/evidence/reddit-json-1695/receipt.json`。没有提交验证码、没有登录、没有切换身份。

结论：当前出口下 Reddit 官方 JSON 不可匿名读取，已有的 Arctic Shift / PullPush / GQL / Redlib 并集仍只是公开快照和有界窗口，不能写成实时全量树。

## 豆瓣话题的小窗口

公开话题 `506062472` 在匿名 mobile rexxar 接口下读到 40 条根评论，提示 40；单评论端点补出 13 条回复，提示 14。把 `--max-roots` 从默认提高到 600 后读数不变，说明这个话题本身没有更深的分页。回执在 `<TEMP>/douban-deep-1695`。这与此前另一话题 337 条回复的记录并不冲突，只是不同话题的窗口大小不同。

两条结果都保持 `complete=false`，没有把提示数或接口存在性写成覆盖证明。
