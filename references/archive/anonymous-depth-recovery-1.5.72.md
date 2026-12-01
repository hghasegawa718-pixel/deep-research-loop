# 1.5.72 Nitter 公共搜索默认深分页

`research_nitter_public.py` 原先默认 3 页，公开镜像的 `Load more` 游标很快就被预算截断。现在默认 `--pages 20`（适配器本身上限 20）。

本机 7890 代理、`nitter.mie.foundation`、查询 `OpenAI` 实测：

| 页数 | 唯一推文 ID | 停止原因 |
| --- | --- | --- |
| 3 | 78 | PAGE_LIMIT |
| 10 | 244 | PAGE_LIMIT |
| 20 | 488 | PAGE_LIMIT |

20 页仍由预算结束，镜像可能还有更多，但适配器不因此声称完整。429 或机器人检查会停止并记录；不换实例轮换身份、不绕验证、不读 Cookie/profile。

证据：`work/social-platform-audit-20261118/nitter-default-audit-1815-3/`、`nitter-default-audit-1815-10/`、`nitter-20p-1815/`。
