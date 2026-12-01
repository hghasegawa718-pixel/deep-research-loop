# 1.6.14 新增信息源：微信公众号搜索元数据

`research_sogou_wechat.py --query <关键词> --output-dir <目录> [--proxy http://host:port] [--pages 1-10] [--probe-redirect]` 读取搜狗微信公开索引的文章标题、摘要、公众号名和时间戳。实测“可控核聚变”两页取得 20 条公开元数据；首条 `/link` 重定向在匿名会话中进入 `antispider`，因此文章正文不声称可读。

搜索页中的 `url` 与 `token` 在落盘前被替换为 `<redacted>`；重定向 Location 只保存 SHA256 和分类，不保存值。结果是第三方公开索引，不等同官方微信搜一搜接口；样本始终 `complete=false`，平台提示只作覆盖线索。没有登录、Cookie、浏览器 profile、验证码绕过或身份轮换。

## 接口级边界

- Sogou `/link`：匿名 GET 返回 302 到 `antispider/`，正文路线关闭。
- JD `club.jd.com/comment/*`：当前出口返回 444；`club.m.jd.com/productPageComments.action` 返回“您所访问的页面不存在”；`api.m.jd.com/client.action?functionId=productCommentList` 返回极短 JSON，未见评论正文。因此问大家/评价/追评仍待新路线。
