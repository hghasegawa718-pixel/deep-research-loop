# 比较社群立场与行动

仅在研究问题需要比较平台、语言社群或争议动员时使用。先把比较命题写成一句具体的话，例如“是否应当让该角色作为可攻略男主上线”。“喜欢角色”“反对当前发布方式”“支持延期”“要求永久取消”可以分别编码；不以支持游戏、使用中文或来自某平台代替对这一命题的立场。

## 保留谁在何处说什么

为有用的公开样本登记规范链接、时间、语言、平台、作者公开身份或角色、原文定位和来源家族。发布时间无法确定写 `unknown`，推定年份或时间冲突另作说明。公开网页的整段文本不一定属于同一个作者：

- 作者主页可能混合多篇帖子、被转发正文与作者的短评。找到单帖或明确分开引用者与被引者。
- 评论、相关推荐、自动摘要与帖子正文分别定位。推荐区出现的相反意见不归给原帖作者。
- 原帖、搜索索引、镜像、事后回忆与平台自动生成摘要分层保留。若只能读到索引，准确记录实际取得的范围。
- 同一投诉模板、请愿、公告翻译或同人作品复投多个平台，共用来源家族。平台多不自动增加独立支持。
- 只有明确建立作者身份关联时才归并其时间线；同名、相同头像或“匿名网友”不足以认定同一行动者。

语言、服务地区和阵营是不同字段。发现一种语言中存在相反或条件性主张后，调整抽样和提问；不因少数反例便反向声称各阵营规模相等。社区公开样本适合比较论证和行动方式，其比例通常不代表全体玩家。

## 把动员与后果拆开

一次号召能证明号召文本存在。参与者自称已发邮件、举报、退游，证明的是公开自述；取得可核查的公开输出，才记录观察到的输出。公司回应、机关回复、正式处罚或命令需要各自定位，不能把前一阶段升级为后一阶段。

调查监管时尤其对齐机构、日期、对象、程序与措辞。“媒体评论”“受理或转交投诉”“向记者回复”“约谈”“处罚”“责令删除”分别记载；“可采取”保留为法律或政策解释。先后发生可支持时序，不能独立证明某次动员导致监管行为，或监管行为导致公司取消角色。保留未证实的环节和能区分解释的原件缺口。

## 可选机械核对

`scripts/adapters/misc/research_social_compare.py` 读取研究者已经编码的短样本表，生成可审阅矩阵。它不联网、不自动判读帖子，也不认证作者、样本代表性或监管文件。正常台账仍保留事实和主张之间的语义关系。

```powershell
python -B -X utf8 scripts/adapters/misc/research_social_compare.py check samples.json --output comparison-audit.json --matrix-markdown comparison-matrix.md
```

输出采用新文件名，不覆盖现有原件。`mechanical_pass` 只说明记录格式没有被拒绝；警告与排除项仍需实际审阅。

最小输入示例（明确为虚构）如下。`stance_definitions` 可为题目自定义标签，并保留 `unknown`；`condition` 可记录延期或整改条件。

```json
{
  "question": "虚构测试：不同社群如何讨论展览是否延期？",
  "proposition": "展览应按原计划开幕",
  "sampling": "虚构的两个公开页面，用于测试登记流程；不代表任何现实社群",
  "stance_definitions": {
    "proceed": "按原计划举行",
    "delay": "支持延期",
    "conditional": "附带条件后举行",
    "unknown": "对本命题立场无法确认"
  },
  "samples": [{
    "id": "S01",
    "url": "https://example.org/posts/exhibition",
    "platform": "示例论坛",
    "language": "zh-Hant",
    "public_author_role": "公开发起人",
    "published_at": "2026-08-01",
    "observed_at": "2026-08-03",
    "locator": "帖子正文第2段",
    "voice_scope": "post_body",
    "attribution": "author",
    "content_origin": "original",
    "source_family": "fictional-exhibition-appeal",
    "stance": {"label": "conditional", "condition": "先公开安全检查结果"},
    "action": {
      "stage": "call_to_action",
      "basis": "visible_text",
      "target": "展览主办方",
      "description": "呼吁主办方答复并请读者分享诉求"
    },
    "stated_effect": "尚未取得主办方答复"
  }]
}
```

编码字段：

| 字段 | 可用值或用途 |
| --- | --- |
| `voice_scope` | `post_body / nested_repost / comment / recommendation / aggregation / unknown` |
| `attribution` | `author / quoted_speaker / unassigned`；嵌套转文须分配给被引者 |
| `content_origin` | `original / mirror / index / retrospective / unknown` |
| `action.stage` | `call_to_action / self_report / observed_output / official_response / official_order / none / unknown` |
| `action.basis` | `visible_text / author_report / visible_artifact / attributed_report / official_record / unknown` |
| `actor_id` | 可选，研究者明确建立的公开作者身份 ID；不按显示名自动合并 |
| `stated_effect` | 可选，原作者宣称或研究者实际观察到的后果，保持归属与范围 |

机械规则只拦截明显的登记升级：例如 `official_order` 缺少声明为 `official_record` 的依据时，输出中有效行动阶段保持 `unknown` 并提示复核。即使填了 `official_record`，脚本也没有检查真伪或判断它是否确为处罚。推荐区、未归属声音、未知立场不进入可比较立场矩阵；原始登记仍可在排除项查看。

矩阵同时列样本数与来源家族数，并保留跨格重复家族和同一明确作者的不同时点。它不计算支持率、人数、情绪分数或语言阵营。相同家族可能跨格出现，不能把单格家族数相加当独立证据总数。
