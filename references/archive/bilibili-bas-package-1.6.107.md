# 1.6.107 B站 BAS 互动弹幕包

`research_bilibili_danmaku_meta.py` 在公开 cid 62131 的 DmWebViewReply 中返回一个 `special_danmaku_urls`。新增 `research_bilibili_bas_package.py --url <公开bin地址> --output-dir <目录> [--proxy ...]` 直接读取该公开 BAS 包，解出 protobuf 条目、mode 与 BAS 脚本中的 `content` 文本。线上回执：164 条条目、163 条 mode=9 命令弹幕、mode 集合 `[8, 9]`。

回执：`assets/live-receipts-1.6.107/bilibili-bas-package-result.json`，SHA-256 `753c311cabfdcf14efb50bfd23aeaf1d14be2e018033f600972576b78adc936b`。BAS 包只是该视频公开互动弹幕的一个窗口，不推断隐藏或删除条目，`complete=false`。不登录、不读 Cookie/令牌/profile，签名查询值脱敏。
