# 社区平台：搜索、MCP 与轻量读取

核查日期：2026-11-05。先按[社区来源合同](community-sources.md)取得本轮四选一真实回答，沿用当前 `run_id/question_sha256/prompt_id` 和已选平台；改关键词、换接口不重复询问，也不扩大同意范围。待回答或未选的平台不访问。

2026-11-05新增本地只读内容 MCP，已用官方 SDK 客户端完成真实握手、基础六项工具列举与 B站简介/评论线上调用；后续扩展到十项工具，可见导出与字幕解析使用真实既有材料通过 SDK 协议回放。六站通用可见入口按固定schema选择平台，另有YouTube与Tumblr可见入口；这些解析调用没有新增平台HTTP。当前聊天是否已经加载它，以当次工具目录为准。下面的第三方项目仍是接入候选，未安装、未连接；API 文档搜索、广告报表与账号管理不能算公开内容搜索。12 平台逐项能力、原始链接、授权条件和已观察限制见 [social-routes.json](../assets/social-routes.json)，该目录不授予权限。窄接口成功只覆盖所测对象，不证明整站、MCP、评论或字幕可用。

## Agent Reach 补充入口

可选的 [Agent Reach 渠道](agent-reach.md) 提供统一只读 CLI，适合补关键词搜索、帖子文字或视频字幕。使用前读取本机安装版本的 Skill 和 `channels`；平台、动作、后端与取得的内容分别登记。它与已连接的 MCP、宿主搜索和可见内容解析器共同使用。

## 每轮选路与验收

1. 查当次工具清单；已有内容连接器优先，现场保存真实 `tools/list` 名称与 schema，再只映射需要的读取。项目 README、源码注册和当前可调用工具分别核对；握手或 HTTP 200 不算取数成功。无连接时先用宿主发现能力查具体平台，凭据通过正常 host 连接管理，不让用户把 secret 贴到聊天，也不搜本机认证文件或复制会话。
2. 当前选中平台**必须逐站实际搜索**；**分平台调用**，该平台内可放少量别名。先一个主要词，再按结果补本地化名称、社群标签或其他语言词。已发现接口、已生成计划、新闻已足够和该站可能低价值都不替代实际调用。混合平台的一次返回不能充当各平台均已覆盖；不因索引偏置机械重试所有词。明确受限时保留真实尝试与状态，未搜仍标未搜。
3. 跟进少量相关原帖、视频 ID 或讨论串，验实际字段和文本。标题/作者是元数据；简介不是字幕；搜索片段不是原帖；评论第一页不是全部讨论。保留作者、日期、规范链接、正文类型、分页/回复缺口及来源家族。
4. API/MCP 还须检查 `isError`、JSON 错误对象、普通文本中的错误及预期内容对象。HTTP 方法不决定读写：TikTok 指定的 Research 查询 POST 是读取，只允许该端点，不能开放任意 POST。混合服务器的发布、删改、私信和通用请求工具不纳入读取映射。
5. 调用、分页与 HTTP 小助手读取都计入本轮预算。直接 MCP/HTTP 回执独立保存，不能伪装为 runtime 的结构化 web 派发，也不能声称执行器拦截了外部工具、任意浏览器或所有重定向。

本轮最初把十二个站点分三批检索，返回受 B站和 Reddit 等站点主导；后续六个平台各一次、每次两个别名，YouTube、小红书、Tumblr、Instagram、Facebook 返回 `empty`，TikTok 报 robots 且混入商店结果。它们是具体查询的观察，不是“没有讨论”。TikTok 查询可排除 `shop.tiktok.com`、`ads.tiktok.com`，仍要检查实际 URL 和内容类型，不能用商品页证明玩家发言。

## 12 平台路线分级

“窄读取实测”包括本轮分支直接HTTPS小测和小助手集成小测；两者记录分开，成功范围限于对应返回。候选源码/文档已核查不等于已执行；具体约束和 primary 链接保存在机器目录。

| 平台 | 优先路线与真实边界 | 本轮覆盖/接入条件 |
| --- | --- | --- |
| 抖音 | 正常登录后站内关键词→目标模态caption/选取评论→本地可见解析；官方API另验 | 本轮搜索9个视频候选，跟进1个模态，读取caption和6条有归属AX文字；滚动见18DOM行未完整导出18正文。规范video URL由已观察模态ID构造，不声称另开过该URL；媒体/字幕/服务器父关系未知。分享GET旧302保留；`query_ideas`只搜本地库 |
| 小红书 | 正常用户登录后站内关键词→笔记→评论，少量 DOM 文本交给本地解析器 | 本轮实际20个搜索结果、1篇原笔记、滚动后20个评论节点，其中17个文字body；3个空节点原样保留。界面结束标记已见，服务器全量未知；没有导出会话 |
| 贴吧 | 正常登录后站内关键词→原帖→展开可见评论；本地通用MCP解析导出；专用第三方MCP另审 | 本轮站内搜索4候选，跟进1帖主文与17个渲染行：2个GUI楼层根、15个嵌套行；16行有渲染文字，去显式回复前缀后15行正文，另1行仅回复对象加未读图、1行纯未读图。搜索258与原帖254报数分开；从初始5行点击“展开16条”后共17行，不据标签推新增16或全量。旧匿名搜索403保留为历史观察；API、图片和服务器父关系未知 |
| 哔哩哔哩（B站） | 正常公开文字动态用宿主轻量页读取主文，普通浏览器读选定评论；本地 MCP/轻量 HTTPS 另读 BV 简介、分P、热评及内嵌回复 | 匿名站内“敖尹”搜索曾得30视频卡片；后续host关键词发现1篇opus原帖，轻量页与正常guest浏览器读到787字主文，浏览器另读6条文字评论（2个GUI根、4个嵌套）。5234报数、“登录后查看5000+条”和“没有更多评论”不证明全量，两处展开按钮未点。API搜索旧412及BV的3顶评/6内嵌保留；另一视频第2页异常停止，视频/字幕正文仍未读 |
| 微博 | 官方正常授权 CLI优先；用户正常登录后可用宿主轻量DOM读取原帖/评论 | 本轮登录已核实，敖尹关键词首屏19个原帖候选，跟进1篇原帖和8条评论；7条完整文字，1条仅提及及未读图片。UI按热度，共33条，实际只读局部；官方API未连接 |
| X | 官方内容 MCP/API优先；正常登录站内关键词、长帖和对话可见内容由本地解析器处理 | 本轮正常Valko搜索Latest实得9根卡，再选Top跟进官方原帖4577字符；21条对话DOM行中20有文字、1仅图，合计22条目。提供的22个datetime均保留但非独立时间认证；3条仍截断，父关系与全量未知。oEmbed只覆盖已知短帖；`docs.x.com/mcp`查开发文档 |
| YouTube | 官方 Data API优先；正常搜索、介绍、评论和公开“内容转文字”可由宿主读取 | 本轮实际站内搜索、作者介绍/章节和可见评论；公开自动字幕已由宿主导出，按视频ID与时间戳解析。官方 captions.download 的编辑权限要求只适用于该API，不外推为公开字幕不可读 |
| TikTok | 获批 Research API/有授权的内容MCP优先；访客正常页面作为可见读取后备 | 本轮实际站内关键词得到12卡片，读取两篇文案、18个顶层评论块与2个展开回复；16个顶层有文字，2个媒体块未做OCR。一帖按钮10与drawer5不一致，保留差异；视频未观看/转写 |
| Tumblr | 正常 guest 站内关键词→原作/转发→可见文字评论；本地 MCP 解析导出；公开博客 RSS 与获准 API 分开 | 本轮 guest 搜索 Valko 实得14根 article 卡，跟进原作及已知转发，两不同原作家族共21条文字评论（14+7）。转发页共享原作 notes，不证明评论直接回应转发附言；GUI分组不认证 server parent，全量未知。RSS不含notes；API key仅在另需API检索/notes分页时选用，不是当前可见正文读取阻塞 |
| Instagram | 授权专业账号媒体/评论；FB Login 的 Business Discovery/标签；获批 Content Library | 未实测；不是任意个人账号全文搜索。候选注册源码未审、含写工具，官方主站文档 429，权限仍需复核 |
| Facebook | 授权 Page 帖子/评论；获批 Content Library 扩展公共研究检索 | 候选实现只取当前页，`get_number_of_comments` 只数当前页；没有通用搜索工具，不含任意个人动态/私密群组 |
| Reddit | 宿主搜索→普通原帖→可见评论轻量解析；完整树另需适用用途获批 API/OAuth | 本轮读到敖尹原帖与7条可见评论、评论链接；Best排序及More replies保留，层级未知。匿名JSON旧403停止；第三方候选无评论实现，不与本地解析器混同 |

较广的 Facebook/Instagram 公共内容研究应另看 [Meta Content Library/API](https://about.fb.com/news/2023/11/new-tools-to-support-independent-research/)、[ICPSR/SOMAR](https://www.icpsr.umich.edu/sites/somar/meta-content-library)和 [Meta 2026 原始提交](https://disinfocode.eu/reports/meta/9/text)：需要资格/项目审批与安全研究环境，不是匿名轻量 REST、Page 工具或 Marketing API。本轮没有获批 SDK/schema，不编造可运行调用。Reddit 同样分清[开发者访问](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data)与 [RFR](https://support.reddithelp.com/hc/en-us/articles/49381918834964-Reddit-for-Researchers-Program)；只读 PRAW/MCP 不自动赋予研究许可。

## 本地规划与窄 HTTP 小助手

`scripts/runtime/research_social_search.py` 读取现有 runtime 数据库，每次核验本轮绑定、真实同意和访问状态。`plan` 只输出 `planned_not_executed` 动作，不联网、不派发。词表是平台 ID 到有序字符串数组的 JSON，例如 `{"bilibili":["主题名","英文别名","社群标签"],"x":["English name","local alias"]}`；只放本轮有价值的词。

```powershell
python -X utf8 scripts/runtime/research_social_search.py --db <本轮数据库> --run-id <run_id> --question-sha256 <question_sha256> --prompt-id <prompt_id> plan --terms <平台词表.json> --stage discovery --focus "<问题焦点>"
python -X utf8 scripts/runtime/research_social_search.py --db <本轮数据库> --run-id <run_id> --question-sha256 <question_sha256> --prompt-id <prompt_id> plan --terms <平台词表.json> --stage expand --focus "<问题焦点>"
python -X utf8 scripts/runtime/research_social_search.py --db <本轮数据库> --run-id <run_id> --question-sha256 <question_sha256> --prompt-id <prompt_id> read-public --url <已知公开规范链接>
```

候选URL可先保存为 `[{"title":"标题","url":"公开链接"}]`，用 `filter-results --platform <平台ID> --input <候选.json>` 检查域名、页面类型、追踪参数和重复项。它把商品/广告、账号/热点/搜索页和内容链接分开；B站规范HTTPS根域或www的`/opus/<正整数ID>`（可带尾斜杠，无query/fragment）独立标为`text_dynamic_permalink`，`read_route:host_public_text_or_normal_browser`且`public_reader:null`，交宿主公开文字页读取，不送BV元数据API；`needs_original_read` 仍是待读链接，不表示已读正文，也不判断观点真实性或主题相关性。筛选复用上面相同的数据库及三项绑定参数。 本轮把真实发现链接送入筛选后，13条TikTok商品/广告被排除，另1条标为重复；贴吧热点仍要求跟进具体帖子，X账号/趋势页也未算作原帖。

初期宿主页面读取器取得抖音一条视频的目标说明文字（与后面的推荐视频分开），以及Reddit一个公开主帖和部分可见评论；当时微博原帖读取为cache miss，贴吧热点读取不可达。后续正常UI已读微博原帖/评论、抖音caption/选取评论及贴吧主文/展开评论，当前范围见上表。初期读取器结果与后续UI观察分别保留，平台API状态、评论完整性和视频语义另行验收。

`discovery` 取每站第一个词，`expand` 取其后最多两个别名；检查前轮结果后再决定是否执行计划动作，并交给实际 runtime/web 适配器保存真实返回。`read-public` 只允许 B站 BV 元数据、YouTube oEmbed、X oEmbed 三个无认证固定 HTTPS API；它不是搜索器、通用下载器或字幕工具，不发 Cookie、不自动跟随重定向或重试。

`read-public` 输出 `social-public-read-v1`，独立于 runtime web dispatch 回执，也不自动完成 runtime 预算记账、证据审查或文章引用。窄接口分支与小助手集成分别保存记录，本轮三种小助手读取已取得对应的元数据或嵌入文字。成功亦须按输出 `evidence_level` 使用，不能把元数据升级为观看或正文完整读取。


## 覆盖回执与本地检查

`research_social_search.py plan` 继续只负责规划，不获得“已搜”信用。每次真正的关键词调用、原帖或评论读取，保留实际工具名、提交参数、执行/返回时间、排序、返回文件与 SHA256；可选 `runtime_action_id` 会额外核验已派发终态 action 的回执哈希。浏览器检索保留实际导航/提交搜索的参数与随后观察，不用单独快照或本地解析调用冒充平台搜索。来源获取与解析回放分开，记录器无法认证工具来源，研究者须对应现场真实调用。

`community-coverage.json` 用 `research-community-coverage-v1`，顶层包含当前 `run_id/question_sha256/prompt_id`、`platforms` 数组。每站含 `platform`、`disposition`（`read_sample | no_related_results | partial`）、`limitations` 字符串数组、`observations`；无相关结果另有 `reason`。当前未选平台的历史行保留但不纳入必需覆盖，旧 prompt 的整份文件不能充当新 prompt 的覆盖。

每条 observation 字段如下。实际返回文件放在覆盖文件所在目录或其子目录，不放密码、会话材料和私有内容；拒绝/挑战仅保留最小状态、时间、长度和哈希，不复制挑战正文。

```json
{
  "id": "x-search-01",
  "operation": "search",
  "tool": "web.run",
  "arguments": {"search_query": [{"q": "site:x.com 主题关键词"}]},
  "keywords": ["主题关键词"],
  "executed_at": "2026-11-14T08:00:00Z",
  "observed_at": "2026-11-14T08:00:02Z",
  "retrieval_order": "相关性；工具未公开个性化情况",
  "return_artifact": {"path": "raw/x-search-01.json", "sha256": "实际返回字节的sha256"},
  "return_excerpt": "实际返回中可定位的文字或状态",
  "outcome": "results",
  "evidence_level": "search_results",
  "returned_count": 1,
  "results": [{"url": "https://x.com/example/status/123", "relevance": "relevant", "reason": "实际核对的相关性理由"}],
  "summary": "此次实际返回与限制，不能照抄本例冒充调用"
}
```

- `search` 必须有实际关键词和提交的 `search_query/query/q/keyword`，通过 site 筛选、平台参数或专用平台工具逐站定位；结果按 `results` 保存候选 URL、`relevant | irrelevant | unknown` 与理由，`returned_count` 为该回执中记录的返回候选数。空结果用 `outcome: empty`、空数组和实际空返回的定位；相关性未核对则保留 `unknown`，不可声称无相关结果。
- `original` 有 `source_url`，成功时 `outcome: read`、`evidence_level: original_text | caption | video_transcript`、`items_read_count`、实际返回中可定位的 `excerpts` 数组和 `read_scope`。视频简介、oEmbed 元数据等只记 `metadata_only`，不给原文阅读信用。字幕/caption 不等于已观看全部视频。
- `comments` 有所属原帖的同一 `source_url`；实际文字用 `evidence_level: comments`、`outcome: read`，条数与 `excerpts` 相符；实际看到无评论/关闭评论的范围用 `outcome: empty`、0、空数组。`read_scope` 写排序、首屏/分页/展开、缺图与未读范围；仅同一已读原帖所属评论计作配套读取。
- 真正受限的 search/original/comments 或登录前的 `access`，`outcome` 用 `login_required | captcha | robots | access_denied | safety_restricted | rate_limited | unavailable | network_error`；保留最小真实返回与摘要，`access` 另有 `source_url`。没有搜索返回仍列 `partial`，不据限制写成无相关结果。单独接口缺失说明、计划和人工宣称受限不是实际返回。

一次实际关键词空结果，不抹掉从其他线索直接打开的已知原帖或可读评论。检查器分别输出 `query_no_related_results` 与 `known_readable_source_urls`；后者只表示有实际来源观察，不自动认证其主题相关性。已有原帖元数据、原文或可读评论时，平台不被强迫为 `no_related_results`：正文/评论还有缺口则为 `partial`；样本已读仍可用明确的 `limitations` 保持 `partial`。原帖图片的alt或标题不能升级为正文，直接open不能倒填成搜索命中，有限空查询不能外推全平台不存在讨论。

宿主原回执的 `raw/raw_return` 若为序列化JSON对象或数组，继续核对其中显式的metadata或未执行计划标记，不能靠外层重标为正文或搜索结果。普通文本不猜类型；真实 `public_embed_text` 的文字样本仍按实际范围保留。

空query也不能抹掉已知来源的真实受限观察。`known_observed_source_urls` 与 `known_readable_source_urls`分开：前者还可包含 `original/access/comments`受限回执中，与完整原调用绑定、并可在原调用URL字段或实际返回中定位的 `source_url`；不从摘要、人工已知URL清单或另一个帖子的错误推断。后者只保留实际可读来源观察。已知来源受限时可保持 `partial`，受限观察本身不增加正文/评论阅读信用，不把查询为空写成该来源不存在或全平台无相关内容。

混合查询遇明确限制后，不为格式补齐而重复受限请求。可选窄记录 `operation: mixed_search_restricted` **目前仅支持已观察的 `web.run` robots原始返回格式**：`outcome: robots`、`evidence_level: none`，保存完整原 `arguments`、实际关键词与原始回执。完整参数必须与回执封套的 `arguments/params` 或同一已派发runtime action的payload精确相同，原始调用确实含多个平台且能定位本平台那项关键词。检查器只从返回字段 `raw/raw_return` 或原始返回字符串列表解析**开头**的 `Blocked by robots.txt` 与下一行明确域名清单；不能把请求参数中的域名、其他平台限制、帖子引用的错误文字或人工摘要当本平台限制。该记录只给 `search_attempted: true`、`mixed_restricted_attempt: true`，保持 `search_returned: false`、无原文/评论信用及 `partial`；同一完整回执可据其明确域名分别记录受限平台，不拆造查询或结果。

其他错误格式、缺少原参数绑定、只有混合结果、原帖403或视频节流均不自动证明关键词查询受限，继续保留外部附录和实际缺口，不扩大这个窄入口。研究者仍须核对该封套确实来自当次真实宿主调用；本地哈希不能认证工具来源或语义。选中必须实际检索、未选/撤回不列必需的规则不变。

检查器只读数据库与指定本地返回，不联网、不改授权、不登录，不设任意来源数量门槛。成功搜索后有相关结果而原帖/评论未读，或登录、访问、预算等留下实际缺口，平台应为 `partial` 并写 `limitations`；实际检索所有返回候选均无相关项时可为 `no_related_results`，不可推广为平台不存在讨论。`read_sample` 也只表示已查的原帖和评论样本，完整性、同源搬运与结论强度另行审查。

## 本地内容 MCP：安装后先做内容验收

`scripts/adapters/misc/research_social_mcp.py` 使用官方 `mcp==1.26.0` SDK；标准库小助手仍可独立使用，启用 MCP 时再在隔离环境安装 `scripts/social-mcp-requirements.txt`。启动参数为 `--workspace <允许的研究目录> --receipts <独立回执目录> --max-http <每绑定HTTP上限>`，通过 STDIO 连接。客户端工具是否实际加载，以现场 `tools/list` 为准；注册配置与成功取数分别验收。

每项工具传本轮 `db/run_id/question_sha256/prompt_id`。数据库必须位于配置的研究目录，每次调用包括缓存读取都重查真实同意；原数据库只读。工具白名单：

| 工具 | 实际用途 |
| --- | --- |
| `plan_platform_search` | 返回一个平台的宿主搜索动作，交给真实搜索工具执行；本身不联网检索 |
| `read_bilibili_video` | 读取已知BV的作者、日期、简介与分P，建立本轮BV→aid绑定；不含视频字幕 |
| `read_bilibili_comments` | 使用同绑定已保存的detail回执读热评首屏与内嵌同根回复预览；第2页须有成功前页 |
| `parse_reddit_page` | 解析宿主已返回、带匹配原帖URL和行号的普通页面文本；返回原帖与实际可见评论，不发JSON请求 |
| `parse_tumblr_feed` | 解析已经取得的第一方RSS原件，保留正文、标签、署名转发段和截短标记；不联网 |
| `read_tumblr_feed` | 对已知公开博客取一个RSS窗口；没有notes、全站搜索或归档遍历 |
| `parse_visible_social_context` | 按固定schema解析已取得的X/小红书/TikTok/微博/抖音/贴吧可见JSON；原帖或caption、评论、媒体块与UI分组分别保留，不联网 |
| `parse_youtube_visible_context` | 解析已取得的YouTube作者介绍选段、章节和评论；自动摘要与实际视频正文分别记录，不联网 |
| `parse_tumblr_visible_context` | 解析已取得的Tumblr原作、转发新增文字及可见评论；保留共享notes来源家族与GUI分组，不联网 |
| `parse_youtube_transcript_window` | 核对宿主字幕导出的header/video ID，按起始时间窗口返回少量文字和定位；自动字幕属性保留，不下载或读取任意本机文件 |

HTTP工具先持久预留预算，再发一个正常只读请求。SQLite回执按数据库绝对路径、运行ID、问题hash和询问ID隔离；同请求返回明确标记的缓存，未确认请求阻止换参数重放。拒绝、分页计数/身份异常停止该路线；旧版journal要求新回执目录，保留原记录。HTTP预算是本适配器单独预留/计数，不替代宿主web、外部API或浏览器预算。

B站保存实际 `root_id/parent_id`，内嵌预览属于同一个根评论，可能回复未返回的中间评论。计数小于预览数、重复ID、串视频/串根或分页字段异常均不当成完整读取。Reddit精确过滤Reply等控件，保留有意义正文链接；扁平文本的父子层级保持未知。Tumblr RSS工具只接受规范源博客RSS及同博客item身份，转发引用链接只作未独立核验的归属线索，不自动访问；Tumblr可见内容工具另按[原作、转发与评论契约](tumblr-visible-mcp.md)核对来源身份与共享notes范围。贴吧按[可见主文与评论契约](tieba-visible-mcp.md)保留原始渲染文字、去显式前缀后的正文、显示名与GUI楼层，不能把显示名或回复标签转成服务器身份。

本轮真实线上MCP调用覆盖B站；Reddit普通页、Tumblr RSS，以及普通浏览器取得的Tumblr原作、转发与可见评论，分别以对应原件类型做本地MCP解析验收。来源获取与解析回放分别记录。回放搜索或本地已存语料检索不提供实时平台关键词覆盖。本轮尚无十二站“关键词→原文/视频正文→全部评论”完整覆盖认证。

## 普通可见读取后备

已有正常用户登录、公开页面或宿主字幕导出能力时，优先取少量相关正文，不为取得关键词API而要求用户先建开发项目。轻量MCP/API和普通UI覆盖分别保存；页面登录不会自动赋予API权限。

浏览器动作仍由宿主浏览器工具执行，解析器只处理已经取得的可见导出。字段契约与调用边界见 [可见内容输入](social-visible-formats.md)。搜索卡片是候选，读原帖后才进入证据；图像空块、加载骨架、按钮计数和自动摘要分别保留。UI滚动结束只证明当前界面到尾，不提升为服务器全量。

YouTube播放器“字幕不可用”、官方caption API无编辑权限、公开“内容转文字”是三个不同观察；使用实际可见且获准的路线。自动字幕保留识别错误风险，关键人名、引语和因果说法需另核原文。字幕末条开始时间不等于视频总时长。

B站或YouTube搜索、文案、字幕、MCP与浏览器正文路径有一项受阻而视频本身仍公开可访问时，先用 [视频下载回退](video-download-fallback.md) 的 yt-dlp 路径取得候选和实际媒体。保存 info JSON、字幕、文件哈希和 ffprobe 摘要；只下载相关视频或有界片段，不把播放列表或推荐流当作研究语料。登录、会员、年龄、验证码和地区限制仍按正常接手处理，下载成功也不证明画面或音频内容已经按研究问题审阅。

X、Reddit、小红书、Instagram、Facebook 优先通过已接入的 Agent Reach 只读渠道读取。统一调用入口是 `scripts/access/research_agent_reach.py`，动作和参数由渠道目录实际声明，不自行构造站内私有接口。公开网页结果可提供发现或正文，但不保证完整帖子、评论树和回复；登录墙、验证码、限流和上游故障分别登记。

已知 X、Reddit、YouTube 或 TikTok 规范链接另可用 `scripts/adapters/misc/research_public_metadata.py` 读取有界公共元数据。X 单条 syndication、Reddit/YouTube oEmbed 和 TikTok 地区跳转各自登记；它们不能替代关键词搜索、完整正文、评论树或字幕。

抖音、TikTok、贴吧、微博和 Tumblr 可先用 `scripts/runtime/research_public_browser.py` 的公开可见页读取。该脚本只打开已知公开 URL，等待页面渲染并可做有限滚动；保留可见正文、登录门和验证码状态。TikTok 地区跳转、Baidu/Tumblr 人机验证会明确标记，不能把跳转后的说明页误当作原视频或原帖。Tumblr 另有 `read_tumblr_feed` 的第一方 RSS 读取，优先于 HTML 浏览器回退。

微博可见评论中，正文前可能有空图标或冒号span；先核对实际DOM子节点，避免把首个span的空值当作评论不存在。保留正文、显示时间与UI定位，页面未给评论ID时保持未知。搜索页的“智搜回答”与原帖、转载及评论分开。

## 失败、交接与回退

`empty` 是本次索引无命中；robots 是该工具的抓取排除；HTTP 302 是未跟随重定向，核对目标之前不是已确认登录墙；HTTP 200 可能没有可读正文。工具的 `restricted URL` 未给原站状态时保留原因未知，不改写为原站 403，也不改通道绕过明确安全拒绝。

遇明确登录/验证码/访问拒绝、缺 scope、配额不足或安全拒绝，停止该路径并按[正常交接](community-sources.md#登录与访问受限)记录状态，其余已授权来源继续；429 遵循服务正常节流，不反复空打。拒绝/挑战正文只留状态、时间、长度和哈希。未知跳转和新增域名先核实最终目标，不复制登录材料、换身份/网络或绕验证码。

无可用连接就保留索引发现与少量可读原帖的实际覆盖，必要时给出正常 host 连接方案。评论排序、分页、回复树、字幕类型及缺口单列；无字幕不称已观看，不把不可读写成不存在，也不把样本热度解释成总体立场。
