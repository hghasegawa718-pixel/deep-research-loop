# 大众点评榜单匿名分页并集（1.6.132）

公开必吃榜页 `https://m.dianping.com/an/ranklist/musteat2023/page/index?cityid=1&ranktype=3` 的内联 `window.__INITIAL_STATE__` 暴露 158 个店铺 ID，但此前适配器只解析首屏 10 行。2026-11-20 实测公开 `start=10,20,...,150` 参数会返回不同的有界 10 行窗口；16 次匿名请求并集得到 **73 个唯一店铺详情行**（同批 ID 覆盖 158），每行含 shop_id、名称、品类、区域、价格、评分、标签和图片。原始 HTML 与 SHA-256 留在 `assets/live-receipts-1.6.132/dianping-rank-pages/`。

新增 `scripts/research_dianping_rank_pages.py`：按 `start` 扫描公开榜单页，按 shop_id 去重，保留来源 start，逐页保存 raw HTML 与哈希。

```text
python scripts/research_dianping_rank_pages.py \
  --url 'https://m.dianping.com/an/ranklist/musteat2023/page/index?cityid=1&ranktype=3' \
  --max-start 150 --output-dir <目录>
```

实测结果：16 个窗口、158 个提示 ID、73 个唯一详情行，`complete=false`。这是店铺发现的扩展，不是评论正文：店铺详情页和评论页仍跳 `mlogin` 或验证壳，Jina 镜像复核同样是登录页。没有读取登录态、Cookie、令牌或浏览器 profile，不绕验证码，不轮换身份。
