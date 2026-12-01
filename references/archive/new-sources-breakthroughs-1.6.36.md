# 1.6.36 新增接口级边界

本轮没有新增评论正文，但把两条长期停留在猜测层级的边界推进到“真实页面自己发出的请求”。

微信公众号：在匿名浏览器打开公开文章 `https://mp.weixin.qq.com/s/hz9JXtJeUPRfUGzfD-pZuA` 并滚动到底部，页面依次请求 `action=getcomment`、`getextracomment`、`getsegment`、`getidentitylist`。四个请求的响应均为 `{"base_resp":{"ret":-3,"errmsg":"no session"}}`。这说明评论不是适配器参数写错，而是匿名网页会话本身拿不到。

快手：旧的测试作品 `3xhq9m9pk6k9bt2` 现在返回“作品不存在”；从公开索引找到新作品 `3x939pzdn2kawvw`。移动 H5 分享页真实调用 `https://m.gifshow.com/rest/wd/photo/comment/list`，方法 POST，体为 `{"photoId":"...","count":10}`，查询串带站点签发的 `__NS_hxfalcon`。去掉该参数直接重放返回 `result=2`。浏览器会话随后被导向 `captcha.zt.kuaishou.com`，所以本轮没有取得评论正文，也没有绕验证码。

原始浏览器网络记录、无签名重放脚本和 SHA-256 保存在 `work/new-sources-20261119/boundary-1657/evidence.json`，输入捕获在 `wxmp-capture-1656/` 与 `ks-capture-1655/`。这些结果只说明当前匿名窗口；没有登录、Cookie 读取、令牌复用或身份轮换。
