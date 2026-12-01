# 1.6.65 携程问答匿名浏览器路线

新增 `research_ctrip_ask_browser.py --url https://you.ctrip.com/asks/detail?askId=<id> --output-dir <dir>`：用包内浏览器桥在全新匿名上下文中打开公开 ask 页，等待站点自身 JavaScript 验证和渲染，只读取 DOM 中的标题、提问信息、当前回答和链接。线上 `askId=16826114` 两次运行均读到标题、2/2 回答、作者、时间、正文、有用数和 11 条相关问题；原始渲染结果与网络响应 SHA-256 随包保存，`complete=false`。

配套离线测试 2 项通过。AWR 增加 `ctrip_ask_browser` 通道。同轮马蜂窝、代理和公共阅读器路线没有通过，证据与新边界一并保存。
