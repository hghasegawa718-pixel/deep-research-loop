# 贴吧可见导出契约

`parse_visible_social_context(db, run_id, question_sha256, prompt_id, visible_json)`按固定schema选择贴吧，每次重读配置workspace内研究数据库，核验完整本轮绑定和已选`tieba`平台。工具不写研究数据库，也不占HTTP journal；仅解析传入文字，`new_transport_attempts:0`。此契约用于调用者主动提供的正常可见文本，不接受URL抓取、文件路径、cookie、浏览器资料或原始网络响应。传入dict或不超过2MB的UTF-8 JSON字符串；最多100个comment行，单正文最多200000字符。结构文件为 [Tieba JSON schema](tieba-visible-input-schema.json)；跨字段关系由[纯parser](../scripts/adapters/baidu/research_visible_tieba.py)检查。MCP交入原始JSON字符串，重复key会拒绝；直接传dict时调用方不能恢复已被上游丢弃的重复key。

| 层级 | 字段 | 含义／校验 |
| --- | --- | --- |
| 顶层 | `schema` | 仅两个明确schema常量；不依内容猜平台 |
| 顶层 | `source_url`、`thread_id` | 必须同一数字字符串ID；只接受HTTPS `tieba.baidu.com/p/<ID>`，可规范化一个尾斜杠，无userinfo、port、query、fragment、控制字符或额外路径 |
| 顶层 | `observed_date` | 所供观察日期或null；不变成发布时间 |
| 顶层 | `forum_name` | 可见吧名或null，不代表作者阵营 |
| `post` | `author_name`、`title`、`body` | 分别保存显示作者、标题和正文；前两者可未知，正文须字符串，可为空 |
| `post` | `published_display`、`search_published_display` | 两种显示值原样保留，不互补时间 |
| `post` | `unread_image_observed` | 明确观察bool或null；不读图 |
| `comments[]` | `locator` | `comment_dom[0]`等本capture局部定位，唯一；不是服务器comment ID |
| `comments[]` | `author_name` | 所见显示名或null，不伪造profile URL／UID |
| `comments[]` | `rendered_body` | 完整所供渲染文字，不在源字段上修改 |
| `comments[]` | `is_nested_UI_item` | 必须是bool，表示GUI嵌套 |
| `comments[]` | `displayed_under_locator` | 可见所在组的局部root定位或null；root不可再指向组；若目标在子集中，须确为root且楼层标签不冲突 |
| `comments[]` | `observed_UI_floor_label` | `第3楼`等GUI标签或null；同一capture root标签不能重复，不作为服务器身份 |
| `comments[]` | `visible_reply_to_label` | 所见回复对象标签或null；有标签时必须匹配正文起始的“回复 标签 :”或全角冒号；仅去这一显式前缀，不解析后续正文 |
| `comments[]` | `body_image_elements`、`body_image_alts` | 0–100整数及等长字符串数组，空字符串保留；不作为读图或正文证据 |
| `comments[]` | `body_fnv1a64_from_CUA`、`author_fnv1a64_from_CUA` | 可选16位小写hex；如提供则核对所供UTF-8文本，哈希冲突拒绝。字段名不认证实际CUA、作者或网页 |
| `coverage` | 搜索／原帖总数、初始／展开DOM数 | 各自保留；原件不一致的258和254可同时存在 |
| `coverage` | 本capture行、文字、图片、分组计数 | 若声明，必须与给出的行及显式前缀提取结果一致 |
| `coverage` | `expand_control_label` | 只保留显示标签；不从标签数建立新增、全量或服务器树 |

如额外提供帖子或评论所属的 `url/source_url/post_url/thread_url`、`thread_id/source_thread_id`，必须仍与顶层thread一致。可见导出不支持补入服务器comment／parent ID、profile ID／URL或绝对发布时间；非null会拒绝。`media_read`、完整性和父关系验证不得声明true。

每条输出至少保留：

```text
rendered_body                所供原始渲染文字
prose / text                仅删除明确匹配的起始回复前缀，或无标签时完整保留
removed_reply_prefix        实际去掉的完整前缀；未去则null
reply_prefix_span           原字符串字符范围[start,end)，未去则null
body_visible                prose有非空白、非格式字符
rendered_body_visible       原始文字有非空白、非格式字符
reply_target_only           只有明确匹配前缀、无prose
reply_target_only_with_unread_image
image_only                  无渲染文字、有图片元素
visible_reply_to_label      原标签，身份不解析
displayed_under_locator     原GUI组，服务器父关系不认证
body_image_elements / body_image_alts
```

`visible_text_comment_bodies`使用prose可见性计数；不把前缀、控件、alt或未读图片补成实质文字。这里的“实质”仅指去掉明确UI前缀后有正文，不表示论证有效、情绪温和、立场明确或事实已核。

没有显式标签的“回复 A :”不会被自动剥离：它可能是自然文字，也可能是未导出结构，契约没有证据去猜。若标签与开头不符，整个输入作为字段矛盾拒绝，不返回经猜测改写的正文。

空白、零宽字符不算正文；已知单独GUI控制文字及其格式字符伪装会被拒绝。保留正常句中的“回复”语词。正文、作者、标签、alt等返回字段中出现带秘密、签名或票据参数的URL，或含userinfo的URL，拒绝且不回显原始值。

输出永远不认证浏览器观察、公开作者真实身份、服务器树或完整性。不做图像语义、OCR、链接访问、投票统计、市场论断或角色立场判断。有效metadata／空范围不等于读取到正文；MCP外层应按body可见性判断实际文本能力。

实际普通浏览器样本另有原始获取证据：1帖主文、17个渲染评论行，2个GUI根和15个嵌套行；16行含原始文字，15行有去显式前缀后的正文，1行仅前缀加未读图、1行纯图。搜索258与原帖254报数不互换；初始5行点击“展开16条”后为17行，不推断新增16或全部评论。投票人数与海外市场解释只作作者说法。原始正文、评论、fixture与SDK回执保存在研究workspace，不随skill分发。来源取得与本地解析回放分开，不增加平台搜索/API能力或当前聊天原生工具加载认证。
