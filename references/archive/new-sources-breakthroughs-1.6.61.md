# 1.6.61 微信公众号搜一搜的公开索引回退

新增 `scripts/research_wechat_search_baidu.py`：

```
python scripts/research_wechat_search_baidu.py --query 人工智能 --pages 3 --resolve 5 --output-dir <dir>
```

用匿名公开百度 `site:mp.weixin.qq.com` 搜索结果替代当前被反爬页面拦截的搜狗微信入口；解析搜索页标题/摘要，跟踪百度跳转到规范公众号文章 URL，读取公开正文。实测两页解析 20 条、去重后 10 篇唯一文章，10 篇均读到正文。每份 HTML 保存原件与 SHA-256；`complete=false`，不登录、不读 Cookie、不绕验证码。评论接口没有变化。
