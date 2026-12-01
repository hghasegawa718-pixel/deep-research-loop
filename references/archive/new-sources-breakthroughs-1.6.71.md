# 1.6.71 B站弹幕元数据匿名读取

公开文档把 BAS 和互动弹幕指向 `DmWebViewReply`，本机匿名实测 `x/v2/dm/web/view` 直接返回该 protobuf，无需登录或 SESSDATA。新适配器 `research_bilibili_danmaku_meta.py` 读取弹幕总数、分段配置、BAS URL 与互动弹幕条目；本次视频没有 BAS/互动条目，适配器如实记 0。原始回执在 `assets/live-receipts-1.6.71/`，结果仍 complete=false。
