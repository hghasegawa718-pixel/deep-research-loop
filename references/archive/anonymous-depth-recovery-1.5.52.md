# 2026-11-18 贴吧楼中楼深度窗口（1.5.52）

约束不变：匿名、公开、无需人工操作；不读 Cookie/profile，不绕验证码。

## 实测

测试主题 `10834691961`（`有男不玩ml` 吧）。`research_tieba_aiotieba.py --action thread --input 10834691961 --pages 12 --limit 30 --comment-limit 200` 读到 193 个楼层、54 条楼中楼，提示共 56 条；仅两个楼层各少 1 条（可能是已删内容）。

对照此前 `--comment-limit 50` 的 10 页运行：193 个楼层只有 36 条楼中楼，楼层 3 的 `reply_count=20` 只返回 4 条；改为 200 后同一楼层返回完整 20 条。aiotieba 4.8.4 会对 `rn=200` 打印 `check_rn ... out of range [1, 50]` 警告，但响应确实包含更多楼中楼，因此警告被记录为工具行为而非读取失败。

## 变更

`research_tieba_aiotieba.py` 的 `--comment-limit` 默认值从 50 改为 200，并在帮助文本中说明该实测行为。结果仍 `complete=false`：楼层与楼中楼都是可见窗口，剩余 2 条提示差不伪造。

证据：`work/social-platform-audit-20261118/tieba-deep-1552c/tieba-aiotieba-result.json`（193/54），`work/social-platform-audit-20261118/retries/tieba-pages-1574/tieba-aiotieba-result.json`（193/36 对照）。
