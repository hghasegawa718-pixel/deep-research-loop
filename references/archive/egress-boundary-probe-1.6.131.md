# 匿名出口边界探针（1.6.131）

2026-11-20 在当前出口复核两条此前可用的 Reddit/TikTok 匿名入口，均超时：

- `https://www.reddit.com/auth/v2/oauth/access-token/loid` — `URLError: timed out`，HTTP 状态 null，0 字节。
- `https://www.tiktok.com/api/comment/list/?aid=1988&aweme_id=6718335390845095173&count=20&cursor=0` — `URLError: timed out`，HTTP 状态 null，0 字节。

原始结果、空响应二进制与 SHA-256 留在 `assets/live-receipts-1.6.131/egress-boundary/`，结果 SHA-256 `dfa90fafee85e7f55c9186b315698a32fe12cf0d45ecac979ffc7629356c0d80`。新增 `scripts/research_egress_boundary.py` 对每个 URL 只发一次普通 GET，保存状态和原始字节，不自动重试、不发凭据、不读 Cookie/令牌/browser profile、不解验证码。

```text
python scripts/research_egress_boundary.py \
  --case-name <本次名称> --url <公开URL> --url <公开URL> \
  --output-dir <目录> --timeout 25
```

这两个超时只描述当前出口此刻的状态，不证明平台永久不可用；此前留存的 GQL / TikWM 成功回执仍然有效。研究员遇到匿名路线退化时先用这个探针取证，再决定是否换用已封装的替代路线或记录新边界，结果保持 `complete=false`。
