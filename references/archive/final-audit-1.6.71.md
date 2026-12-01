# 1.6.71 最终审计：B站弹幕元数据匿名突破

## 新证据

`https://api.bilibili.com/x/v2/dm/web/view?type=1&oid=<cid>` 在本机匿名直连返回 HTTP 200 protobuf（309 字节），无需 SESSDATA、Cookie、令牌、浏览器 profile 或换取身份。解析得到 `dm_sge.page_size_ms=360000`、`dm_sge.total_segments=100`、`count_hint=2000`、`flag_config_fields=3`、`expressions=1`；本次视频 `special_danmaku_urls=0`、`command_danmaku=0`，说明这两类内容在该视频不存在，而不是接口没有字段。

依据为公开的 bilibili-API-collect [弹幕 protobuf 文档](https://github.com/Jk969/bilibili-API-collect/blob/HEAD/docs/danmaku/danmaku_proto.md) 与 [弹幕元数据 protobuf 文档](https://github.com/Jk969/bilibili-API-collect/blob/HEAD/docs/danmaku/danmaku_view_proto.md)。文档说明普通 `seg.so` 不含 BAS 和互动弹幕，它们应在 `DmWebViewReply` 的 `special_dms` 与 `commandDms` 字段中读取；本轮匿名端点实际提供这些字段。原始 protobuf、解析回执和两份文档快照见 `assets/live-receipts-1.6.71/`。

## 代码与验收

新增 `scripts/research_bilibili_danmaku_meta.py`，一次请求读取元数据，保留原始字节 SHA-256，只登记已识别字段，不把未知字段假装成 BAS 或互动弹幕；所有签名 URL 查询串在写盘前去除。新增 2 项离线解析测试；线上 cid 137649199 实测返回上述读数。AWR 新增 `bilibili_danmaku_meta` 通道。

这把 B站弹幕的“元数据层”从边界转为可读，但不改变完整弹幕的结论：普通分段旧的 1824 条样本与元数据 2000 提示仍有差距，隐藏/删除内容不可证，所有结果仍 `complete=false`。
