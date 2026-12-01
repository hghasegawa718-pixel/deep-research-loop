# 1.6.16 B站动态匿名浏览器路线

直接请求 `x/polymer/web-dynamic/v1/feed/space` 即使手动 WBI 签名仍返回 412；公开空间页在匿名浏览器内会自行生成 WBI、设备指纹和时序参数，并成功返回动态 feed。`research_bilibili_dynamic_browser.py` 只使用非持久浏览器，保存 200 响应正文；`w_rid`、`wts`、`dm_img_*` 等临时签名在 URL 落盘前替换为 `<redacted>`。

线上 mid 546195 通过 4 次滚动读到 4 个有效响应页和 36 条唯一动态；原始回执见 work/new-sources-20261119/bili-dynamic-adapter-1616b。结果是站点当前匿名窗口，继续滚动可延长但不声称完整；没有登录、Cookie、令牌、profile 或验证码绕过。
