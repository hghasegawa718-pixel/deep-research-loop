# 可见内容与公开视频字幕输入

这些工具在当前研究同意范围内解析宿主已取得的文字。每次传本轮 `db/run_id/question_sha256/prompt_id`；平台按schema固定。数据库只读、无HTTP预算消耗。导出应附实际浏览器读取回执，解析器只验证输入一致性。

## 浏览器到MCP

使用正常宿主浏览器读取实际DOM或可见文本。只采目标原帖和展开的评论，排除推荐栏、自动摘要、登录材料及账号面板；导出前去除URL追踪/认证参数。XHS `/search_result/{24hex}`是正常搜索候选，原帖通常显示为`/explore/{24hex}`。保留两阶段实际读取，不能由链接形态声称正文读过。

`parse_visible_social_context(visible_json)`接受：

- `visible-x-conversation-v1`：`source_url`与`items`的规范帖链接、作者handle、正文相匹配。可选 `published_datetime_attribute` 仅接受带时区的有效ISO日期时间，按提供的DOM属性保留并注明该依据，不作独立发布时间认证；`visible_text_truncated` 为实际观察的bool/null，不从省略号推断。对话出现顺序不充当直接回复关系。
- `visible-tiktok-post-v1`：目标`post`和`comments`、展开`replies`，可见文案与评论分开；媒体块未读时只记录其存在。
- `visible-xiaohongshu-note-v1`：`source_url/post/note_id`一致，作者公开profile、正文、`dom_comment_id`及`displayed_under_comment_id`保留；DOM分组与服务器comment/parent ID分开。输入`coverage`可记录`ui_end_marker`和实际加载节点数，完整性仍未知。
- `visible-weibo-post-v1`：规范 `https://weibo.com/<数字UID>/<状态token>` 与原帖作者 `/u/<UID>` 一致；评论按各自profile归属，不从@提及猜作者或父节点。保留8行实际文字，其中7条实质正文、1条仅提及加未读图；33报数、显示时间与未读图分开。状态token不冒充数字服务器ID。
- `visible-douyin-post-v1`：规范video身份由已观察到的目标模态ID构造时，须明确 `source_url_basis` 与构造依据；`observed_source_url:null` 保留未独立导航该video URL的事实。`post.video_id/observed_modal_video_id`必须一致，caption不是音视频语义。评论按本地AX定位及各自显示名保留；9候选、6条保存文字、18DOM行未全导出、未归属尾句分别记录，不能补成18条正文。作者URL/ID、媒体、服务器评论/父ID与层级保持未知。

- `visible-tieba-thread-v1`或`normal-tieba-visible-observation-v1`：同一规范HTTPS `tieba.baidu.com/p/<ID>`与`thread_id`；主文、显示名、原始渲染评论及仅去显式回复前缀的prose分别保留。GUI楼层/分组与回复对象标签不认证server parent；未读图、纯图行、仅前缀行与正文计数分开。按贴吧重新核验同意，原始JSON重复key会拒绝。具体字段见[贴吧MCP契约](tieba-visible-mcp.md)。

`parse_youtube_visible_context(visible_json)`接受`visible-youtube-video-v1`：规范`source_url`，`post.video_id/title/author/author_url/description_selection/description_selection_scope/chapters/media_watched`，以及选定`comments`与`coverage`。评论定位URL只带`v/lc`，与视频绑定；`displayed_under_url`只是实际展开位置，`server_parent_id`未知。保留作者介绍“选段”范围和可见评论选择，自动摘要不混入作者正文。

可见输入schema的具体必填项由随附模块校验。先把一个实际页面样本交给解析器，核对正文与归属，再扩大样本。空body、未知时间和按钮数差异按返回使用；解析成功不证明传入数据真实采集或全部讨论已读。

## Tumblr 可见原作、转发与评论

`parse_tumblr_visible_context(visible_json)` 接受 `visible-tumblr-conversation-v1`。每次按 Tumblr 重新核验本轮同意和完整绑定；只解析传入导出，不联网或读取浏览器。原作正文、转发新增文字与每条评论分别署名；转发页可显示同一原作家族的共享 notes，不能据此认定评论直接回应转发附言。`displayed_under_locator` 只保留 GUI 分组，server parent ID 与完整性保持未知。具体字段与输出契约见 [Tumblr MCP 输入与输出](tumblr-visible-mcp.md)。实际原帖、评论及SDK回执不随skill分发。

## 公开字幕窗口

宿主具备`content.exportYouTubeTranscript()`时，在正常HTTPS视频页确认公开转写入口后使用它。只读工具返回的准确文件；完整导出保存在研究内部原件区，发布只包含必要定位和少量片段。

`parse_youtube_transcript_window(source_url,transcript_text,from_seconds,to_seconds,max_segments)`处理实际导出的UTF-8文字。header视频ID须与规范watch URL相符，保留language和auto-generated/manual属性。返回按段起始时间`[from_seconds,to_seconds)`筛选的少量段落及原行号；同一秒可有多段，保留原顺序。输出字数/段数截断与时间窗口覆盖分别标记，字幕末段起始不推断视频时长。

本地CLI `research_youtube_transcript.py --help`可读取明确命名的字幕导出文件；MCP仅接受传入文字，不开放任意路径或下载URL。自动字幕用于定位论点，关键引语另做核验。
