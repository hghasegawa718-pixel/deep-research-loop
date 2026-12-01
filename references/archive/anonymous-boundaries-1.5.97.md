# 1.5.97 包内 tiktok-cli 与匿名边界复核

## tiktok-cli

按 x-cli 的同一封装规则加入 Apache-2.0 的 `tiktok-cli 0.2.1`（上游 `tamnd/tiktok-cli`，commit `d66cfa8`）。发布 ZIP、SBOM 中 `tt.exe` 的 SHA256 与落地二进制一致：

- ZIP `bae83b7a9592a7078c5b733a0358c792ad5a9b01ee6af41cf7d12e8db3225906`
- `tt.exe` `c135de98863278018f5bb2c8c8307c9a4402b2c2c75d8932014ecb3e388ed424`

`scripts/research_tiktok_cli.py` 只暴露只读模式，签名 CDN URL 在写盘前压成 `scheme://host/path`，不保存 Cookie、profile 或令牌：

```
python scripts/research_tiktok_cli.py --mode video --target 7304809083817774382 --proxy http://host:port --output-dir <目录>
```

实测视频 `7304809083817774382`：SSR `video` 返回 1 条完整公开元数据（作者、时长、计数、封面、媒体地址路径），`comment_count=2950` 仅作覆盖线索。`comments`、`user`、`posts`、`search` 的 API 面在当前东京出口全部返回 `WAF challenge (this surface needs a residential session)`，退出码 4；适配器记为 `status=walled`，不重试、不换出口、不引入登录态。`trending` 返回空结果，不把空响应解释为成功评论。

同一出口下 `curl_cffi` 的 chrome/chrome124/safari17 impersonation 直连 `/api/comment/list/` 也是 HTTP 200、0 字节。TikWM 当前 TLS 握手失败，旧深跑的 2419 根评论仍只是历史读数。

**安装后复测修正（同日稍晚）**：同一出口的 WAF 判定在约 30 分钟内扩大到 SSR 面。安装版在 `--proxy http://127.0.0.1:7890` 下重跑 `--mode video` 也得到退出码 4、`WAF challenge (this surface needs a residential session)`，此前那条完整元数据回执只证明该时刻可读，不证明持续可用。直连无代理则连接超时。这意味着 tiktok-cli 在当前出口只能作为受 WAF 动态限制的工具封装：能读到时保留完整元数据，读不到时记 `walled`，不重试、不轮换出口身份、不导入登录态。

## 其他平台的本轮复核

- Instagram：`instaharvest-v2 1.1.29` 的 `Instagram.anonymous(unlimited=True).public.get_comments()` 对 `DfajF1zvsbl` 返回空列表；其 GraphQL 回退已失效，embed 只给图片元数据，没有评论节点。
- 微博：Sina Visitor System 的 `genvisitor`/`visitor` 能正常铸造站内访客 SUB，深层 `max_id_type` 仍返回 `ok=-100 NEED_LOGIN`；`hotflowchild` 无需 SUB 也能读回复样本，但根评论上限没变。
- Reddit：Hugging Face 当前可达；`fddemarco/pushshift-reddit-comments` 的单月 Parquet 以 GB 计，作为定向查询不实用，且字段没有 `parent_id`。Arctic Shift `/comments/tree` 对 `1khbx7l` 实测返回 42 个节点、最大深度 6。直接 `.json` 403、PullPush 521 仍是当前出口的状态。
- X：x-cli guest 500 条 tier 1 时间线的 1.5.96 结果不变；搜索和关注流依然是 tier 2。

所有样本继续 `complete=false`；平台提示数不换算成已读条数。
