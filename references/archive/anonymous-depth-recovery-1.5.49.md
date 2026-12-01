# 2026-11-18 抖音二级回复边界复核（1.5.49）

本轮继续遵守匿名约束：不登录、不读取用户 Cookie/令牌/profile、不绕验证码、不轮换身份、无需人工介入。所有评论计数仍是公开可见样本，`complete=false`。

## 已确认可用的匿名主评窗口

`https://www.iesdouyin.com/web/api/v2/comment/list/?aweme_id=<video_id>&count=50&offset=0` 用 `aweme_id` 参数返回真实 JSON（`comments`、`extra`、`status_code`）。在三个不同视频上各读到 10 条主评：

| 视频 ID | 主评数 | 样本 cid |
| --- | --- | --- |
| `7387714210857372940` | 10 | `7397955477126087459` |
| `7638924234848210222` | 10 | `7639176686609138481` |
| `7583600942332792101` | 10 | `7585724203811734321` |

`cursor`/`count`/`offset` 改变后仍是同一批 10 条，说明这是固定匿名窗口，不是可翻页的完整评论树。这个接口已由 `research_douyin_comments.py` 的 `legacy_comments()` 合并进现有结果，本轮确认其跨视频有效。

## 二级回复：四条路线均为匿名边界

上游公开源码 `Evil0ctal/Douyin_TikTok_Download_API` 的 `src/dtk/platforms/douyin/params.py` 指明二级回复端点为 `/aweme/v1/web/comment/list/reply/`，必填 `item_id`、`comment_id`，另有 `cursor`、`count`、`item_type=0`。按该参数形状实测：

1. 页面点击 `button.comment-reply-expand-btn`（`展开5条回复`）后没有发出任何 reply 网络请求，直接出现“登录后免费畅享高清视频 / 扫码登录 / 验证码登录”覆盖层。
2. 在视频页上下文用站点自身 `fetch` 调该端点，站点桥接会自动加上 `a_bogus` 并把主机改写为 `www-hj.douyin.com`，但响应体为空（HTTP 200、0 字节）；XMLHttpRequest 同样为空。
3. 把页面原生评论请求带签名的完整 URL 原样重放，以及只改 `cursor`/`count` 或改路径并补 `comment_id` 后重放，全部是 HTTP 200、0 字节。
4. 旧版 `www.iesdouyin.com/web/api/v2/comment/list/reply/` 与 `comment/reply/list/` 都返回 `status_code=1`、`status_msg="Url doesn’t match"`；改用 `cursor` 而非 `offset` 也一样。

分享页 `www.iesdouyin.com/share/video/<id>/` 跳回主视频页，`m.douyin.com/video/<id>` 返回 404。没有找到匿名可读的二级回复正文来源，因此适配器继续只读取主评响应中内嵌的 `reply_comment`，不伪造单独 reply 树。

## 证据

- `work/social-platform-audit-20261118/douyin-reply-click-net.json`：点击展开后的网络与 DOM。
- `work/social-platform-audit-20261118/douyin-page-fetch-probe2.json`、`douyin-page-fetch-probe3.json`、`douyin-xhr-probe.json`：页内 fetch/XHR 的空正文与签名 URL。
- `work/social-platform-audit-20261118/douyin-signed-replay.json`：签名 URL 原样/改参重放。
- `work/social-platform-audit-20261118/douyin-legacy-other-videos.json`：旧版主评接口跨视频复核。
- `work/social-platform-audit-20261118/probe_douyin_reply_cursor.py`、`probe_douyin_reply_click.py`、`probe_douyin_signed_fetch.py`、`probe_douyin_xhr.py`：可重复探测脚本。
- `work/social-platform-audit-20261118/douyin-share-probe.json`：分享页/移动页回退失败。
