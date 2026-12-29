# B站、YouTube、TikTok、抖音视频下载回退

本页用于用户明确同意使用对应平台、已有搜索词或视频地址，但 Agent Reach、MCP、字幕接口或普通页面读取没有取得可审查正文的情况。视频候选页只证明发现了对象；只有实际保存的 info JSON、字幕、媒体文件或明确受限回执才进入本次平台覆盖。

## 选路

1. 先保留关键词搜索返回、视频 ID、规范链接和实际错误。YouTube 可先试宿主字幕或可见文案接口，B站可先试 `bilibili read`、`research_bilibili_comments.py` 和分P接口。
2. 搜索路径也不可用时，可运行 `research_video_ytdlp.py` 的平台搜索回退：YouTube 使用 `ytsearchN:`，B站使用 `bilisearchN:`。小结果集先作为候选，不自动下载每个条目。
3. 对相关候选运行元数据读取；确认标题、作者、日期、简介或字幕与问题相关后，再下载一次选中视频。默认禁止播放列表。
4. 只需核对某个片段时，提供起止秒数并使用有界分段下载。完整视频仍是用户明确要求或正文无法从字幕定位时的后备。
5. 登录、年龄、会员、地区或验证码阻断时停止自动路径。用户可在正常浏览器自行登录；只有用户明确同意且宿主允许时，才可显式选择 `--cookies-browser`。脚本不复制、打印或保存 Cookie、令牌和浏览器配置。

B站和 YouTube 支持 yt-dlp 搜索选择器；TikTok 与抖音用于已知公开视频 URL 的元数据、字幕、媒体和有界片段。TikTok 的用户搜索、抖音的关键词搜索或评论仍须通过其他公开页面/搜索路线，不能把单个视频读取冒充站内关键词搜索。

如果普通直连超时而用户已开启本机代理，显式传入无凭据的 HTTP(S) 或 SOCKS 地址，例如 `--proxy http://127.0.0.1:7890`。脚本不读取系统代理、不猜常见端口，也不接受带用户名、密码、路径、查询参数或片段的代理地址；回执只记录实际使用的脱敏端点。系统代理、DNS 和 socket 错误分别保留，不能据此断言视频被删除或平台没有内容。

## 命令

先用 B站搜索找回候选：

```text
python scripts/runtime/research_video_ytdlp.py --search-query "充电宝 乘机" --platform bilibili --limit 5 --output-dir task/video-search
```

YouTube 搜索回退：

```text
python scripts/runtime/research_video_ytdlp.py --search-query "power bank airplane rules" --platform youtube --limit 5 --output-dir task/video-search
```

读取一个明确视频，下载不超过 720p 的媒体并尝试中英文字幕：

```text
python scripts/runtime/research_video_ytdlp.py --url "https://www.bilibili.com/video/BV..." --output-dir task/video-01 --mode auto --quality 720 --max-filesize 500M
```

TikTok 或抖音公开视频 URL 使用相同入口：

```text
python scripts/runtime/research_video_ytdlp.py --url "https://www.tiktok.com/@user/video/..." --output-dir task/tiktok-01 --mode metadata
python scripts/runtime/research_video_ytdlp.py --url "https://www.douyin.com/video/..." --output-dir task/douyin-01 --mode video --quality 720
```

只取相关片段：

```text
python scripts/runtime/research_video_ytdlp.py --url "https://www.youtube.com/watch?v=..." --output-dir task/video-01-segment --mode video --quality 480 --section-start 60 --section-end 180 --max-filesize 200M
```

显式走用户已开启的本机代理：

```text
python scripts/runtime/research_video_ytdlp.py --url "https://www.youtube.com/watch?v=..." --output-dir task/video-01-proxy --mode metadata --proxy "http://127.0.0.1:7890"
```

只读取一个 YouTube 视频的有界顶层热门评论样本：

```text
python scripts/runtime/research_video_ytdlp.py --url "https://www.youtube.com/watch?v=..." --output-dir task/video-comments --mode comments --comment-limit 50
```

`yt-dlp`、ffmpeg 和 ffprobe 的发现只证明本地工具状态。脚本输出目录中的 `ytdlp-result.json` 记录每次调用的返回码、受限类别、实际文件、字节数、SHA-256、info JSON 摘要、代理端点和可用的 ffprobe 流信息。命令日志与 info JSON 在落盘前去掉 URL 查询参数、片段、认证头和 Cookie 类字段；这不会改变媒体文件或字幕文件。

仅取元数据时使用 `--mode metadata`；该模式不触发字幕下载，避免字幕接口的临时 `429` 把已经公开可读的视频信息误判为整次失败。媒体模式的字幕请求属于可选增强：字幕接口失败仍可保留已下载媒体和 info JSON，并在命令回执中标明具体受限类别。

## 下载后验收

- **元数据**：题名、上传者、发布日期、规范页面地址、时长、简介和 live/availability 字段。
- **字幕**：语言、人工/自动属性是否可确认、时间范围、编码替换字符和截断范围。没有字幕时不把媒体文件记作“已读全文”。
- **媒体**：确认实际文件存在、哈希稳定、时长与容器信息；需要视觉/音频理解时，另用当前环境允许的本地工具审阅。文件成功下载不等于内容已被理解。
- **评论**：`--mode comments` 只支持单个 YouTube 视频，保存顶层热门评论样本；B站评论通过 `research_bilibili_comments.py` 单独读取。两者都不是完整评论树。
- **证据**：搜索卡片、元数据、字幕、媒体画面和评论分别登记来源与实际读取层级。视频里的作者原话、字幕自动转写、画面文字和二次转述不能互相冒充。

失败回执至少保留 URL 或视频 ID、脱敏命令、返回类别、时间、输出目录和已有文件哈希。`403`、登录墙、限流、unsupported URL、超时与损坏下载分别处理；超时或下载中断不得据空目录推断视频不存在。
