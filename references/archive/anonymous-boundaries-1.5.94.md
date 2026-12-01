# 1.5.94 匿名路线复核：Facebook 插件页、X conversation 同帖与当前网络出口

本轮只记录 1.5.93 之后的新实测。用户已撤回登录/Cookie 授权，全部只读匿名路线，没有读取 Cookie、令牌、登录态或浏览器 profile；所有评论样本仍 `complete=false`。

## Facebook 公开评论插件与 mbasic 路线无效

`https://www.facebook.com/plugins/comments.php?href=<post>` 会跳转到 `feedback.php`。直接 HTTP GET 返回 400；用匿名 Edge 浏览器打开 `feedback.php` 返回 HTTP 200、HTML 约 19938 字符，但 `body.innerText` 为空、无 `script src`、无评论节点，也没有 ajax/graphql/comment 请求；headless 与 headed 相同。`mbasic.facebook.com/NASA/posts/1587860636042640` 返回较大 HTML，但大量登录入口、`?comment_id=` 没有暴露回复 permalink 或可用评论正文。插件页和 mbasic 都没有为现有 tier0/移动/Jina 有界样本增加评论或回复树。

证据：`work/social-platform-audit-20261118/fb-plugin-comments-2100/`（`probe.json`、`feedback.json`、`html.txt`、`net.json`）。

## X conversation 同帖复核：不是稳定新增窗口

新测试帖 `2032649981690261684` 用 `--pages 40` 得到 109 条回复，但与此前 `x-conversation-deep-1813` 的帖子 ID 不同，不能比较。同一测试帖 `2122750124543926515` 用 `--pages 60` 只得到 39 条回复，早先运行为 110/104 条。实时 conversation 数据波动大，没有可靠的新增覆盖；不要把一次较高读数改成通用上限或回算首轮成绩。

证据：`work/social-platform-audit-20261118/x-conversation-deep-2110/`、`x-conversation-samepost-2115/`、`x-conv-compare.py`。

## opencli 不是当前可执行入口

`research_agent_reach_setup.py` 与 `research_agent_reach.py` 引用 opencli，但 PATH 与 `.codex` 搜索均未找到独立 `opencli` 可执行文件。OpenCLI 的能力已作为包内 Agent Reach 资产存在；本轮没有新增可调用命令，也没有把它当成独立匿名工具。

## 当前网络出口可达性（2026-11-19）

短超时实测：Arctic Shift `/api/posts/ids` 与 `/api/comments/tree` 返回 200；FxTwitter `status` 返回 200；weibo m 域返回 302。Hugging Face datasets API、Jina reader、Reddit `.json` 直接请求、Instagram 直接页面、TikWM 在本机出口超时或 403。因此 Hugging Face Reddit 归档 Parquet 这条新线索本轮无法实测，不能声称已验证或已排除；保留为未解决的可达性边界。TikWM 403 与 1.5.93 的代理下可用结果不矛盾：出口变化会改变可达性。

证据：`work/social-platform-audit-20261118/network-recheck-2119.json`（本轮生成）。

## 边界声明

没有平台限制在本轮解除。Facebook 插件/mbasic、X conversation 深页、Hugging Face 归档线索、opencli 均没有增加匿名可读节点。下一步只在网络可达的新匿名路线上实测；任何新样本继续标 `complete=false`，提示数只作覆盖线索。
