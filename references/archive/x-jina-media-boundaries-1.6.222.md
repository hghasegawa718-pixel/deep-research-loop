# 1.6.222 匿名路线复核与边界

本轮在不登录、不读 Cookie/令牌/浏览器 profile、不绕验证码、不轮换身份的前提下，做了三类可复核的改动。所有原始回执留在 `assets/live-receipts-1.6.222/`，每条结果均 `complete=false`。

## Jina HTTP 入口的 ConnectTimeout 修复

`research_wechat_comment_jina.py` 与 `research_weibo_jina_hotflow.py` 原先硬编码 `https://r.jina.ai/`，单一入口超时即整次失败。两者现在调用 `research_jina_reader.fetch_reader`，按官方文档的中国镜像 `https://r.jinaai.cn/` 与全局 `https://r.jina.ai/` 顺序各尝试一次，只在传输级失败时切换；HTTP 错误不切换，同一入口不重试。回执新增 `reader`、`reader_attempts` 与 `endpoint_failover_attempts`，原始正文 SHA-256 仍按实际返回字节计算。`tests/test_jina_endpoint_failover_16222.py` 用注入记录验证两个适配器都把首次 ConnectTimeout 与切换结果写进回执。

## X：nitter.netbub.com 新窗口

联网检索到公开实例列表后实测（本地代理仅作网络出口，无凭据）：

- `research_nitter_public.py --mode timeline --instance nitter.netbub.com --format rss --handle OpenAI --pages 2` 返回 18 个唯一状态 ID，`stop_reason=END_OF_PUBLIC_WINDOW`。回执 SHA-256 `27ea8bb5d6099bfb991e6edec5a66e28f22a221ee67890b7d356e26b00baee2a`，原始 RSS `74672d0d65b6c517c1a0ac4535df86d1dfc27fcb0501038c9122e0065d942f9c`。
- 同样实例的 `--mode search --format rss --query Qwen` 返回 `stop_reason=PARSE_ERROR`、0 条。原始 RSS SHA-256 `21986d6e889276890ac46afa4cc4f82719f9f5fac65ee900ebcaf666d98bb5d7`，回执 `d8a3476d89a75eaf2430c5c29ea4a2f65060d2d99f032ce18d8eedba22723435`。这是该实例搜索 RSS 格式的接口级边界，不把它写成搜索结果为空，也不改成登录路线。

该实例已在 `research_nitter_instance_probe_1200.py` 的候选集合内，无需新增代码；本轮结果是可用性复核。

## YouTube：视频必须实际下载并读取

第一次用 60 秒时长上限时，yt-dlp 正规地跳过了 213 秒的视频，回执 `6e975c18b57c311a15644cf9e52c81564b4509117559a20d0e051dffd18d9755`；这是过滤器边界，不是站点拒绝。放宽到 300 秒后成功下载 9,100,498 字节 WebM，ffprobe 读到 AV1 640x360 25fps 视频流与 Opus 48kHz 立体声音轨，抽取 3 帧和 contact sheet，音频重编码为 3,481,964 字节 AAC，保存 3 条字幕轨并做 5 秒本地 ASR。主回执 SHA-256 `21bcc0b23b59dabae7ce3b0b10a36dbfeb5f422bcf9edf3ab22f3b11c1eea376`。

模型已对 contact sheet 与 3 张抽帧逐张调用 `view_image`：画面是蓝砖拱廊中的男性演唱/表演、女性深色服装的近景，以及同一场景中背对镜头的男性舞蹈动作；样本帧没有可读取的文章文字。5 秒 ASR 只有 `(upbeat music)`，字幕轨给出歌词文本。直接观察记录 `visual-observation-1222.json` SHA-256 `6c42c2010a31893e1c6bfc0aab0fc47d241c35f354e5ef21671bfd0bcc037042`。三条帧/字幕/音频证据各自留存，`complete=false`。

## 仍未突破的结构性边界

本轮没有新增登录态或验证码绕过能力。X 关注流与受保护推文、小红书原生会话与完整评论树、Instagram 原生会话与完整线程、微博约 11,013 条之后的更深评论、TikTok 受限出口、部分平台完整回复树仍依此前接口级证据保持受限。付费数据服务只在用户自有密钥下规划，本轮没有调用。
