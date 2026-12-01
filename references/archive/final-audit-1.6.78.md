# 1.6.78 最终审计：B站动态评论 OID 解析突破

## 新证据

B站动态/opus 页面 `https://www.bilibili.com/opus/<dynamic_id>` 在本轮实测触发验证码页，浏览器抓包适配器读到 0 条评论。但公开端点 `GET https://api.bilibili.com/x/polymer/web-dynamic/v1/detail?timezone_offset=-480&id=<dynamic_id>` 匿名返回 HTTP 200，含真实的 `comment_id_str=117607176869138` 与 `comment_type=1`。此前把 dynamic_id 直接当 oid 请求 `x/v2/reply/main` 返回 -404；用解析出的真实 oid 请求则立即返回 18 条根评、`all_count=1199`、`is_end=false` 和有效 `next` 游标。

`research_bilibili_dynamic_oid_comments.py` 把这条链封装：dynamic_id → detail 解析 oid/type → 非 WBI reply/main 双排序游标翻页。真实动态 1270116370284019812 实测读到 499 个唯一评论（提示 1199），保留 detail 与每页原始 JSON 的 SHA-256。仍 `complete=false`：游标窗口有界，隐藏/删除内容和完整子回复树不可证，页面验证码未被绕过。

## 代码与验收

新增适配器与 1 项离线测试；AWR 新增 `bilibili_dynamic_oid` channel。不读 Cookie、令牌、浏览器 profile，不轮换身份。
