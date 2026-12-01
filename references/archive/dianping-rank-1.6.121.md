# 大众点评匿名榜单发现页突破与点评边界（1.6.121）

2026-11-21 匿名实测：`https://m.dianping.com/an/ranklist/musteat2023/page/index?cityid=1&ranktype=3`（上海必吃榜）在普通 HTTP GET 下返回 HTTP 200、71760 字节、`window.__INITIAL_STATE__` 服务端渲染数据。原始页面 SHA-256 `5ee0192e0310caf6bc483b093fb329e408c191665e5e44276bda6216f954eed1`，保存在 `assets/dianping-rank-1.6.121/`。

从 SSR state 匿名读到：

- `shopInfo.shopIds` **158 个真实店铺 ID**（整数，如 `1055837211`、`1000293082`）。
- `shopInfo.shopList` 10 条首屏店铺详情：店名、类目、商圈、人均价、星级、五年评分、上榜年数、推荐理由、标签和图片 URL。
- 城市、榜单类型、sceneId、年份和 `isLogin=false`。

这补上的是**匿名店铺发现**能力：此前只有携程美食点评等替代来源，现在能从原平台公开榜单页直接拿到真实店铺 ID 与首屏结构化详情，不需要登录、Cookie、令牌或浏览器 profile。适配器 `scripts/research_dianping_rank.py` 读这份内联 state，完整原文和解码结果按 SHA-256 留存，`complete=false`。

## 点评正文仍是明确边界

同一批店铺 ID 的公开详情页和点评页匿名复核（原始响应在 `live-discovery/dianping-1121/probe.json`）：

| URL | 匿名结果 |
| --- | --- |
| `m.dianping.com/shop/1055837211` | 302 到 `verify.meituan.com/v2/app/general_page`（`action=spiderindefence`） |
| `www.dianping.com/shop/1055837211` | 同上验证壳 |
| `m.dianping.com/shop/1055837211/review` | 跳 `mlogin.dianping.com/mlogin/smslogin` |
| `m.dianping.com/review/447860154` | 跳 `maccount.dianping.com/mlogin/smslogin` |
| `m.dianping.com/shop/1055837211/review/all` | `m.dianping.com/error/error_page` |
| `www.dianping.com/shop/1055837211/review_all` | 跳 `h5.dianping.com/app/app-m-user-growth` 空壳 |

前端 JS 里出现的 `/mapi/shoprank/musteatfirstscreen.bin`、`/mapi/shoprank/musteatshopinfo.bin` 需要站点 `encryptAndDecryptFetch` 签名；匿名直接请求分别返回 404/403 或服务配置错误。没有复现签名、读 Cookie 或绕验证码，所以点评正文、完整反应和评论树仍记为不可匿名取得。

用法：

```text
python scripts/research_dianping_rank.py --output-dir <目录> [--url <公开榜单URL>] [--proxy host:port]
```

原始榜单页、state 与结果均落盘；所有结果 `complete=false`，店铺发现不代表已读到点评正文。证据已并入 DRL 1.6.121 与 AWR 0.3.198。
