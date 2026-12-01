# 1.5.0 新增：微博公开 AJAX 评论与授权数据服务适配器

## 微博 PC AJAX 评论窗口（实测突破）

此前 hotflow 20 条、旧版分页 2 页共 35 条，再深就 `NEED_LOGIN`。本轮从 `2scraper/weibo-scraper` 的公开实现核对到另一条匿名路线：站点自身的访客会话握手 + `https://weibo.com/ajax/statuses/buildComments`。

`research_weibo_comments.py --post <mid> --ajax-pages 3` 先用 `passport.weibo.com/visitor/genvisitor` 与 `visitor/visitor?a=incarnate` 在内存中生成匿名访客会话，再按 `max_id` 翻页读取公开评论。握手只产生站点签发的匿名访客 Cookie，不读取用户 Cookie、不登录、不绕验证码，Cookie 不写入输出目录。测试帖 `5352434046339577` 实测：hotflow 1 页 + AJAX 3 页，共 60 条真实评论，`total_number=13646`，每页 20 条，`max_id` 连续。结果在 `work/social-v150-probe/live-150/weibo-ajax/weibo-comments-result.json`。

这条路线明显扩大了公开评论窗口，但保留的页数仍然有界，不能写成完整树。`fetch_level=1&rootid_str=<cid>` 测试返回 0 条子回复，所以子回复继续用 `hotFlowChild` 有界补取。

## 授权数据服务适配器（需要用户自己的 key）

`research_licensed_social.py` 封装了 Crawlora REST 的七个公开社交读取工具：小红书笔记/评论/explore、Instagram 评论、TikTok 评论与回复、Reddit 归档评论树。默认只做规划，不联网、不需要 key。只有显式 `--send` 才从环境变量 `CRAWLORA_API_KEY` 读取用户自己的 key，向官方 REST 发送 GET，并保存原始响应与回执；key 不写入包、参数、输出或日志，也不自动重试。

示例：

```text
python scripts/research_licensed_social.py --tool xiaohongshu_note_comments --args-json "{\"url\":\"https://www.xiaohongshu.com/explore/<id>?xsec_token=<token>\"}" --output-dir <dir>
```

确认研究和授权后，同一命令加 `--send --max-pages 3`。Crawlora 免费层每月 2000 credits，注册与计费由用户自己完成；插件不创建账户、不购买额度。未配置 key 时 `--send` 返回 `api_key_missing`，不伪造评论。本轮已验证：无 key 请求官方接口返回 401；规划模式、分页游标和 key 不落盘均有离线测试。因为本机没有 key，没有发过真实付费请求，也没有把该路线写成已完成的线上突破。

## 其余限制不变

X 关注流、小红书/Instagram 原生登录态、TikTok 出口地区、Tumblr 私密博客、Facebook 完整反应和回复、抖音 Cookie、贴吧验证码、Reddit 网络安全挑战仍按 1.4.8/1.4.9 记录。Crawlora 目录里没有微博、Tumblr、贴吧或抖音的对应工具，不能替代这些平台的公开读取边界。
