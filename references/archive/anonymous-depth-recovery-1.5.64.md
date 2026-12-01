# 1.5.64 Facebook 匿名回复展开

2026-11-18 实测，约束不变：不登录、不读 Cookie/令牌/profile、不绕验证码、不轮换身份；所有结果 `complete=false`。

## 新能力

`research_facebook_mobile_replies.py` 默认在公开的移动端渲染页里，点击可见的“查看/全部 N 条回复”控件，再读取带有 `reply_comment_id` 的公开 permalink。每个点过的元素写入 `data-drl-fb-reply-expanded=1`，所以后续轮次不会把同一控件点回去造成折叠。`--expand-passes 2` 是默认上限，`--expand-passes 0` 或 `--no-expand` 可关闭。

同一帖子 `https://m.facebook.com/NASA/posts/1587860636042640?comment_id=1032857456032245`：

| 路线 | 回复 | 其他可见评论 | 展开点击 |
| --- | ---: | ---: | ---: |
| `--no-expand` | 3 | 10 | 0 |
| `--expand-passes 3` | 6 | 10 | 18 |

浏览器探针在点击前后分别计数：回复链接 3 → 6，根评论链接 23 → 30。第二、三 pass 没有新控件，说明该帖的公开展开窗口已耗尽；这不是完整回复树。

## 边界证据

`mbasic.facebook.com` 在同代理下三个 URL 变体都跳到 `login.php`，没有匿名轻量页可读；浏览器渲染的 `m.facebook.com` 公开线程仍可用。桌面 permalink 会重定向到 `www.facebook.com/...&_rdr`，但公开回复正文仍能渲染。

回复 `parent_hint` 仍来自公开 permalink 查询参数，不是服务器父节点证明。隐藏、删除、登录可见或“最相关评论”筛选掉的回复不在匿名窗口内。

证据：`work/social-platform-audit-20261118/facebook-reply-expansion-1564.json`、`facebook-expand-1564/`、`facebook-noexpand-1564/`、`facebook-mbasic-1564/`。
