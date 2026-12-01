# 1.6.69 Jina Reader 入口恢复

Jina 项目公开说明 `jina.ai` 域名在中国大陆遭 DNS 污染，并为 Reader/Search 提供 `r.jinaai.cn`/`s.jinaai.cn`。本轮实测全局 `r.jina.ai` ConnectTimeout，而官方 China mirror 返回完整公开正文。

`research_jina_reader.py` 现在被所有直接 Jina HTTP 适配器共用：镜像优先，只在传输错误时回退全局入口一次，并在回执记录实际端点。随包 Agent Reach wheel 也用同样策略，安装器可识别旧 wheel 并强制重装。线上验收覆盖携程问答/游记、马蜂窝、QQ 频道、豆瓣、Instagram、Facebook 与 Agent Reach CLI；结果和 SHA-256 见 `assets/live-receipts-1.6.69/`。登录墙和完整回复树限制保留。
