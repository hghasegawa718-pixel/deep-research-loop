# AWR 能力接入：补 DRL 的四个维度缺口（1.6.395）

核对日期 2026-11-29。本文不是新授权，也不改变强制 28 源合同；它说明当研究缺口落在
「学术 / 专题 / OSINT / 历史」这四类时，可以直接调用本机已安装的 `agent-wholly-reach`
（下称 AWR），不必重新造轮子。

## 为什么需要这份文档

DRL 的 28 个强制源覆盖两类：

- 12 个社交平台（微博、小红书、B站、抖音、X、YouTube、TikTok、Tumblr、Instagram、Facebook、Reddit、贴吧）
- 16 个中国消费与本地生活平台（公众号、视频号、快手、知乎、豆瓣小组、QQ频道、大众点评、高德/百度地图、闲鱼、淘宝/京东、什么值得买、携程/马蜂窝、飞猪、B站动态/专栏/弹幕）

**缺口很明确**：没有学术检索、没有通用专题搜索、没有身份/邮箱/域名 OSINT、没有历史快照。
AWR 正好补这四块，而且**两边重叠极小**（只有微博/小红书/B站三处）。

## 四个缺口与对应入口

### 1. 学术检索（DRL 完全没有）

```bash
agent-wholly-reach search "<query>" --limit 5
```

六个源全部免 key，2026-11-29 实测：

| 源 | 命中规模 | 特点 |
|---|---|---|
| arxiv | — | 预印本 |
| crossref | 1,027,319 | 文献元数据 |
| pubmed | 1,936 | 医学 |
| europepmc | 16,944 | 生物医学全文 |
| doaj | 2,053 | 开放获取期刊 |
| core | 3,875,512 | 开放获取全文 |

**排除了**：OpenAlex（3 次里 2 次 429）、Semantic Scholar（持续 429）、BASE（报错）。

### 2. 专题搜索（DRL 没有通用搜索）

开放式 Web 搜索**不可用**，2026-11-29 实测：

| 端点 | 真相 |
|---|---|
| `html.duckduckgo.com` | HTTP 202，页面含 `anomaly`+`challenge` |
| `searx.be` | HTTP 200 但标题是 `Verifying your browser…` |
| `baresearch.org` | HTTP 200 但标题是 `Making sure you're not a bot!`（Anubis） |
| `searx.work` | HTTP 200 但标题是 `Redirecting...` |
| 十个公共 SearXNG | 5 个关 JSON API，3 个 429，2 个连不上 |

**但专题 API 全开**：

```bash
agent-wholly-reach search "<query>" \
    --sources wikipedia,hackernews,github,openlibrary,stackexchange --limit 3
```

| 源 | 耗时 | 实测 |
|---|---|---|
| wikipedia | 1.4s | 3 条 |
| hackernews (Algolia) | 1.0s | 3 条 |
| github search | 1.6s | 3 条 |
| openlibrary | 3.2s | 3 条 |
| stackexchange | 1.2s | 3 条 |

### 3. OSINT：身份 / 邮箱 / 域名（DRL 完全没有）

**用户名跨站**：

```bash
agent-wholly-reach whois <username>            # 17s，maigret，带 uid
agent-wholly-reach whois <username> --deep     # 175s，三个工具合并
```

`torvalds` 实测：maigret 8 / sherlock 126 / wmn 71 → **合并 172**，**三方重叠只有 2 个**。

| 工具 | 独有 | 说明 |
|---|---|---|
| maigret | Twitter / Facebook / Pinterest | 有 uid，多策略检查 |
| sherlock | 77 个 | 400 站，状态码检查 |
| What's My Name | 42 个 | 691 站，内容标记检查 |

**邮箱**：

```bash
agent-wholly-reach email <address>            # holehe：33 站，会暴露邮箱给约 123 个第三方
agent-wholly-reach email <address> --profile  # 加 Gravatar：只发 MD5，不暴露邮箱
```

**域名**：

```bash
agent-wholly-reach domain <name>
```

四源并发：crt.sh（**156 子域**）+ hackertarget（51 host-IP）+ certspotter + dns.google（MX）。

### 4. 历史快照（DRL 没有）

```bash
agent-wholly-reach history <url> --fetch
```

| 目标 | 200 快照 | 正文 |
|---|---|---|
| github repo | 310 | 15,413 字 |
| python docs | 1,168 | 28,119 字 |
| PEP 8（页面已搬） | 173（停在 2022） | 47,509 字 |

**关键限制**：**社交平台无效**。微博 92 个快照，**零个状态 200**（全是 302 或 418）。
Wayback 只存重定向和反爬页，**拿不到社交平台的已删帖**。

## 还有两个入口

```bash
agent-wholly-reach feed /hackernews/best       # RSSHub（本地实例优先）
agent-wholly-reach get <url>                   # 八平台 + 三层网页提取
```

**`get` 的三层提取**（2026-11-29 实测）：

| 层 | 用时 | 适用 | 实测 |
|---|---|---|---|
| trafilatura | 2-3s | 静态页 | wikipedia 18,284 字，0 导航 |
| Jina Reader | 1.7s | 中间层 | wikipedia 35,526 字，0 导航 |
| Crawl4AI | 14s | JS 页 | quotes.toscrape/js **1,463 字**（前两层拿 0 和 256 字纯导航） |

**第八面墙是 Bluesky**：公开 AT Protocol，无 token 无 cookie，
`getPostThread` 一次拿 34 节点（1 root + 33 replies，深度 6）。

## 实测：五个入口在 DRL 的 run 里真能取数

在 `research_runtime.py init` 建出的 run（`c97261f9-87f6-411e-bb26-42a612cd7c92`，
28 源 `accepted`）之后，逐个跑了一遍，全部返回数据：

| 缺口 | 命令 | 结果 | 耗时 |
|---|---|---|---|
| 学术 | `search "retrieval augmented generation"` | **10 rows**，来自 arxiv + crossref + pubmed + europepmc + doaj | 54.5s |
| 专题 | `search "..." --sources wikipedia,github` | **4 rows** | 3.6s |
| OSINT | `whois torvalds --top-sites 15` | **6 sites**（首条 Twitter，带 uid） | 18.0s |
| 域名 | `domain github.com` | **156 子域 + 51 host-IP** | 5.1s |
| 历史 | `history github.com/soxoj/maigret` | **310 快照**（2020-08 → 2026-11） | 6.2s |

**5/5 全部 `ok`**。原始回执见 `C:/Temp/drl-awr-proof/proof.json`。

### 时长提示（按需选择）

| 命令 | 典型耗时 | 建议 |
|---|---|---|
| `search --sources wikipedia,github` | **3.6s** | 每轮都可跑 |
| `history` | 6.2s | 每轮都可跑 |
| `domain` | 5.1s | 每轮都可跑 |
| `whois`（默认 maigret） | 18.0s | 按需 |
| `whois --deep`（三工具） | **175s** | 只在身份是核心时才跑 |
| `search`（六学术源） | **54.5s** | 按需，可用 `--sources arxiv` 收窄 |

### 一个没验证到的点

`history` 这次返回 `body_chars: 0` —— 因为**没加 `--fetch`**。要正文必须显式要求：

```bash
agent-wholly-reach history <url> --fetch
```

加了 `--fetch` 的实测（第 14 轮）是 github repo 拿到 15,413 字。

## 调用纪律

1. **AWR 只读**，不做写操作，不碰 Cookie。
2. **`--proxy` 按域决定**：境外目标需要（`127.0.0.1:7890`），loopback 永不走代理。
3. **AWR 的输出是 JSON**，`ok` / `stop_reason` / `receipt` 三个字段必读；
   `stop_reason` 为 `EMPTY` / `ALL_INSTANCES_FAILED` / `TIMEOUT` 时是环境问题，不是「没有」。
4. **AWR 的结论要回到原文复核**：`search` 给的是标题和摘要，不是原文；
   `whois` 的命中只说明「这个 handle 在那个站存在」，不证明是同一个人。
5. **不要用 AWR 替代强制 28 源**：社交平台和本地生活平台的检索仍按
   [常驻强制 28 源](mandatory-28-sources-1.6.373.md) 执行。

## 已知不可用路径（省得重试）

| 路径 | 状态 | 证据日期 |
|---|---|---|
| 开放 Web 搜索（DDG/SearX/Marginalia/Brave 无 key） | 反爬拦截 | 2026-11-29 |
| OpenAlex / Semantic Scholar | 429 | 2026-11-29 |
| emailrep.io | 官方禁用免 key | 2026-11-29 |
| HIBP | 需付费 key | 2026-11-29 |
| Wayback 恢复社交帖 | 零个 200 快照 | 2026-11-29 |
| Bluesky searchPosts | 403 | 2026-11-29 |
| 小红书评论（匿名） | 461，连平台自己的浏览器都拒 | 2026-11-26 |
| 公众号留言 | 需 `wap_sid2` | 2026-11-26 |
| 视频号 | 需微信客户端 JSAPI 桥 | 2026-11-26 |
