# 1.6.51 16 类信息源终审

## 新路线的联网搜索依据

B站分段弹幕适配器依据公开的 [bilibili-api-collect / protobuf 弹幕文档](https://github.com/Jk969/bilibili-API-collect/blob/HEAD/docs/danmaku/danmaku_proto.md)：`x/v2/dm/web/seg.so` 以 6 分钟为一段返回 `DmSegMobileReply` protobuf，`segment_index` 从 1 开始，`content` 是 `DanmakuElem` 的字符串字段；认证是半匿名，部分视频在无 SESSDATA 时只返回部分弹幕。另一份 [DeepWiki 整理](https://deepwiki.com/afiuh/bilibili-api-collect/8.1-danmaku-retrieval-and-formats)同样记录每段上限 6000。该依据与线上读数一致，因此结果保留 `complete=false`。

## 逐类最终判定

| 类别 | 已得到的最佳范围 | 仍未得到的精确原因 |
| --- | --- | --- |
| 微信公众号+搜一搜 | 已知 `mp.weixin.qq.com/s/<id>` 正文 30711 字；搜狗索引每页 10 条标题/摘要/账号/时间 | 四个评论接口真实浏览器下均 `base_resp.ret=-3 no session`；签名链接落验证页 |
| 微信视频号 | finder-preview 描述 176 字、作者、计数、封面和媒体元数据 | 评论交给 `WeixinJSBridge.openFinderView`，匿名网页无评论列表端点 |
| 快手+评论区 | H5 作品元数据与媒体地址；公开页 DOM 评论 0–16 条 | `visionCommentList` 页内请求 400002 验证码；移动短链 404；子回复无匿名端点 |
| B站动态 | 4 页 36 条动态；动态评论样本 3 根/43 子 | 页面自带评论请求 `is_end=true`，1192 只是提示；完整树不在匿名窗口 |
| B站专栏 | 正文 1558 字、3 条回复 | 有界公开样本，隐藏/删除未证 |
| B站弹幕 | 分段接口 6 个真实段 1824 条消息、1345 条唯一正文 | 半匿名接口只返回部分弹幕；BAS/互动弹幕不在该端点 |
| 知乎 | 答案正文 2148 字、回答评论 6/6；文章正文 | 问题/文章评论 403 或 200 空数据；圈子、盐选需登录 |
| 豆瓣小组 | 公开话题正文、337 条回复等有界样本 | 裸 topic 403；私密小组与超大回复树未证 |
| QQ频道 | feed 10 条、正文 637 字、13 根+12 条内嵌回复 | 第二页空批、四种 rankingType 同集；totalNum 不是完整评论数 |
| 大众点评/美团 | 携程美食 9 条点评作为替代路线 | 大众点评 PC 验证壳、移动扫码登录；原始评论不可读 |
| 高德地图 | 无原始评论；百度地图 28/28 作为同类替代 | `/place/<POI>` 302 到 SSR 外壳并请求 `service/checklogin` |
| 闲鱼 | MTOP 商品标题、描述、价格、9 图 | 聊天会话是交易双方私信，匿名不可读 |
| 淘宝/京东 | 商品元数据与页面占位 | 淘宝 MTOP 旧 API 下线、新 API RGV587；京东 601/403/444 |
| 什么值得买 | 835/835 根评、68/68 回复 | 隐藏/删除评论和完整服务端父子树未证 |
| 携程/马蜂窝 | 携程问答 20 askId、2/2 回答、10 景点点评、9 美食点评；马蜂窝短笔记正文与可见评论 | 马蜂窝 POI 评论页 WAF；完整游记评论树未证 |
| 飞猪 | 无 | 内容页三次 25s 超时；移动页 200 但为淘宝壳、无游记或评论节点 |

所有条目均 `complete=false`。全程未登录，未读取或索要 Cookie、令牌、浏览器 profile，未绕验证码或轮换身份；站点自签匿名参数仅在内存使用。失败项保留接口级回执和 SHA-256，成功项保留原始响应与 SHA-256。
