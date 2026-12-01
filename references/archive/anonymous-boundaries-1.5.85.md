# 1.5.85 匿名边界：TikTok 回复树扩展与包内 SSR 元数据工具

本版保留所有 `complete=false` 边界，只把已经实测的匿名路线固化到插件包。

## TikTok：回复树按公开 reply_total 批量展开

`research_tiktok_comments.py --mirror-first --include-replies --max-reply-roots 100` 在同一公开视频 `7304809083817774382` 上实测读到 932 条唯一主评、47 个有回复提示的主评和 112 条子回复，其中 41 个回复线程达到镜像自己的 total 提示。回复来自 TikWM 匿名镜像的 `https://www.tikwm.com/api/comment/reply`，按 `video_id + comment_id` 翻页；6 个线程在游标耗尽后仍少于提示数（例如 17/20、10/13），属于镜像窗口上限，适配器保留原始页回执和 `replies_complete=false`，不冒充完整树。主评提示 2957，932 条仍是匿名窗口样本。

回执：`work/social-platform-audit-20261118/tiktok-replies-full-1735/tiktok-comments-result.json`。

## 包内 TikTok SSR 元数据工具

插件新增 Apache-2.0 的 `tamnd/tiktok-cli` v0.2.1 Windows 二进制：

- `assets/tiktok-cli-0.2.1/tt.exe`，SHA256 `c135de98863278018f5bb2c8c8307c9a4402b2c2c75d8932014ecb3e388ed424`。
- 上游 release `checksums.txt` 校验一致，`LICENSE` 与原始校验文件随包保存。
- `scripts/research_tiktok_cli_meta.py` 只调用 `tt video` 的 SSR 公开页面记录；显式浏览器 User-Agent，可选调用者代理，临时 data-dir 在进程结束后删除，不读取或保存用户 Cookie、登录态、令牌、浏览器 profile。
- 线上东京出口读到视频 id、描述、作者、公开计数；`complete=false`。不带浏览器 User-Agent 时站点返回 WAF 挑战，适配器把退出码 4 分类为 `site_waf_challenge` 并停止，不重试、不绕过、不轮换身份。
- 该 CLI 的 `comments`、`search`、`posts` 走 API plane，在同一出口返回退出码 4；因此本版只封装 SSR 元数据，不用它声称评论或搜索覆盖。同一东京出口的安装后复核又出现一次 WAF 退出码 4，说明 SSR 结果也会受站点当时风控影响；适配器把两种情况分别记为 `video_record_read` 与 `site_waf_challenge`。

回执：`work/social-platform-audit-20261118/tiktok-cli-wrapper-live-1740/tiktok-cli-meta-result.json`。

## 本轮负面复核

- X：`api.fxtwitter.com/status/<id>` 仍能读公开单帖；`/search` 404，`api.vxtwitter.com/search` 403，twstalker 403，GetXAPI viewer 需要真人验证。公开索引回退仍是匿名搜索的可用边界。第三方 x-cli 的公开说明也把 search 列为 tier 2 session，不作为无登录路线加入包。
- Instagram：`i.instagram.com/api/v1/media/<id>/comments/` 在移动和桌面 User-Agent 下都返回业务 `status=fail`；www 域同名路径返回登录/通用 HTML。
- TikTok：SSR 页面的 `itemStruct.comments` 为空，视频正文页不附带评论；回复仍靠公开镜像。

边界原因分别保存，不合并为“平台一定无数据”。
