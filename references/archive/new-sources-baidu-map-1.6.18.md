# 1.6.18 百度地图公开 POI 与评论

`research_baidu_map_places.py` 直接读取公开 `https://map.baidu.com/?qt=s...` JSON。线上“火锅”/北京 131 两页取得 11 个唯一 POI 与 10 条可见评论，保留每页原始 JSON 和 SHA256。评分、评论数、标签是服务提示；评论数组是公开可见样本，不是完整评论树。没有 Cookie、登录态、令牌、浏览器 profile、验证码绕过或身份轮换。
