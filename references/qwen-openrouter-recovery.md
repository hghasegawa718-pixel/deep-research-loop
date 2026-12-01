# Qwen 网页访客：先清 Cookie，再考虑备用 API

2026-11-17 更正：之前把访客发送失败归为站点硬限制是错的。按用户提示清掉 `chat.qwen.ai` 可见 Cookie 与 localStorage 后，访客会话立即恢复正常：短句请求返回真实答案，约 1000 字中文文章也完整生成，URL 为 `/c/guest`，没有登录。完整回稿留在 `work/qwen-guest-cookie-cleared-reply.txt`。所以现在的第一步是清 Cookie 后重试网页访客，OpenRouter 只作为网页仍受阻且用户已配置密钥时的备用路线。

## 清 Cookie 的实际步骤

在通义页面的浏览器控制台执行（只清除 `chat.qwen.ai` / `.qwen.ai` 的可见 Cookie 和本站存储，不读取或导出 Cookie 值）：

```js
(() => {
  const names = document.cookie.split(';').map(x => x.split('=')[0].trim()).filter(Boolean);
  for (const n of names) {
    document.cookie = `${n}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; domain=chat.qwen.ai`;
    document.cookie = `${n}=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; domain=.qwen.ai`;
  }
  localStorage.clear();
  sessionStorage.clear();
  return names;
})()
```

然后重新载入 `https://chat.qwen.ai/`，用正常输入框和发送按钮重试。实测清除前点击发送弹登录框、没有 chat 请求；清除后同一访客会话正常返回完整正文。结束页面出现的“欢迎使用Qwen / 登录解锁……”提示不影响已生成的正文，读取 `.response-message-content.t2t.phase-answer` 即可取得完整公开回稿。

## 备用路线（网页仍受阻时）


2026-11-17 重新检查：`https://chat.qwen.ai/` 访客页仍能看到 `Qwen3.7-Plus` 和输入框，但点击发送会直接弹出“欢迎使用Qwen / 登录解锁视频生成等功能……”登录框。Playwright 的 Enter 键不提交；REA 场景证据 `ev_583874788a115dac0ec460f175e3ddfb9f10f08057bd09da2e03b4bf27aae5fc` 显示点击发送后没有产生任何 chat API 请求。也就是说，当前问题不是“生成后被替换成 The request is ended!”，而是访客会话现在在请求发出前就被登录门拦住。

已实现恢复路线 `scripts/research_qwen_openrouter.py`：使用用户环境变量 `OPENROUTER_API_KEY`，调用 OpenRouter 的 `qwen/qwen3.7-flash`。模型 ID 属于 Qwen，回执中的 `provider` 实测为 `Alibaba`，并返回真实公开正文。默认关闭 reasoning，避免只返回思考内容；无自动重试、不改模型、不打包密钥。默认只规划，加 `--send` 才联网。

```text
python scripts/research_qwen_openrouter.py --prompt writer/prompt.txt --output-dir writer/qwen-openrouter-first --model qwen/qwen3.7-flash --max-tokens 24000
# 核对输入哈希、模型、预算和授权后加 --send
```

最小实测：提示词“请用一句话说明水的沸点。”返回“在标准大气压下，水的沸点是100摄氏度。”，`usage.cost=0.00000223` 美元。长文成本按实际 token 计费，用户需自行确认额度。网页作者仍是 Qwen；OpenRouter 只是网关，服务方和成本按回执记录。这个路线不读取网页 Cookie、不绕过验证码，也不冒充用户会话。
