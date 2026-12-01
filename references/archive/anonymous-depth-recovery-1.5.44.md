# 1.5.44 匿名免费样本：ZocialComment

## 路线与边界

公开导出表单调用同源 BFF，无需注册：POST /api/guest-export/count 接收公开帖子 URL 并返回导出 ID、downloadToken、平台计数；POST /api/guest-export/start-free 用该 ID 启动一次免费导出；GET /api/guest-export/{token} 轮询状态；GET /api/guest-export/{token}/download?format=json&mode=raw&includeReplies=1 取回 JSON。适配器把四个原始回执分别落盘，不保存凭据，也不发送邮箱或发起付款。

服务免费档实测每帖 100 条评论；即使请求 includeReplies=1，免费样本仍不含回复。服务提示计数只作线索，不证明完整树。429、失败状态或轮询超时原样记录，不自动重试、不换身份、不绕验证码。

## 线上证据

- Facebook https://www.facebook.com/NASA/posts/1587860636042640：count 686，下载 100 行，唯一 ID 100，回复 0。
- Instagram https://www.instagram.com/p/DfajF1zvsbl/：count 14707，下载 100 行，回复 0。此前该帖匿名原生接口与 yt-dlp 均无法读到评论。
- TikTok https://www.tiktok.com/@tiktok/video/7304809083817774382：适配器端到端 100 行，提示 2950。

回执目录：work/social-platform-audit-20261118/zocial-live-1730/ 与 zocial-script-tiktok-1740/。所有结果 complete=false。

## 使用

先默认规划，再显式 --send：

    python scripts/research_zocialcomment_comments.py --url <公开帖子URL> --output-dir <新目录> --send

插件不打包该服务的账号或 Cookie；它只是把用户已经指定的公开 URL 发给公开导出服务。结果必须与站内原生、yt-dlp、归档或页面 DOM 的其他样本分开登记，合稿时按评论 ID 去重。

## 免费额度与追加探测

同一访客在同一天完成 3 次免费导出后，count 接口返回 HTTP 401 `Sign in (free) to keep exporting.`；适配器原样保存，不注册账号、不轮换身份。今天第 4 次尝试探测抖音 URL 时遇到该额度边界，未得到平台支持结论。LurkAPI、GetXAPI 与 SaveIGReel 的免费工具页面都弹 Cloudflare Turnstile，按不绕验证码的约束没有接入。Reddit 直连 `.json` 和经本机 7890 出口的 `.json` 分别是超时与 403；抖音独立 reply 端点在本轮再次超时，继续记为未解。
