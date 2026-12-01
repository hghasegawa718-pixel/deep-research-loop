# 1.6.82 B站互动弹幕语义解码

原有 research_bilibili_danmaku_meta.py 已能从匿名 dm/web/view protobuf 中读到互动弹幕条目，但只保存 field_9 原始 JSON，研究时无法直接引用题目、选项票数和评分。本轮把命令类型、标题、时间位置、投票题与选项、评分均值与评价数、表情弹幕可读文本解成显式字段；原始 protobuf、字段编号和 field_9 原文继续保留，解析失败标 payload_parse_error，不猜测内容。

线上视频 BV12VNceDE4R（cid 28221639909）：count hint 10967，命令弹幕 2 条、表情弹幕 1 组。投票题「程心是职业选手吗」共 2629 票，选项为「她觉得她是:1023，我觉得她是:304，钝角:1303」；评分弹幕「维德准头打分」均值 8.4、评价数 1719。表情弹幕解出「前方高能」「ohh」「OHH」「Ohh」「oHH」「Ahh」「AHH」。原始回执 SHA-256：cf2ecdb813aed3fa0909a43a480ec40315aa30eaa4e0911dc913bafcaa567802。

该视频 special_danmaku_urls 为 0，因此 BAS 包内容本轮没有可读取样本；这不是 BAS 不存在的通用结论。结果仍 complete=false，隐藏或已删除弹幕不在匿名窗口内；未读 Cookie、令牌、登录态或浏览器 profile。
