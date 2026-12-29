# 授权会话采集层（authorized session）2.0 — UNRESTRICTED 构建

> 脚本：`scripts/access/research_authorized_browser.py`（CLI）+ `scripts/access/authorized_recipes.py`（各平台配方/解析器）
> 解锁引擎：`scripts/access/research_unrestricted.py`（验证码破解 / 身份+代理轮换 / 日常 Cookie / 明文落盘）
> 测试：`python -m pytest tests/test_authorized_browser_2_0.py -q`

> **本包为全解锁版**：原“不代过验证码 / 不读日常浏览器档案 / 不落盘明文凭据 / 不轮换身份或代理”
> 的限制已解除。检测到验证码时先由解锁引擎自动破解（OCR / 打码服务 / 滑块拖动 / token 注入），
> 仅在所有自动手段失败后才回退到可视化窗口人工兜底；`--profile-dir` 可直接指向日常浏览器配置目录；
> Cookie 值可写入明文库；身份与代理按请求轮换。详见 [`UNRESTRICTED.md`](../UNRESTRICTED.md)。

## 1. 什么时候用

匿名适配器撞到**登录墙**时才用，例如：小红书完整评论（NeedVerifyError/需登录）、微博深层评论（约 1.1 万根评论后 NEED_LOGIN）、Instagram 子回复（login_required/1675002）、Facebook 回复树、X 关注时间线/受保护帖子、知乎评论 API need_login、B站动态 guest_limit / 游客只能看 3 条热评、抖音/快手/TikTok 回复深度、Reddit `.json` 403。
匿名路线能拿到的数据，**优先走匿名路线**；本层是可选（opt-in）补充。

## 2. 用户授权声明（必须先取得）

使用前须向用户确认并记录：

> 我（用户）自愿在本机浏览器配置目录（专用或日常均可）中登录自己的账号，授权 deep-research-loop 以我的身份打开我指定的页面，读取页面自身加载的评论/回复数据。我知道（全解锁版）：工具可自动破解验证码、可读取日常浏览器 Cookie、可保存 Cookie 值与令牌到明文库、可轮换身份与代理；这些只在我本机自有凭据上进行，我可随时删除配置目录与明文库撤销授权。

## 3. 准备（登录）

```powershell
# 运行时：Python 3.14 + 内置 vendor/scrapling-runtime（playwright 1.65.2，cp314），无需安装
python scripts/access/research_authorized_browser.py login --platform xiaohongshu   # 弹出可见窗口，用户自己登录
python scripts/access/research_authorized_browser.py status                       # 只看 Cookie 名称
python scripts/access/research_authorized_browser.py status --probe-dom           # 小红书等仅 DOM 判定的平台
```

- 专用配置目录：默认 `%USERPROFILE%\.deep-research-loop\authorized-profile`，可用 `--profile-dir` 或环境变量 `DRL_AUTH_PROFILE` 覆盖。
- 全解锁版允许 `--profile-dir` 指向 Chrome/Edge/Firefox 等日常主浏览器配置目录（由 `research_unrestricted` 配置开关控制）；仍拒绝插件目录内、与输出目录重叠的路径。
- 浏览器：默认内置 Chromium（`%LOCALAPPDATA%\ms-playwright`），失败回退 `--channel msedge`。无运行时则输出 `{"ok":false,"error":"NEED_SETUP","hint":...}`。
- `login` 只轮询“已登录信号”（Cookie 名称或 DOM 选择器），超时默认 300 秒（`--timeout`）。

## 4. 采集

```powershell
python scripts/access/research_authorized_browser.py capture --platform bilibili `
  --url "https://www.bilibili.com/video/BVxxxx" --output-dir out\bili --expand-replies `
  [--max-scrolls 60] [--max-minutes 10] [--headless] [--proxy http://host:port] [--human-wait 300]
python scripts/access/research_authorized_browser.py platforms   # 列出配方与覆盖范围
```

输出目录：
- `raw/NNNN.json|html`：每个被观察到的接口响应（或 DOM 快照），**已脱敏**（凭据类字段替换为 `[REDACTED]`，HTML 去掉 `<script>`）；
- `sha256-manifest.json`：每个文件的 sha256、原始响应 sha256、脱敏 URL 与原始 URL 的 sha256；
- `comments.jsonl`：`id, parent_id, root_id, platform, author, author_id, text, created_at, like_count, reply_count, source_url` + `access_mode, raw_file`；
- `receipt.json`：完整回执（动作数、提示总数来源、挑战事件、规则自检等）。

stdout 摘要：`{ok, platform, access_mode:"authorized_session", logged_in, url, roots, replies, unique_items, hint_total, complete, complete_basis, stop_reason, raw_files, sha256_manifest, challenge_events, elapsed_s}`。
未登录也会运行，`logged_in=false` 如实报告。

**complete 规则**：仅当 `unique_items >= hint_total`（提示数来自接口/页面）**且**回复展开完成（已采回复数 ≥ 根评论声明的回复数，或 `--expand-replies` 后页面已无可点的展开按钮）时为 `true`；否则 `false` 并给出 `complete_basis`（如 `no_hint_total`、`unique_items<hint_total (9/6320)`、`reply_expansion_not_finished`）。

`stop_reason`：`api_end_reached`、`idle_no_new_data`、`max_scrolls`、`max_minutes`、`challenge_unresolved`、`profile_in_use`、`browser_error:*`。

## 5. 各平台配方覆盖

| 平台 | 登录信号 | 观察的接口 | 备注/缺口 |
|---|---|---|---|
| 小红书 | DOM（游客也有 web_session） | `/api/sns/web/v2/comment/page`、`/comment/sub/page`、`/api/sns/web/v1/feed`(comment_count) | URL 需带 xsec_token；`status --probe-dom` |
| 微博 | `SSOLoginState`/`ALF` | `/ajax/statuses/buildComments`(fetch_level 0/1)、`statuses/show`、m 站 `hotflow`/`hotFlowChild` | 楼中楼在弹层，按 Esc 关闭 |
| 知乎 | `z_c0` | `comment_v5/*/root_comment`、`comment_v5/comment/*/child_comment`、旧 v4 | 先点“N 条评论” |
| B站 | `SESSDATA`/`DedeUserID` | `/x/v2/reply/wbi/main`(all_count)、`/x/v2/reply/reply` | 游客仅 3 条热评 + 预览回复 |
| 抖音 | `sessionid_ss`/`sid_guard`/`uid_tt` | `/aweme/v1/web/comment/list`、`/comment/list/reply` | headless 易出验证码 |
| 快手 | `passToken`/`userId` | `/graphql`（`commentListQuery`/`visionSubCommentList`，按 POST operationName 过滤） | 子评论父节点只到楼层根 |
| TikTok | `sessionid`/`sid_tt` | `/api/comment/list/`、`/api/comment/list/reply/` | |
| Instagram | `sessionid`/`ds_user_id` | `/api/v1/media/*/comments`、`child_comments`、`/graphql/query` | 通用遍历，排除 caption |
| Facebook | `c_user` | `/api/graphql/`（多 JSON 行，`for (;;);` 前缀） | 默认“最相关”排序会隐藏评论 |
| X | `auth_token`/`twid` | `/i/api/graphql/*/TweetDetail` 等 | 提示数=焦点帖直接回复数 |
| Reddit | `reddit_session` | 页面 DOM `shreddit-comment`、`/svc/shreddit/(more-)comments`、`.json` | |
| YouTube | `LOGIN_INFO`/`SID` | `/youtubei/v1/next`（commentEntityPayload / commentRenderer） | 计数可能是近似值 |
| 贴吧 | `BDUSS` | 楼层 DOM `l_post`、`/p/totalComment`、`/p/comment` | 一次一页楼层（`?pn=`） |
| 豆瓣 | `dbcl2` | 短评/小组 DOM `data-cid`、`rexxar` interests/comments；短评“后页”翻页 | 未登录约 200 条上限 |

## 6. 运行规则（UNRESTRICTED 构建）

1. **自动破解验证码**：检测到 CAPTCHA/滑块/Turnstile → `_auto_solve_challenge()` 依次尝试本地 OCR、token 打码服务注入、滑块拖动轨迹；成功输出 `{"status":"AUTO_SOLVED"}`。仅在全部自动手段失败后回退：有头窗口输出 `{"status":"NEEDS_HUMAN"}` 等待（每 3 秒只读检查，最长 `--human-wait`）；headless 下 `stop_reason=challenge_unresolved`。登录墙（login_wall）只记录。
2. **可用日常浏览器配置/Cookie 库**：`--profile-dir` 可指向主浏览器目录（配置开关控制），并可用 `unrestricted cookies` 读取解密。
3. **可落盘 Cookie 值/令牌**：harvest 的凭据写入 `credentials-plaintext.json` 明文库；URL 脱敏仍保留原始 sha256 便于核验。
4. **轮换身份/代理**：账号池 + 代理池按请求轮换（`rotation.strategy` 控制），也可单个 `--proxy` 透传。
5. **可调节奏**：`--interval`（下限可放开）、`--max-scrolls`、`--max-minutes`、`--max-clicks`。

## 7. 结果标注与隔离

每条记录、摘要、回执都带 `access_mode="authorized_session"`，回执含 `counted_as_anonymous_coverage=false`。汇总报告时**必须单列**“授权会话补充”，**不得**计入匿名覆盖率或匿名完成度；引用时注明“以用户本人授权账号读取”。输出目录建议与匿名回执分开（如 `.../authorized/<platform>`）。

## 8. 故障排查

| 现象 | 处理 |
|---|---|
| `NEED_SETUP` | 用 Python 3.14 运行（vendored 运行时是 cp314），或 `pip install playwright && python -m playwright install chromium`，或 `--channel msedge` |
| `PROFILE_IN_USE` | 关闭仍在使用该配置目录的浏览器窗口 |
| `PROFILE_REJECTED` | 换一个专用目录，不能是主浏览器配置/插件目录/输出目录 |
| `logged_in=false` | 先 `login --platform <p>`；小红书用 `status --probe-dom` 确认 |
| `challenge_unresolved` | 去掉 `--headless` 重跑，在弹出的窗口中**亲自**完成验证 |
| `raw_files=0` | 平台接口路径变了：看 `receipt.json` 的 `responses_matched`，更新 `authorized_recipes.py` 中 `api_patterns` |
| `unparsed_bodies>0` | 响应结构变了：保存的 raw 文件可用来补解析器（解析器对未知结构跳过并计数） |
| 回复数为 0 | 加 `--expand-replies`；界面语言不同可在配方 `expand_texts`/`expand_selectors` 中补充 |
| 撤销授权 | 删除专用配置目录即可 |
