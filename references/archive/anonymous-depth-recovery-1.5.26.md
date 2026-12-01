# 1.5.26 匿名深度恢复：TikTok 回复树与 Reddit 归档核算

本轮只使用匿名公开路线，不读取用户 Cookie、登录态、令牌或浏览器 profile；用户已明确撤回登录授权。

## TikTok：TikWM 公开镜像可连续翻页并读完整回复

公开端点（无需凭据）：

- `https://www.tikwm.com/api/comment/list?url=<公开视频URL>&cursor=<n>&count<=30`
- `https://www.tikwm.com/api/comment/reply?video_id=<数字ID>&comment_id=<根评论ID>&cursor=<n>&count<=30`

2026-11-18 实测（代理出口 `http://127.0.0.1:7890`）：

- `https://www.tiktok.com/video/6718335390845095173` 的 `total=5712`；每次 30 条，`cursor` 每次递增 30。
- 连续 30 页得到 782 条唯一根评论；第 31 页遇到 `SSL: UNEXPECTED_EOF_WHILE_READING`，这是传输波动，不是平台声明结束。
- 一条 `reply_total=49` 的根评论通过 reply 端点读到 `total=55`，两页 30+25，去重后 55/55，`hasMore=false`；另一条 `reply_total=44` 也已可读。
- 旧误解：把 `INVALID_UPSTREAM_RESPONSE` 当成 TikWM 永久失败。实际是出口/瞬时状态；适配器现在保留原始回执并继续。

`research_tiktok_comments.py` 的改动：

- `--mirror-first`：先走公开镜像，原生接口失败也无需再盲试；镜像无结果才回退原生 TikTok 公开接口。
- `--max-transient-errors 0..5` 与 `--pause-seconds 0..30`：传输错误停留在同一 cursor 重试，带上限；超限记 `MIRROR_TRANSIENT_LIMIT`，不伪装成评论结束。
- 回复候选按公开 `reply_total` 从大到小选择；`--max-reply-roots` 上限 100、`--reply-pages` 上限 50。
- 每个回复线程按 `total` 与 `hasMore` 记录 `complete`；顶层 `coverage` 给出根评论、回复线程和平台 hint 的对照。
- 所有结果仍为 `complete=false`；满足 hint 只说明当前公开快照覆盖平台显示数。

## Reddit：Arctic Shift 树参数与独立 num_comments 核算

`https://arctic-shift.photon-reddit.com/api/comments/tree` 默认 `start_breadth=4, start_depth=4` 会折叠深层回复；插件现在显式传 `start_breadth=25000&start_depth=25000&limit=<N>`。

`https://arctic-shift.photon-reddit.com/api/posts/ids?ids=<id>` 提供帖子的 `num_comments`。测试帖 `1khbx7l` 的 `num_comments=40`，Arctic Shift + PullPush 并集读到 42 条唯一评论（含已删除/存档差异），因此“完整回复树未验证”应改为“并集已达到平台公开计数提示，但归档可能滞后”。

`research_reddit_archive_union.py` 新增：

- `coverage.meets_platform_hint`、`coverage.tree`（按 `parent_id` 重建父子关系）与 `post_metadata` 原始回执。
- 保留 `complete=false`：归档不是实时树，`num_comments` 只是公开提示。

## 未解除的限制（按匿名免手动规则保留）

- 抖音独立 reply 端点仍超时/签名不匹配；页面内嵌子回复可读，完整子回复树未声称。
- 小红书原生 API 仍触发 `NeedVerifyError`/461/471；带 `xsec_token` 的公开页只有有界样本。
- Instagram 评论 API 仍 `login_required`/`status=fail`/GraphQL 1675002；yt-dlp 只给有界样本。
- 微博更深层评论仍 `NEED_LOGIN`；X 关注流和受保护推文仍登录边界；Tumblr 私密博客和完整嵌套树不在匿名范围；Facebook 完整反应/回复树不保证。
- 不使用验证码破解、身份轮换或用户凭据；授权数据服务（Crawlora、Apify）仍只在用户明确配置密钥时由独立适配器调用，本轮没有使用。

## 验证

`python -m unittest discover -s skill/tests -p 'test_*.py'` → 197 tests OK。新增离线回归覆盖瞬时错误同 cursor 重试、持久错误上限、回复线程完整性、mirror-first 覆盖计数、Reddit 父子树与 num_comments 核算。

线上证据目录：`work/social-platform-audit-20261118/retries/tikwm-official-1518/`、`tikwm-real-1518/`、`tikwm-pages-1518/`、`tikwm-deep-1518/`、`tikwm-reply-1518/`、`arctic-tree-1518/`、`arctic-tree-full-1518/`。
