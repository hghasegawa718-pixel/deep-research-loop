# 1.5.68 TikWM 公开回复游标分页

## 关键更正

此前记录的「TikWM 回复 `reply_count` 取 20/30/50/100 都只返回 9 条」只测了 `cursor=0`。2026-11-18 用同一评论 `7304877760886588191`、同一视频 `7304809083817774382` 逐游标实测：

| cursor | 返回回复 | 响应 `cursor` | `hasMore` | 响应 `total` |
| --- | --- | --- | --- | --- |
| 0 | 9 | 9 | false | 9 |
| 9 | 13 | 22 | false | 20 |
| 18 | 4 | 22 | false | 20 |
| 50 / 100 | 0 | 原值 | false | 20 |

镜像的 `hasMore` 在仍有下一游标时也报 false；真正终止条件是空批次或游标不再前进。适配器现在按 `cursor` 推进，并把 `hasMore` 作为逐页提示保留。

## 改动与实测

- `read_mirror_replies()` 不再因 `hasMore=false` 停止；空批次或游标不前进时分别记录 `stop_reason=EMPTY_BATCH` / `CURSOR_EXHAUSTED`。
- `--reply-pages` 默认 1 → 10。
- 回执新增 `stop_reason`，每页新增 `has_more`。
- 线上适配器运行：视频 `7304809083817774382`，根评 `7304877760886588191`，3 页游标 0→9→22，17 条唯一回复（提示 20）。镜像跨页重复 5 条已去重；仍 `complete=false`，没有把提示数当作读数。

证据：`work/social-platform-audit-20261118/tikwm-reply-cursor-1810/result.json`、`tiktok-reply-pages-1810/tiktok-comments-result.json`。

## 约束

只用公开镜像匿名端点；不登录、不导入 Cookie/profile、不绕验证码或地区限制。公开镜像给出的回复是站点返回的有界样本，跨页重复与隐藏内容不允许被写成完整树。
