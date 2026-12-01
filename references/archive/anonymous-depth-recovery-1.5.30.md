# 1.5.30 匿名深度恢复：小红书公开域名备选

## 发现

同一笔记 ID 与同一 `xsec_token`：

- `https://www.xiaohongshu.com/explore/<id>?xsec_token=...` 在临时浏览器里跳 `error_code=300012 IP at risk`。
- `https://www.rednote.com/explore/<id>?xsec_token=...` 自动进入 `discovery/item/...`，匿名渲染正文、标签、互动数和评论样本。

`research_xhs_notes.py` 新增 `--host www.rednote.com`，只改变公开规范链接的域名；`research_xhs_browser.py` 可直接接收 rednote.com URL。两者仍使用 `persist:false` 的临时浏览器，不读取用户 Cookie、登录态或 profile。

## 实测

笔记 `6add5a9a000000002c02785a`：浏览器 DOM 读到 10 条主评论与 10 条展开回复，页面仍显示“登录查看全部评论内容”，提示总数 6913。滚动和匿名展开后样本没有增加；这是可读性和稳定性的改进，不是完整树。

公开 `rednote.com/explore` 首页本身没有暴露带 `xsec_token` 的链接，所以发现阶段仍需已有公开链接或其他公开索引；`--host` 只负责写出可访问的规范 URL。

## 验证

`tests/test_xhs_notes_145.py` 增加 rednote host 测试；全量 205 个离线测试通过。所有结果 `complete=false`，提示总数不当作已读数。
