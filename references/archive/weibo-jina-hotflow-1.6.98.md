# 微博 Jina hotflow 回退（1.6.98）

新增 `scripts/research_weibo_jina_hotflow.py`。当微博 `m.weibo.cn` 直连不可用或当前出口返回验证时，可用公共 Jina Reader 读取同一匿名 `comments/hotflow` 第一页。它不读取用户 Cookie、令牌或 profile，不自动重试，也不绕过登录。

## 实测

公开帖 `5352434046339577`：

- 第一页：`--post-id 5352434046339577 --proxy http://127.0.0.1:7890`，Jina 返回 200、JSON `ok=1`，20 条真实根评；回执 [weibo-jina-hotflow-result.json](../../work/evidence/weibo-jina-adapter-1698-first/weibo-jina-hotflow-result.json)，结果 SHA-256 `ca5015f447081edea7e3a970678cd874d9e770e73e8b6014ea6cac569817705c`，原始 Reader 正文 SHA-256 `953d5d3cfe76efaa8c3ceb4d6d0492b7326b63722a6ef00c2a3cd09f8de0854c`。响应提示 `total_number=13647`，只作为覆盖线索。
- 游标页：把第一页给出的 `max_id=259566681445732` 交给同一 Reader，响应跳到 `passport.weibo.com/sso/signin`，解析为 `login_gate=true`、0 条评论；回执结果 SHA-256 `add5229b19d4b21434538ef0bf9277a30e5b68a1ec569571c4dc2869aaac416d`，原始正文 SHA-256 `ae4b7b829a373be451e05331b331fc48ccbafe5e2285ace121a060a7844bdb1b`。

## 边界

Jina 回退提供的是一页公开样本，不是更深的匿名窗口。带真实游标的第二页被微博登录页拦截，因此不继续重试、不绕验证码、不轮换身份。主适配器 `research_weibo_comments.py` 仍负责大样本 visitor 会话和 PC AJAX 分页；这条回退只在主路线受阻时补充可验证的第一页。所有结果 `complete=false`。
