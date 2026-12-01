# 1.5.23 授权登录态路线

用户授权范围：可以使用 Cookie、登录态、令牌、浏览器 profile 与其他可用手段解除平台缺口；不得把凭据值写入交付包或聊天输出。

## 工具

- `scripts/research_logged_browser.py`：复用本地持久化浏览器配置，按 URL 打开页面，可重复点击 CSS 选择器、滚动、保存可见文本 `page.txt` 与 `logged-browser-result.json`。结果包含 `authentication=existing_browser_profile`、`cookies_read=false`、`credential_values_persisted=false` 和文本 SHA-256。
- `scripts/research_xhs_browser.py --persist`：同一配置文件下复用已登录会话读取小红书评论与展开回复；默认仍是无痕临时会话。
- 使用顺序：用专属配置目录打开可见浏览器 → 用户本人登录 → 关闭浏览器 → 复制配置目录 → 用 `--profile-dir` 读取。配置被浏览器进程占用时直接报错，不绕过文件锁。

## 实测边界

本版本只完成公共页面 `https://example.com/` 的活体冒烟测试（成功，文本 917 字符）和 189 项离线测试。各平台登录后的实际评论树、关注流和回复尚未在本版本验证，不能写成已解除。小红书即使带配置仍遇到 `300012 IP at risk`，还需要较低风险的出口。
