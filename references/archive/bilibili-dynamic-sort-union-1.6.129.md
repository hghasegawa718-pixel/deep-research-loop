# B站动态评论四种排序并集（1.6.129）

此前匿名评论树适配器使用 `mode=2,3` 两种排序，在动态 `1270116370284019812`（评论 oid `117607176869138`）上读到 1161 个唯一节点，提示 1199，仍差 38 个。2026-11-20 用同一匿名接口改跑 `mode=0,1` 并同时扫描 49/20 两种页大小，得到 1138 个节点、提示 1204；其中 4 个节点是 `mode=2,3` 结果里没有的真实根评或子回复。

两次原始结果和全部 raw 响应留在 `assets/live-receipts-1.6.129/bilibili-dynamic-mode-union/`，各目录的回执文件 SHA-256 已写入结果 JSON。新增 `scripts/research_bilibili_dynamic_union.py` 把多份结果按评论 id 去重合并：保留每条评论的来源编号和真实 parent 边，输出根目录数、父子边、孤儿数与相对 baseline 的新增 id，同时复制并校验每份输入的 raw 回执。

```text
python scripts/research_bilibili_dynamic_union.py \
  --input <mode2,3-result.json> --input <mode0,1-result.json> \
  --baseline <mode2,3-result.json> --output-dir <目录>
```

实测结果：1165 个唯一节点（原 1161），新增 4 个：`320763385201`、`320780205281`、`324559989888`、`324568544144`；593 条父子边，提示数 1199/1204。union 结果 SHA-256 `841b7eb18614b0b5eed73192c30196a3c11139f4c3eb4225cad77a933952ab12`。

这是匿名排序窗口的增量，不是全量树的证明。两种提示数不同，说明平台计数随请求变化；接口随后对同一 oid 的连续探测返回 -404/-400/412，按真实限流/风控边界记录，不做重试绕过。没有读取登录态、Cookie、令牌或浏览器 profile，不绕验证码，所有结果 `complete=false`。
