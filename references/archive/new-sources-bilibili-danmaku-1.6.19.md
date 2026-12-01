# 1.6.19 B站弹幕匿名浏览器采样

直接旧版 `x/v1/dm/list.so` 在当前出口返回空 body；公开视频页在匿名浏览器内会自行请求 `x/v2/dm/wbi/web/seg.so` 并返回真实 protobuf 段。`research_bilibili_danmaku_browser.py` 保存该响应的有损文本投影、URL 脱敏回执和启发式可见文本样本；线上 BV1GJ411x7h7 捕获 1 段 74,968 字符投影、40 条样本。因为浏览器桥不是原始二进制保存，结果不声称完整弹幕流或精确解析。没有 Cookie、登录态、令牌、浏览器 profile 或验证码绕过。
