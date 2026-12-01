# 1.5.79 匿名回执并集：Instagram 与 Reddit

## Instagram

- 输入一：`work/social-platform-audit-20261118/instagram-anon-full-1565/instagram-anon-result.json`，匿名移动 GraphQL 141 页读到 2462 个唯一评论 ID，`cursor_exhausted`。
- 输入二：`work/social-platform-audit-20261118/igwatcher-recovered-1583/instagram-igwatcher-replies-result.json`，公开 widget 深跑读到 229 主评和 19 回复，`cursor_exhausted`。
- 并集回执：`work/social-platform-audit-20261118/instagram-union-1603/instagram-union-result.json`。2462 + 248 对应 200 个重叠，得到 2510 个唯一节点，其中 48 个只来自 IGWatcher；`complete=false`。
- 每个节点保留来源列表；正文、作者、时间和父 ID 按两个回执的公开字段归一，不凭空补全嵌套树。

## Reddit

- 输入：`reddit-gql-350-1575`（CONFIDENCE 7560）、`reddit-gql-sort-new-80-1577`（NEW 2977）、`reddit-extra-sorts-1599`（TOP/QA/CONTROVERSIAL/OLD 合计 7504）。
- 并集回执：`work/social-platform-audit-20261118/reddit-receipt-union-1604/reddit-union-result.json`，8744 个唯一评论（3003 根、5741 回复），提示总数 9072；额外四种排序相对 NEW+CONFIDENCE 增加 413 个节点。
- 仍然 `complete=false`；公开计数字段只是线索。不同排序窗口不能证明顺序完整或回复树完整。

## 验证与边界

- 新增 `tests/test_receipt_unions_1605.py`，覆盖去重、来源列表、回复识别和 post id 不一致拒绝。
- 两个适配器只读取本地回执，不联网、不读取 Cookie、登录态、令牌或浏览器 profile，不绕过验证码。
