# 1.6.141 socialfetch UTF-8 与匿名出口修复

## 修复了什么

`research_socialfetch.py` 原先把 bundled `socialfetch` CLI 作为子进程运行，却没有给子进程设置 `PYTHONIOENCODING`。在这台 Windows 主机上，子进程 stdout 默认按 GBK 编码，上游 JSON 包含 `✈️` 等字符时会在 `print()` 阶段直接抛 `UnicodeEncodeError`，适配器只能收到空 stdout，把成功请求误记为失败。1.6.141 给子进程显式设置 `PYTHONIOENCODING=utf-8`，并新增 `--proxy http(s)://host:port`（不接受账号密码或凭据），把用户已有的本机出口传给子进程。适配器本身仍不读取 Cookie、令牌或浏览器 profile，也不自动重试。

修复前后使用同一个公开帖子做了对照：

- 修复前 `x post https://x.com/NASA/status/2111180963661435219`：子进程 GBK 编码错误，stdout 为空。
- 修复后同一 URL 加 `--proxy http://127.0.0.1:7890`：`status=ok`，读到正文、作者、时间、点赞/转推/回复/浏览数和媒体链接。

同一路线还读到公开账号 `x user NASA` 的名称、简介、粉丝数与认证状态。结果是匿名公开样本，`complete=false`；不把指标当成完整互动数据，也不读取登录后关注流。

## 本轮新增的接口级边界

- TikTok DOM：在全新匿名浏览器（persist=false）里打开 `https://www.tiktok.com/@tiktok/video/7304809083817774382`，8 秒后页面只有站点外壳，`DivCommentListContainer` / `DivCommentContentContainer` / `DivReplyContainer` / `PReplyAction` 均为 0。TikTokCommentScraper 这类用户脚本依赖的 DOM 节点在当前匿名出口没有渲染，不能作为回复树路线。
- socialfetch 直连：`x`/`ig`/`fb`/`tiktok`/`reddit` 全部因当前直连出口失败。经本机出口后 TikTok oEmbed 仅返回空字段，IG 404、FB 400、Reddit 403、FB page 登录墙；socialfetch 本身没有评论/回复接口，不把这些结果当成评论覆盖。
- LurkAPI：匿名 GET `api.lurkapi.com/v1/tiktok/video/comments`、`comment/replies`、`profile` 全部 HTTP 401。免费网页上的 “5 free tries” 需要网页侧正常验证，按不绕验证码的约束不接入。

原始回执与 SHA-256 在 `assets/live-receipts-1.6.141/manifest.json`。所有结果 `complete=false`，平台提示计数只作线索。

## 用法

```text
python scripts/research_socialfetch.py x post <公开帖子URL> --output-dir <目录> --proxy http://127.0.0.1:7890
python scripts/research_socialfetch.py x user <公开账号> --output-dir <目录> --proxy http://127.0.0.1:7890
```

`--proxy` 可省略；只有当前出口需要时才传。不要传入带用户名或密码的地址，适配器会拒绝。
