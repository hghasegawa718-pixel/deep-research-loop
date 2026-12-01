# 2026-11-18 匿名路线突破：Facebook 移动页回复正文（1.5.50）

约束不变：不登录、不读取用户 Cookie/令牌/profile、不绕验证码、不轮换身份、无需人工介入。

## 新发现

桌面 permalink `https://www.facebook.com/NASA/posts/1587860636042640?comment_id=...` 会跳登录页；但同一公开帖子的移动页 `https://m.facebook.com/NASA/posts/1587860636042640?comment_id=1032857456032245` 在全新匿名浏览器上下文里直接渲染目标根评论和回复正文。

实测：

- 目标根评：作者 `Edward Charles Haas V`，正文 “I've been watching too much I, Claudius. I read Roman Telescope and you can assume lol”。
- 回复 3 条：`1016859561262372`（Jacque Colbert）、`936824616122346`（Edward Charles Haas V）、`3577920752358723`（Jacque Colbert），均带 `parent_hint=1032857456032245`。
- 页面还有另外 3 条可见评论正文；页面提示 686 条评论，远端 tier 0 也只读到 10 条，因此这仍是样本。
- `mbasic.facebook.com` 同一链接会跳登录；移动页是可读入口。

## 适配器

新增 `scripts/research_facebook_mobile_replies.py`：

```
python scripts/research_facebook_mobile_replies.py --url <公开帖子URL> --comment-id <主评ID> --output-dir <目录> [--proxy http://host:port] [--scrolls 4]
```

它把 www 链接规范到 `m.facebook.com`，保留公开的 `comment_id`，用 `persist:false` 的临时浏览器读取页面；从 `a[href*="reply_comment_id"]` 提取回复 ID 与父评提示，从 `a[href*="comment_id"]` 的 base64 `comment:<post>_<id>` 提取可见评论 ID，再按渲染文本拆出作者、正文和时间。回执记录 `complete=false`、`authentication=none`、`cookies_read=false`、`profile_reused=false`，`parent_hint` 来自公开 permalink 参数，不冒充服务端已验证的 parent id。

## 证据与测试

- `work/social-platform-audit-20261118/facebook-mobile-replies-probe.json`：移动页正文与 `reply_comment_id` 链接。
- `work/social-platform-audit-20261118/facebook-mobile-live-3/facebook-mobile-replies-result.json`：适配器线上回执（目标根评 1、回复 3、其他可见 3）。
- `work/social-platform-audit-20261118/facebook-mbasic-probe.json`：mbasic 登录跳转对照。
- `tests/test_facebook_mobile_1549.py`：URL 规范化、凭据拒绝、正文分段与回复标记截断的离线测试。

完整回复树、反应全量和登录态内容仍不可得；适配器只提高匿名样本覆盖，不把它们写成完整树。


## 1.5.51 批量主评窗口

`--comment-id` 现在可重复或逗号分隔，在一次匿名浏览器会话里依次打开多个公开线程。线上用 5 个有回复提示的主评 ID（来自包内 tier 0 回执）实测读到 5 条目标主评正文和 6 条带父评提示的回复，回执在 `work/social-platform-audit-20261118/facebook-mobile-batch-1551/`。仍不读取 Cookie/profile，`parent_hint` 仍来自公开 permalink，结果仍 `complete=false`。


## 1.5.53 嵌套 permalink 与全量主评批次

把回复 ID 当 `comment_id` 传给移动页时，站点会打开它所属的父线程，而不是该回复自己的子线程；因此适配器新增 `resolve_targets()`，给这类目标标 `requested_id_is_reply=true` 和 `resolved_root_id`，避免把回复 ID 误报成主评 ID。线上对照 `facebook-nested-1553` 证实 3 条回复仍属于父评 1032857456032245，没有更深层回复。

另用 tier 0 回执里的 10 个主评 ID 批量实测（`facebook-allroots-1553`）：读到 10 条根评正文、6 条回复、3 条其他可见评论。页面提示 686 条，仍 `complete=false`。
