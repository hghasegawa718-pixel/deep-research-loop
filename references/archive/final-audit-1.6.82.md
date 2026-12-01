# 1.6.82 最终审计

| 项目 | 结果 |
| --- | --- |
| 修改适配器 | scripts/research_bilibili_danmaku_meta.py |
| 新增离线测试 | tests/test_bilibili_interactive_danmaku_1682.py，3 项通过 |
| 线上回执 | assets/live-receipts-1.6.82/bilibili_interactive_danmaku/ |
| 回执 SHA-256 | cf2ecdb813aed3fa0909a43a480ec40315aa30eaa4e0911dc913bafcaa567802 |
| 原始 protobuf | dm-web-view.bin，1733 字节，SHA-256 在结果中 |
| 互动命令 | 2 条，投票题与评分元数据已解码 |
| 表情弹幕 | 1 组，2 个变体，共 7 条可读文本 |
| BAS | 本视频 special_danmaku_urls=0，没有内容样本 |
| 完成标记 | complete=false |

decode_command_payload 只按命令类型提取白名单字段；其他命令保留可用键名列表，不保存任意结构。decode_expression 解析嵌套 protobuf 的文本与图标 URL，图标查询串被移除。JSON 解析失败会标 payload_parse_error 并保留原始字段。没有把归档提示数当成完整覆盖。
