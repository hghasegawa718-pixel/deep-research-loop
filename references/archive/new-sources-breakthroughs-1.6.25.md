# 1.6.25 新突破与新增边界

本轮只登记实际联网验证过的路线。所有正文与评论样本都是 `complete=false`；不读取 Cookie、登录态、令牌或浏览器 profile，也不绕验证码。

## 知乎：官方 Tardis 匿名镜像

`scripts/research_zhihu_tardis.py --url <公开回答或文章URL> --output-dir <目录> [--proxy ...] [--max-items N]` 直接请求 `www.zhihu.com/tardis/zm/ans/<id>` 或 `/art/<id>`，从页面内 `window.g_initialProps` 解析 SSR 数据，保留原始 HTML 与 SHA-256。真实 ID 来自公开分享链接或仓库公开契约；猜测 ID 不能作为否定证据。

线上答案 `1993418784334177262` 读到 2148 字正文、标题、作者、投票/评论提示；文章 `2062463440527136754` 同样读到 SSR 正文。普通问题页和专栏页仍为 403 zse-ck 挑战；Tardis 只覆盖已镜像子集，相邻答案的 landing 链接需要转成 zm 路径后复核，未镜像 ID 进入 `/tardis/error?status=500`。评论数只是提示，评论树、圈子、盐选和关注流没有匿名公开路线。`--max-items` 只会顺着 SSR 暴露的相邻链接读取，最多 30 条。

依据：ShareXtract 的公开 [知乎适配器](https://github.com/wuaishare/sharextract/blob/main/sharextract/extractors/zhihu.py) 与 [路由实测记录](https://github.com/WncFht/agent-basic-skill/blob/main/skills/link-get/packs/zhihu/references/routing.md)。本插件的实现独立编写，没有打包第三方源码。

## 携程：公开 reader 游记正文

`scripts/research_ctrip_travel.py --url <公开游记列表或详情URL> --output-dir <目录> [--proxy ...]` 通过 `r.jina.ai` 的公开页面投影读取页面。列表 `https://you.ctrip.com/travels/chengdu104.html` 读到 11 个真实 `/travels/<城市>/<id>.html` 详情链接；详情 `3951304` 保存 38375 字符正文投影（原始 markdown 51645 字节）。直连 `you.ctrip.com` 仍是验证码壳。列表只保留当前渲染链接，不自动翻无限页；评论正文没有从这个投影取得。

## 马蜂窝：公开 weng 短笔记

`scripts/research_mafengwo_weng.py --note <笔记ID或URL> --output-dir <目录> [--proxy ...]` 读取 `m.mafengwo.cn/weng/detail?id=<id>` 的公开 reader 投影。线上笔记 `1738033707659078` 读到正文、2 条可见评论和「查看 26 条评论」提示，原始 markdown 与 SHA-256 已保存。直接请求 `m.mafengwo.cn/mweng/wengdetailssr/weng?id=...` 只返回 209 字节探测壳；长游记 `/i/<id>.html` 的 reader 投影也只到 iframe 提示。没有绕探测或验证码，也没有读取被隐藏的评论。

## 京东评论新接口级边界

移动商品页点击「评价」后捕获的真实请求为 `api.m.jd.com/ware/comment/getCommentList?functionId=comment_getCommentList`，站点自签参数 `h5st`、`x-api-eid-token`、`uuid` 只在内存观察，不落盘。直连和本机代理均返回业务码 601；`sclub.jd.com/comment/productPageComments.action` 与 `getCommentListPage.action` 为 404，`club.jd.com/comment/productPageComments.action` 为 444。旧 `client.action?functionId=getCommentList` 返回 `no access`。本轮证据目录 `work/new-sources-20261119/boundary-1625`，全部脱敏。

## 总审计

`assets/new-sources-anonymous-audit-1.6.20.json` 的 `version` 已更新为 1.6.25，并加入 `breakthroughs_1625`；知乎、携程/马蜂窝/飞猪两行按本轮实测改写。文件名保留历史名称以免破坏既有引用。
