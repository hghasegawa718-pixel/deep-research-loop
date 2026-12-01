# 1.6.30 B站弹幕与消费评论边界

## B站弹幕匿名 XML

- 适配器：`scripts/research_bilibili_danmaku_xml.py --url <BV 视频 URL> --output-dir <目录> [--oid <cid>] [--proxy ...]`
- 公开 view API 用视频页 Referer 将 BV 解析为 cid；`https://comment.bilibili.com/<cid>.xml` 返回 `Content-Encoding: deflate` 的裸 deflate 正文。解压后解析每个 `<d p="...">正文</d>`。
- 线上实测 BV1GJ411x7h7 / cid 137649199：HTTP 200，压缩 47871 字节，解压 122826 字节，1200 条真实弹幕；压缩与解压分别保留 SHA-256。此前 WBI protobuf 段只提取 40 条可见文本。
- 边界：站点 XML 窗口有界，不保证完整弹幕流；不读取 Cookie、登录态或浏览器 profile，不执行 WBI 签名。complete=false。

## 大众点评 / 美团与京东边界

- `https://r.jina.ai/https://m.dianping.com/shop/H3uQgHnnyVXW3SDM` 和点评页均落到 `verify.meituan.com` 验证页；没有评论数据。
- `https://r.jina.ai/https://item.m.jd.com/product/100012043978.html` 可读标题、图片和预约信息，但没有评论节点；PC 商品页经 Jina 跳登录。
- 原始回执与 SHA-256 在 `work/new-sources-20261119/boundary-1631`；不绕验证、不读登录态。

