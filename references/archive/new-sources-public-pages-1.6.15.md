# 1.6.15 新增信息源公开页路线

`research_public_source_reader.py` 只读取第三方公开 reader 返回的 markdown 投影，不读取 Cookie、令牌、浏览器 profile，也不向 reader 发送凭据。每个结果保留 raw markdown、reader SHA256 和来源 URL；提取项是页面上可见的链接或文本提示，全部 `complete=false`。

## 实测路线

- `--source douban_group`：`https://www.douban.com/group/explore`，读到 19 个公开小组讨论入口和标题；具体帖子的完整评论树未声称可读。
- `--source smzdm_search --query 充电宝`：读到 35 个商品/文章入口，并保留页面中的评论数提示（如 4.1K）；评论数只是提示，不代表已读取评论正文。
- `--source xianyu_listing`：读到 20 个首页公开商品条目，保留标题、价格提示和想要数提示；直接打开具体 item URL 时 reader 返回推荐页壳，不带原商品正文，因此单品描述仍未解决。

## 当前边界证据

`work/new-sources-20261119/jina-triage-1615` 保存 16 个来源的匿名 reader 状态：知乎问题跳 `unhuman` 验证；微信视频号、QQ 频道、点评、美团、百度地图、淘宝、京东、快手为登录或挑战页；马蜂窝、携程问答、飞猪只返回很短的入口壳。这些结果按 `complete=false` 保存，不伪造正文。
