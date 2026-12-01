# 1.6.125 抖音 a_bogus 深分页突破

本轮把 Evil0ctal/Douyin_TikTok_Download_API V5.1.12 的纯 Python `a_bogus` 签名器审计后按 Apache-2.0 内置进插件，用于匿名深分页读取抖音公开视频主评论。签名器本身只做确定性计算，不联网、不读取 Cookie、令牌或浏览器 profile；公开请求在全新匿名浏览器上下文里以本地生成的访客参数发起。

## 上游与许可

- 上游：https://github.com/Evil0ctal/Douyin_TikTok_Download_API ，V5.1.12，`src/dtk/signing/native/abogus.py` 与 `sm3.py`。
- 许可：Apache License 2.0；许可证全文和出处见 `assets/douyin-abogus-1.6.125/NOTICE` 与 `LICENSE`。
- 内置文件 SHA-256 前缀：`abogus.py` `59e0cd823175cd77dd83…`，`sm3.py` `a5705e61612b90109f76…`。未改动上游算法。

## 为什么之前失败

旧适配器 `research_douyin_comments.py` 的浏览器脚本只用裸参数请求 `www.douyin.com/aweme/v1/web/comment/list/` 和 `/comment/list/reply/`，没有 `a_bogus`。上游 `signing/protection.py` 说明这两个端点都不在浏览器强签名保护路径集合里，纯 Python 签名即可通过；但缺签名时该主机直接返回 0 字节。这正是边界回执里“新 v1 端点接受请求形状却只返回空结果”的原因。

## 实测结果

公开视频 `7387714210857372940`，2026-11-20：

| 路线 | 结果 |
| --- | --- |
| 本地生成 `a_bogus` + 匿名 `msToken`/`verifyFp`/`fp`，浏览器 fetch 主评接口 | HTTP 200，`status_code=0`，58,100 字节真实评论 |
| 签名主评接口游标 0/20/40/60/80 | 每页 20/20/20/20/15 条，`total=152`，`has_more` 到 80 页归零 |
| 完整九页合并去重 | **91 条唯一根评论**（旧路线 5–10 条），仍标 `complete=false` |
| 三条真实 CID 的签名 reply 端点 | 仍为 0 字节，子回复无匿名端点 |

原始回执：`fetch-results.json`（405,281 字节，SHA-256 `cb0ea01fd95b72069c2c7d8dae348223babf576bc2758e085857def9afd62b82`），`comments.json`，`manifest.json`。测试用本地临时目录，未进入分发包。

## 适配器

`scripts/research_douyin_abogus.py`：

```
python scripts/research_douyin_abogus.py --video <URL或ID> --output-dir <目录>            # 只规划，生成签名 URL
python scripts/research_douyin_abogus.py --video <URL或ID> --output-dir <目录> --send       # 通过内置匿名浏览器桥实际抓取
```

`--send` 使用插件自带的 `assets/browser-bridge/pw.mjs` 与 Playwright 模块，全新无 profile 浏览器先打开视频页获得站点自身签发的匿名访客参数，再取预签名 URL。不登录、不导入 Cookie、不读用户 profile、不绕验证码、不轮换身份。

## 边界

- 91/152 是匿名深分页能拿到的根评论；`total` 只是提示，不声称全量或完整树。
- 子回复仍只有主评响应里内嵌的样本；独立 reply 端点即使正确签名也返回 0 字节。
- 视频页面若出现登录墙、验证码或风控，保留状态并停止，不重试绕过。