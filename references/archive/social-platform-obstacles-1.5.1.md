# 1.5.1 小红书匿名浏览器 DOM 读取

Edge 无头浏览器在直连和代理出口都被 XHS 导向 `300012 IP at risk`。插件自带的 CloakBrowser 加同一代理能正常打开带 `xsec_token` 的公开笔记页，并渲染出真实正文、10 条主评论、作者、时间、点赞数和 `共 6919 条评论`。`research_xhs_browser.py --url <note-url-with-xsec-token> --proxy http://127.0.0.1:7890 --output-dir <dir>` 用临时的 Playwright context（`persist:false`，无 userDataDir、无 Cookie 读取）读取 `.comment-item` DOM，输出结构化 JSON 与桥接 stdout/stderr。

匿名点击 `.show-more` 不会增加子评论数量；页面仍明确显示“登录查看全部评论内容”。因此这版把 XHS 从“少量样本”提升为“结构化公开样本”，不声称完整回复树。完整树仍需要用户本人登录或用户自己配置的授权数据服务（Crawlora 适配器已在 1.5.0 提供，默认不联网、不打包密钥）。

证据：`work/social-v150-probe/live-151/xhs-browser4/xhs-browser-result.json`、`work/social-v150-probe/live-151/xhs-browser3/xhs-browser-result.json`（记录匿名展开尝试未增加回复）。
