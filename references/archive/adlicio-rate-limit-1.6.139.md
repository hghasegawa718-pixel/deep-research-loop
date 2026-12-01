# 公共阅读器家族的限流边界（1.6.139）

- 本轮对同一阅读器家族的 `comment-scraper` 端点（Instagram 工具名）得到 HTTP 429，正文 `{"ok":false,"code":"rate_limited","retryAfterMs":3073475,"error":"Too many tries from this network. Try again in 52 minutes."}`。原始响应 SHA-256 `312c68786399dfa75e4ab60e2d0331f751827a86fc79c78226e17d58e8f3d1bc`，原件在 `assets/live-receipts-1.6.139/adlicio-rate-limit/api-response.json`。
- 这是一次明确的接口级限流回执，只描述该出口和时刻；不是永久服务关闭，也不提供可以继续请求的凭据。所有适配器都不自动重试，达到限流就保存回执并停止。
- 五个阅读器适配器（Instagram、TikTok、X 主页、Reddit、Facebook）现在在结果中显式输出 `error_code`、`retry_after_ms` 和 `rate_limited`，使 429 不再被记成未知失败。该字段只反映回执正文，不驱动任何重试或身份轮换。
