# Agent Reach 补充渠道

当用户指定 Agent Reach，或现有搜索缺少平台正文、评论、字幕时读取本文件。插件已封装 Agent Reach 1.6.1、所需 Python wheel、OpenCLI、CloakBrowser、Node、Playwright 浏览器桥和 FFmpeg，先使用插件私有环境，不依赖本机全局安装。

## 按缺口选动作

用 `agent-reach channels` 查看当前版本实际参数，再调用需要的渠道。已有公开来源工具能读到所需内容时直接使用；Reach 用来补尚未覆盖的字段。参考调用形式：

```text
agent-reach bilibili search "<关键词>" --limit 3
agent-reach bilibili read <已发现的BV号>
agent-reach youtube search "<关键词>" --limit 3
agent-reach youtube subtitle <已发现的视频ID> --lang zh-Hans,zh,en
agent-reach reddit search "<关键词>" --backend public-web --limit 3
```

命令只表示选路，执行后才登记取数。使用结构化参数或参数数组传值，保存原返回与对应命令、时间、版本和实际 backend。CLI 调用单独计数；内部网络请求数量未观测时保留未知，不把一次 CLI 当作一次 HTTP 或执行器 web 派发。

## B站、YouTube 视频下载回退

搜索或字幕入口返回 `NEED_SETUP`、限流、空结果、只有标题、字幕接口不可用或浏览器页面只有播放器时，读取 [视频下载回退](video-download-fallback.md)，使用 `scripts/runtime/research_video_ytdlp.py`。已发现 BV/av、视频 ID 或规范 URL 时直接下载；连搜索也被阻断时，脚本可用 yt-dlp 的 `bilisearchN:` / `ytsearchN:` 选择器先取候选。先做搜索或元数据读取，再下载被选中的相关视频；不盲目下载整个推荐流或播放列表。

实际下载时默认禁止播放列表、限制文件大小和时长，并尝试保存 info JSON、中文/英文字幕和最多 720p 视频。需要核对的只是片中一段时传 `--section-start/--section-end`，避免无谓传输。成功标准是实际文件、元数据和哈希均已落盘，ffprobe 摘要可读；拿到媒体不等于已经理解画面或口述内容。若 yt-dlp 报登录、年龄、会员、验证码或地区阻断，停止该路径并按正常页面接手，不把 Browser Cookie 配置写入研究包。

## Agent Reach 统一只读桥

X、Reddit、小红书、Instagram、Facebook 的获准 `agent-reach` 渠道由 `scripts/access/research_agent_reach.py` 统一执行。脚本只接受各渠道已声明的读取动作：

- X：`search`、`profile`、`tweets`、`thread`
- Reddit：`search`、`read`、`subreddit`
- 小红书：`search`、`read`、`comments`
- Instagram：`search`、`profile`、`posts`
- Facebook：`search`、`profile`

示例：

```text
python scripts/access/research_agent_reach.py --platform reddit --action search --input "目标关键词" --backend public-web --limit 5 --output-dir task/social-reddit
python scripts/access/research_agent_reach.py --platform twitter --action thread --input "公开推文URL或ID" --output-dir task/social-x
```

脚本每次只调用一次 Agent Reach，不自动重试；输出目录保存 `agent-reach-result.json` 和 Agent Reach 原始 JSON 回执。脚本先查找插件私有运行环境 `%LOCALAPPDATA%/deep-research-loop/agent-reach/venv`，未找到才回退本机 `agent-reach`。回执的 `command.source` 明确记录 `bundled_private_runtime`、`explicit` 或 `global_fallback`，其他对话无需依赖上一对话暂存的模块变量。

插件 ZIP 已包含 Agent Reach 1.6.1 wheel、Python 3.10–3.14 的 Windows x64 依赖轮子、aiotieba、OpenCLI 1.8.7 与扩展 1.0.27、CloakBrowser 146 浏览器归档、Node.js 26.9.0、Playwright Node 桥和 FFmpeg 9.0.2/ffprobe。运行 `scripts/access/research_agent_reach_setup.py --check` 校验 `SHA256SUMS`；`--install` 从包内文件创建私有 venv 并解压 Node/Playwright/FFmpeg；`--prepare-browser` 从包内安装浏览器依赖并解压 CloakBrowser。已有同版本缓存直接复用。安装、登录和平台访问分别验收。

`NEED_LOGIN`、验证码、限流、平台阻断和普通上游故障分别保留。X、小红书等实际结果显示登录墙时，只记录登录交接状态；用户必须在 Agent Reach 专用浏览器中本人完成登录，研究脚本不读取或保存密码、Cookie 和令牌。Instagram 若返回“HTTP 404 - make sure you are logged in”，统一归类为 `NEED_LOGIN`，避免误报成普通网络故障。

`--backend public-web` 只用于渠道声明的公开搜索或正文动作。公开网页结果只证明当次可见文本，不证明站内排序、完整评论树或最新状态。站内动作需要 `--backend opencli` 或省略后端，由 Agent Reach 按正常路线处理。

Agent Reach 的 `web` 渠道也通过同一脚本做公开发现和正文读取，用于没有专用渠道或专用渠道受阻的抖音、TikTok、贴吧、微博、Tumblr 等平台。此时动作的 `community_platforms` 必须明确记录实际研究平台；`web` 只表示本次公开索引/正文通道，不能替代平台归属。`exa`、`jina` 只可通过 `--backend` 显式选择。

需要按 X、小红书、Instagram、TikTok、抖音或 Reddit 限定站内发现时，读取 [公开索引后备](public-index-fallback.md) 并使用 `research_public_index.py`。它把搜索结果和可选正文读取保存为两个独立回执。已知 X、Reddit、YouTube 或 TikTok 规范链接时，再按 [公开元数据后备](public-metadata-fallback.md) 使用 `research_public_metadata.py`；这是独立的公共端点回执，不与 Agent Reach 登录墙混写。

专用浏览器、CloakBrowser、Playwright 或 OpenCLI 扩展安装失败时，按 [Agent Reach 浏览器依赖修复](agent-reach-repair.md) 核对私有环境、官方 Release 大小和 SHA-256。依赖修复不得关闭官方校验或把登录墙改写成依赖故障。

Agent Reach 1.6.1 的 `bilibili read` 是标题、作者、简介和统计，`youtube subtitle` 才读取字幕正文；这两个渠道没有统一 comments 动作。现在由 `research_bilibili_comments.py` 读取 B站有界公开评论与楼中楼样本，由 `research_video_ytdlp.py --mode comments` 读取 YouTube 顶层热门评论样本。字幕来源、语言、自动识别属性和截断情况按返回保留；没有时间戳时只引用视频与具体内容，不编造时刻。小红书 read 返回文字描述；图片和视频内容另行处理。Reddit/X 等的 `public-web` 是公开索引或公开页面，不保证站内排序和完整讨论树。当前版本未声明抖音、微博、贴吧、TikTok、Tumblr 渠道，这些平台沿用原有接入路线。其他版本以实际 `channels` 为准。

## 看内容再判成功

按顺序核对：工具错误对象、返回正文类型、主题相关性、作者与原帖归属、截断/分页范围。`ok:true` 也可能返回安全验证页；搜索有结果也可能只有无关帖子。出现登录墙、验证页或平台拒绝时，按其实际内容登记访问状态并结束本次尝试，保留已取得的发现。正文、评论、字幕分别验收；视频简介不能记作视频已读，索引评论片段不能记作原帖评论树已读。

普通查询不改依赖。实际返回 `NEED_SETUP` 时再评估所需渠道的单项安装；`NEED_LOGIN` 时由用户在正常页面自行登录，密码和验证码留在页面。启用浏览器渠道前检查会话机制，遵守本轮宿主对浏览器控制、会话复制和凭据读取的约束；不因统一 CLI 可调用而改变这些约束。限流按服务节流，验证码/安全拒绝按正常接手流程处理。配置、profile、Cookie 和认证材料不进入研究来源包。

贴吧是独立的公开后备渠道：`research_tieba_aiotieba.py --action search` 支持全站或指定吧搜索，`--action thread --input <tid>` 读取有界主题楼层和楼中楼样本。它使用包内 `aiotieba` 4.8.4，只读、无自动重试；普通网页遇到百度验证码时，该 API 路线仍可单独尝试。结果需核对主题相关性、页码和可见评论上限，不能把搜索候选或样本楼层当作完整讨论树。

若用户问“现在哪些平台还有障碍、是否继续找过工具”，读取 [1.3.1 平台路线复核](social-platform-obstacles-1.3.1.md)。该页区分真实登录墙、地区/反自动化限制、官方授权门槛和已被实测排除的第三方替代，也明确 Facebook 原本就在十二平台清单中。

最后把实际可读的材料加入“问题→主张→来源”台账，说明它改变了什么判断或下一动作。平台声明、doctor 检查和安装回执属于工具状态，文章只引用实际取得且相关的内容。
