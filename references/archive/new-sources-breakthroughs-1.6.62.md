# 1.6.62 边界识别加固

`research_wechat_search_baidu.py` 遇到 Baidu 安全验证页时现在输出 `status=blocked` 与 `blocked_pages`，保存验证页原件与 SHA-256 后停止后续页请求，不再把验证页当成「0 条结果」静默通过。新增对应离线行为测试。

本轮新证据记录：知乎问题发现与大众点评的百度索引被安全验证拦截；搜狗站内查询返回 0 条；amagi 的 B站弹幕与 typed 评论路线没有超过现有专用适配器；动态详情端点返回 `-352`。详见 `assets/boundary-receipts-1.6.62/manifest.json`。所有结果仍 `complete=false`，未登录、未读取 Cookie、未绕验证码。
