# Agent Reach 浏览器依赖修复

先运行：

```text
agent-reach doctor --text
agent-reach browser status
```

把“渠道未添加”“CloakBrowser 缺失”“OpenCLI 扩展未连接”“登录要求”分开处理。`agent-reach add` 成功只表示依赖与渠道登记完成，不等于平台动作已经通过。

## CloakBrowser 导入错误

如果 `agent-reach browser setup` 报 `ModuleNotFoundError: playwright._impl._js_handle`，这是 CloakBrowser 与后续 Playwright 版本的兼容问题。只修改 Agent Reach 的私有环境，不修改系统 Python：

```text
<agent-reach私有venv>/Scripts/python.exe -m pip install --upgrade --force-reinstall playwright==1.53.0
agent-reach browser setup --retry-cloak
```

网络镜像可以改变下载速度和可用性，但不能改变版本约束。不要把不兼容的新版 Playwright 强交给该 CloakBrowser 版本。

## 官方浏览器包下载失败

1.4.0 已将官方 CloakBrowser Windows x64 归档、Node.js、Playwright 桥和 FFmpeg 一起封装进插件。先重新运行 `research_agent_reach_setup.py --check`，再运行 `--install` 和 `--prepare-browser`。不要为了排障改用全局浏览器。

只有包内归档损坏且无法重新安装时，才读取 GitHub API 的 Release 资产大小和 `digest`，再用支持断点续传的下载器获取同一 URL。下载后必须同时核对：

1. 文件字节数与 API 的 `size` 相同。
2. SHA-256 与 API 的 `digest` 相同。
3. ZIP CRC 通过，且解压后的根目录存在 `chrome.exe`。

然后才能放入 Agent Reach 的私有缓存：

```text
%USERPROFILE%\.agent-reach\cloak-binaries\chromium-<version>\
```

不要用来源不明的浏览器包替换官方包，也不要为了下载成功关闭校验。

## OpenCLI 扩展下载失败

扩展来自 OpenCLI 官方 GitHub Release。先读取 `https://api.github.com/repos/jackwener/OpenCLI/releases/latest`，选择 `opencli-extension-*.zip`，核对 API 提供的 SHA-256，再解压到：

```text
%USERPROFILE%\.agent-reach\browser\extension\
```

目录根必须直接包含 `manifest.json`。完成后重新运行 `agent-reach browser setup`，状态应显示 `opencli_connected: true`。若下载页被网络拦截，优先用 GitHub API 的资产端点 `releases/assets/<asset_id>` 并加 `Accept: application/octet-stream`，仍须核对官方摘要。

## 登录与验证码

`NEED_LOGIN`、`PLATFORM_BLOCKED` 和页面验证码不是依赖故障。停止自动路径，由用户本人在 Agent Reach 专用浏览器或平台正常页面完成登录/验证；研究适配器只保存状态，不复制 Cookie、密码或令牌，也不以更换身份、代理或账号来绕过限制。
