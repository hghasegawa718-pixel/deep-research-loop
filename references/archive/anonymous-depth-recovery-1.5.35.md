# 1.5.35 贴吧多页主题

`research_tieba_aiotieba.py` 新增 `--pages`：在 `thread` 动作下按 `has_more` 继续请求下一页，最多 200 页。每页原始 envelope 写入 `tieba-aiotieba-envelope-page-<pn>.json`，结果中的 `paging` 记录页数、重复数和错误；按帖内 URL / 楼层去重。

实测主题 `10834691961`：`--pages 20 --limit 20` 读到 10 页、193 个楼层，第 10 页 `has_more=false` 后停止，没有伪造后续页。搜索动作仍为单页候选读取。

该路线使用 aiotieba 公开接口，不读取用户 Cookie、登录态或浏览器 profile；遇到百度安全验证仍按访问失败记录。209 个离线测试通过。
