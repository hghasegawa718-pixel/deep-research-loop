# 1.6.87 匿名窗口复核：可确认的边界与小红书子评实测

本轮只使用匿名、无需人工登录的路线。所有结果 `complete=false`；平台提示总数只是覆盖线索。

## 小红书：匿名子回复接口仍可读取，但下一页为空

用 `research_xhs_notes.py --host www.rednote.com --proxy http://127.0.0.1:7890 --limit 3` 新发现三篇带公开分享参数的笔记，再用 `research_xhs_rednote_comments.py --proxy ... --root-pages 8 --sub-pages 4` 读取。两篇笔记分别读到 10 根评 + 50 条子评（21 个请求页）和 10 根评 + 37 条子评（16 个请求页）。此前技能说明里“10 主评 + 10 回复”的浏览器 DOM 读数低估了这个签名接口的匿名窗口；其他模型应直接走 `research_xhs_rednote_comments.py`。

回执的 `page_log` 显示：根评第一页 `has_more=true`，第二页 0 行却仍 `has_more=true`；子评同样在 5 行后下一页 0 行。这不是游标写错，而是匿名窗口边界。1.6.87 起把这种模式明确记为 `anonymous_window_exhausted`，避免把 `has_more=true` 误当成还有可翻页数据。

- `xhs-rednote-1.json` SHA-256 `77c63e258a5200a36edd8fe4bbacaecc07b3dd6ae33c67ae3eddce04ae063d2f`
- `xhs-rednote-2.json` SHA-256 `33d12a4ccaa95446352f311e5dafd0d1256bc1dcf3fd1ee4cbb935673550f5bd`

同一笔记用 `xiaohongshu.com/explore` 的旧分享链接在新会话里落到 `error_code=300031`（笔记暂无法浏览）和 `error_code=300012`（当前网络存在风险）安全页；`rednote.com` 域名和签名客户端则成功。这里没有换账号、读取 Cookie 或解验证码。

- `xhs-risk-bridge.json` SHA-256 `4390a9834b936a4735f496a6f5aaf60a7767cad5110b32a353d0200e1154ae58`

## 仍然无法匿名突破的接口级证据

- Reddit：`api.reddit.com/comments/1khbx7l?raw_json=1&limit=500&depth=20` 在代理出口返回 403 网络安全挑战页（189908 字节），`api.reddit.com`、`old.reddit.com`、`www.reddit.com/comments/...json` 均同样；`gateway.reddit.com/desktopapi/v1/postcomments/...` 返回 HTML 外壳。只能继续用 Arctic Shift、PullPush、GQL、Redlib 并集。SHA-256 `13bcba13bd1bad5aace04e8a76880b710337a8d595224967e874401832cc203c`。
- 抖音：`aweme/v1/comment/list/reply/` 在本机代理下返回 200、160 字节，`comments=[]` 且末尾 `status_code=-99999`；`iesdouyin.com/web/api/v2/comment/list/reply/` 返回 `Url doesn't match`。独立回复端点仍无匿名正文，只有主评内嵌样本。SHA-256 `81715166c06dd0d6e06a6d53862faac0cc4d8c14a54989c4136658206cbecad9`。
- 飞猪：再次匿名打开同一商品页得到滑块验证壳；未尝试拖动、未重试绕行。既有成功页只读一个渲染窗口。SHA-256 `7e90d0d12c801640f3da2a99f50fea65bf682520cd6d3849887455d211d90e68`。

汇总证据：`anonymous-window-evidence.json` SHA-256 `5246689c28d145b214b0e4384bef3f16b69d920eaed288baf21fbb3875b89a29`。原始回执在 `assets/live-receipts-1.6.87/`。

## 结论

本轮没有把 X 受保护推文、Instagram 原生线程、微博深层评论、TikTok 地区出口、贴吧/飞猪验证码或各平台完整树写成已解除。小红书匿名子回复窗口从原先记录的 10 条提升到实测 50/37 条；其余项目只补充了当下接口级边界证据。
