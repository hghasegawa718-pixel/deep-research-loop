# 多平台点名范围识别（1.6.381）

`research_community.py::explicit_platforms_from_question` 原先只接受一个点名平台，多平台题目会退回全部 28 源。Q7 一次点名高德地图、大众点评、小红书、哔哩哔哩、抖音、微博、马蜂窝，触发这个缺口。1.6.381 改为：只要题目不含“所有平台/全平台/各平台/不限于/综合/所有已知”等宽泛词，就返回所有能识别出的平台 ID，runtime 据此写入 `question_scope`，其余来源记为 `skipped_by_question_scope`。

新增拆分别名：高德/高德地图/百度地图 → amap_baidu_map；大众点评/美团 → dianping_meituan；马蜂窝/携程 → ctrip_mafengwo；公众号/微信搜一搜 → wechat_official；视频号 → wechat_channels；B站/哔哩哔哩 → bilibili；淘宝/京东、知乎、豆瓣、QQ频道、闲鱼、快手等同样可识别。

`deep-research-loop`、`agent-wholly-reach` 与插件目录已同步；Q7 实测返回 7 个平台，Q5 单平台与 Q1 宽泛题回归保持不变。
