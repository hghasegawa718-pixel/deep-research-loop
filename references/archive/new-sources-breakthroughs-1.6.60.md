# 1.6.60 快手匿名 H5 签名评论

新增 `scripts/research_kuaishou_amagi_comments.py` 和包内 `assets/kuaishou-amagi-runtime/`（@ikenxuan/amagi 7.0.0-beta.11 的 dist 与运行依赖，附 GPL-3.0 LICENSE 和 README）。命令：

```
python scripts/research_kuaishou_amagi_comments.py --url https://www.kuaishou.com/short-video/<id> --number 50 --output-dir <dir>
```

首轮匿名实测读到 40 条真实根评论，提示总数 4187；两次真实根 id 的回复端点返回空数组；随后同一作品请求进入 `RATE_LIMITED`，已停止。所有原始响应逐份保存 SHA-256，结果固定 `complete=false`，不读 Cookie、不登录、不绕验证码。包内 runtime 使用本机 `node`，不需要全局 npm install。
