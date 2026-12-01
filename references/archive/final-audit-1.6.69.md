# 1.6.69 最终审计：Jina Reader ConnectTimeout

## 问题与顺序

本机同时出现两类原因：`r.jina.ai` 的解析结果与 Jina 官方 Cloudflare 地址不一致，且在当前出口上 443 连接超时；Jina 项目的公开 issue #1237 记录了中国大陆 `jina.ai` 域名 DNS 污染，并明确给 Reader 用户 `r.jinaai.cn` 作为接口、参数相同的替代入口。此前把所有失败写成「浏览器接入不可用」是不准确的。

| 检查 | 本轮实测 |
| --- | --- |
| 本机 DNS | `r.jina.ai` 曾返回 `208.43.170.231` 等非 Jina 地址；DoH 返回 Cloudflare 段 `172.67.70.54`、`104.26.11.242`、`104.26.10.242` |
| 全局 Reader | `https://r.jina.ai/https://example.com` 直连 ConnectTimeout；经本地 7890 代理为 SSL EOF |
| 官方中国镜像 | `https://r.jinaai.cn/https://example.com` HTTP 200，374 字节，完整 `Title/URL Source/Markdown Content` |
| 官方依据 | Jina Reader README 给出 `https://r.jina.ai/https://your.url`；issue #1237 的维护/运营回复给出 `r.jinaai.cn` 与 `s.jinaai.cn` 过渡域名 |

原件的 URL、字节数、SHA-256 见 `assets/live-receipts-1.6.69/manifest.json`。

## 代码修复

新增 `scripts/research_jina_reader.py`：官方中国镜像优先，仅连接、超时、SSL 或 URL 传输错误时回退一次全局入口；HTTP 4xx/5xx 不回退；每次请求最多一个备用端点。回执记录 `reader`、`reader_attempts`、`endpoint_failover_attempts`，不保存 Cookie、令牌、认证头或浏览器 profile。

七个直接 HTTP 调用点加上一个复用该调用的适配器全部改接：`research_public_reader.py`、`research_public_source_reader.py`、`research_ctrip_ask.py`、`research_ctrip_travel.py`、`research_mafengwo_weng.py`、`research_qq_channel.py`、`research_facebook_jina_comments.py` 与 `research_instagram_jina_comments.py` 中的读取函数。马蜂窝移动 HTTPS 目标在本地仍超时时，只把公开 `http://m.mafengwo.cn/weng/detail?id=...` 作为目标 URL 变体，由 Reader 跟踪到同一 HTTPS SSR 页，并在回执记录所用目标。

随包 Agent Reach 1.6.1 wheel 的 Web 通道原先也硬编码 `https://r.jina.ai/`。本轮做了最小本地补丁：镜像优先、传输错误回退，更新 `RECORD`、`SHA256SUMS` 和第三方声明；安装器现在逐字节检查已安装 Web 通道，发现旧入口才强制重装该 wheel。上游版本号保持 1.6.1，MIT 许可不变。

## 线上验收

| 入口 | 目标与结果 |
| --- | --- |
| public_reader | example.com，HTTP 200，374 字节 |
| ctrip_ask | askId 16826114，HTTP 200，8826 字节，问答正文可读 |
| ctrip_travel | 游记详情页，HTTP 200，51645 字节，1 个详情页链接 |
| mafengwo | weng 1738033707659078，HTTP 200，4371 字节，2 条可见评论 |
| qq_channel | pd.qq.com/g/tianshengshop，HTTP 200，8717 字节，正文和帖子可读 |
| public_source_reader | 豆瓣小组发现，HTTP 200，9617 字节，20 个主题 |
| instagram_jina_comments | DfajF1zvsbl，HTTP 200，8 条公开评论 |
| facebook_jina_comments | NASA 公开帖，镜像 200，但正文为登录墙，结果 `login_wall` |
| Agent Reach CLI | `web read https://example.com --backend jina` 返回正文，842 ms |

所有适配器仍 `complete=false`，样本不是完整回复树。Facebook 登录墙不是 ConnectTimeout，也不在该补丁的解决范围。全部 437 项离线测试通过；其中新增 Jina 适配器 3 项、Agent Reach wheel 补丁 3 项。
