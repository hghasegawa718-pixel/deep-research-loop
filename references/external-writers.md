# 外部全文写作与实际可用路线

用户选择通义以外的作者时，沿用同一套资料、论证与首稿验收合同，切换为实际选定的官方服务。记录服务、模型、完整输入、公开首稿和终止状态；研究者或同模型代理继续做资料和审查工作。没有用户新指示时保留原有作者选择；未指定时仍默认通义千问（Qwen）。本页随插件 1.2.32 更新，不改变每次调用实际打开工作台、每轮提供入口的要求。

`research_runtime.py init --writer-provider ...` 在长篇检索前进行本地 writer-preflight；它只检查配置存在性，不把 HTTP 成功、网页可打开或密钥存在当作写作可用。通道缺失时必须让用户选择配置、接受会话内自写回退或生成独立审阅包。回退授权写入台账且必须来自当前用户；其他模型或研究者不能代替用户批准。没有外部回稿时，首稿状态保持待外部写作，不用会话内文本冒充已完成的指定作者环节。

## 官方 API 适配器

`scripts/research_external_writer.py` 当前仅实现三条明确的型号映射：

| provider | 模型 | 环境变量 |
| --- | --- | --- |
| gemini | gemini-3.8-flash | GEMINI_API_KEY |
| openrouter | baidu/ernie-5.5-flash-preview:free | OPENROUTER_API_KEY |
| groq | openai/gpt-oss-120b | GROQ_API_KEY |

选用前核实当前官方目录、账号权限、免费政策和限制。这张表描述适配器支持范围；实际访问和写作能力另做测试。新增型号需要明确实现并核验，不能直接猜一个名称或地址。

单次文章调用的基本配置只有所选密钥、官方基础 URL 和精确上游模型 ID，当前适配器已固定这些映射。OpenRouter 基础 URL 为 `https://openrouter.ai/api/v1`，Groq 为 `https://api.groq.com/openai/v1`；`open_router/`、`groq/` 是 FCC 的路由前缀，不属于发给官方 API 的模型 ID。[FCC 对应版本的说明](https://github.com/Alishahryar1/free-claude-code/blob/56621010ada15b633d76ab19178764bb3e81bcc5/README.md#choose-a-provider)展示了这种配置；单篇文章无需安装整套 FCC。这里仍保留零自动重试、固定模型和原尝试记录，不能把 FCC 的自动回退当成同一次首稿。

先准备完整 UTF-8 输入，规划一次请求：

```text
python scripts/research_external_writer.py --prompt writer/prompt.txt --output-dir writer/first --provider openrouter --model baidu/ernie-5.5-flash-preview:free --max-output-tokens 32768
```

确认实际模型、预算、资料和账户授权后，用同一参数加 `--send`。32768是本次资料包的成功恢复设置示例，各题仍须核对输入、正文和推理占用，不作为通用下限。只读取所选服务的密钥，不放入输入、命令参数、截图或交付包。Windows已保存到User环境而当前宿主尚未更新时，可用随附的 `research_external_writer_configured.py --check-config --provider ...` 只检查配置；实际发送时使用同样的适配器参数及 `--send`，它只载入指定变量。此适配器选定 `GEMINI_API_KEY`，不会改读 `GOOGLE_API_KEY` 或枚举其他凭据。

默认只规划，无自动重试、改模型、续写或付费回退。每个目录对应一次尝试；超时和中断后先核对原尝试。明确改变预算或方案时另存新目录，并保留首次回执。OpenRouter固定使用列出的 `:free` 型号及零价格路由过滤；账户实际计费和免费上限仍以服务为准。

## Gemini：正常入口与分层验收

AI Studio重定向到可用地区或资格说明页时，记录所见页面；这不能单独证明API密钥不存在或用户不符合年龄要求。正常替代入口是 [Google Cloud Console凭据页](https://console.cloud.google.com/apis/credentials)：选择实际项目，核对已有密钥、API限制和服务状态。创建或变更密钥仍须在用户授权范围内，按[官方密钥说明](https://aistudio.google.com/docs/api-key#cloud-console)操作；新建Gemini密钥涉及服务账号绑定，不能把普通不受限Cloud密钥当作当然可用。已有受限密钥可先保留并核对，不能因Studio页面受限就擅自重建账号、项目或密钥。

密钥作为不透明秘密处理：当前官方支持标准密钥和authorization/auth key，不要求 `AIza` 前缀，也不按旧长度、前缀或外观判定真假。配置检查只报告所选变量是否存在及来源，不回显值；真正有效性仍取决于服务回执。

按三个独立结果登记：本地 `configured` 仅说明选定变量可读取；官方 `models` 返回200只说明目录请求成功；实际 `generateContent` 的状态、正常结束与公开正文须另记。三者都不等于免费资格、额度充足或写作质量通过。

2026-11-12这次观察：用户说明人在日本；年龄页没有可执行操作，未据此判定年龄认证状态。Cloud Console已有受限密钥已配置，所选项目未关联结算账号；`models` 为200，实际生成先为400，之后两次为503 `UNAVAILABLE`，没有文章。未关联结算账号是项目状态，不能据此断定该400或503由计费、地区、年龄或验证引起，也不能据此承诺启用计费会解决问题。

不改变网络出口、代理、TLS、账号地区或身份以绕过限制，不购买服务或启用计费来试错。官方入口仍不可用时保存明确的未完成项，沿用用户选择；切换作者须有用户指示。

Gemini 3.8 请求按[官方参数排查表](https://aistudio.google.com/docs/troubleshooting#check-api)省略不支持的 `candidateCount`，由接口默认单候选；这只修正下一次请求形状，不解释或改写此前的 400、503 或未知结果。

## HTTP诊断与下一次尝试

1.2.25的 `http_error_diagnostics` 最多在内存检查64 KiB错误正文，只留下预定义类别、Google状态、允许的ErrorInfo原因和布尔标记。原始错误、message、metadata、字段路径、响应头和凭据值不保存。四个 `mentions_*` 字段仅指已识别的 `candidateCount`、`thinkingConfig`、`includeThoughts`、`maxOutputTokens` 名称出现；`unsupported_field_marker` 和 `leaked_key_marker` 也仅是固定短语出现的记录。标记不是独立确定的根因；缺少标记不排除相应问题，`unclassified_http_error` 不代表错误正文为空。

1.2.26 新增的 `transport_error_category` 只在后续异常发生时按已知异常类型或允许的系统错误码留下静态类别，不保存异常文本、原因字符串或请求内容，也不改变发送、重试或网络设置。类别不证明具体网络阶段或根因；历史 D026 没有保留可恢复的异常细节，不能回填分类或宣称已恢复。

400等请求错误先核对当前官方接口、参数和已保存请求；401/403先核对已选凭据与实际权限，不能原样盲重试。429先看限额与允许等待范围。需要修改时记下具体依据，以新目录记录新参数或新的获准状态，保留原失败；不把诊断提示自动转换成删字段、换模型、换密钥或付费动作。

503 `UNAVAILABLE` 可按[官方重试建议](https://aistudio.google.com/docs/troubleshooting#retry-strategy)考虑有间隔的有限重试。发送前记录本次允许的最大次数、间隔和停止条件；等待后每次使用新的尝试目录，保留首次失败和真实回执。两个适配器都不自动重试，超时或未知执行结果不能直接重放。达到既定上限或再次失败就停止并报告；本次两次503已保留，不宣称恢复成功。

## 可选：Groq官方SDK路线

用户本轮选定Groq且需要单独核验SDK入口时，可用 `scripts/research_groq_sdk_writer.py`。它固定 `groq==1.7.0`、`httpx==0.28.1` 和 `openai/gpt-oss-120b`；SDK `max_retries=0`、HTTP传输 `retries=0`、`follow_redirects=false`，只允许一次受检查的官方POST。它不改代理或TLS，使用正常证书验证和当前代理选择；900秒是每次HTTP操作/套接字的超时，不是总时长保证。

```text
uv run --no-project --with groq==1.7.0 --with httpx==0.28.1 python scripts/research_groq_sdk_writer.py --prompt writer/prompt.txt --output-dir writer/groq-sdk-first --model openai/gpt-oss-120b --max-output-tokens 32768 --prompt-sha256 实际promptSHA256
```

默认只规划；确认完整输入、实际SHA256、预算和授权后，使用同一参数加 `--send`。`--send` 显式向SDK传入所选 `GROQ_API_KEY`；进程环境优先，缺少时只经同目录的 `research_external_writer_configured.py` 读取该变量。此读取器又依赖同目录的 `research_external_writer.py`，三个文件应一起保留，不依赖用户主目录的固定安装位置。不要把密钥放入参数或用于文件名。已有尝试、失败或中断锁不重放；SDK路线是另一次明确记录的尝试，不覆盖原HTTP失败。

早先原SDK脚本（SHA256 `10d7a42f464b56b2c28a8391d36ecce97c4870803bffd09d392ce246d827ab93`）确实取得过200公开回稿。随附可搬移脚本（SHA256 `1ef15d2d56e16e290c9f85ed6c88db8b460a53a1a9c26e2c74ee2f26b51c8961`）只通过离线边界验证，不能继承前者的在线来源证明。SDK成功没有解释原403的根因，也不证明文章质量提高。保留首轮公开正文及首次失败，访问、参数接受、正文完整性、事实与文笔分别验收。

## 给公开正文留下预算

`reasoning.exclude=true` 仅隐藏返回的推理字段，推理仍可能占用总输出上限。调用前核实所选型号的 `reasoning.mandatory`、`supported_efforts` 及是否支持单独推理预算；强制high的型号不能发送关闭或low设置。正文、引用和推理需要共同留在实际可用的总上限内。

一次实测中，8192上限耗尽且无公开正文；保持完整资料不变，提高到32768后得到3653汉字正文。服务分别报告推理8193/总输出8192和推理11688/总输出14746；第一组报告计数存在不一致，保留原数。该例证明这份输入的参数恢复有效，文章质量仍单独验收。

适配器的 `budget_diagnostics` 根据公开用量提示可能的预算耗尽，不读取隐藏推理，不把计数相减当成精确正文token数，也不自行增加预算。HTTP成功、正常停止、篇幅、事实支持和文章质量分别登记。没有文章的访问拒绝不填写作分数。

## 首稿材料与审读

沿用[首轮完整写作交接](chinese-writing-first-pass.md)。资料驱动写作优先将观察、适用条件和编辑检查分开组包：来源只讲“用户设为55%”，作者再说明它是个人设定；“不是统一目标”放在范围或编辑检查，不能变成用户原话。一般写作检查不进入案例正文。

回稿重点复读比较表、开头和实际情景中的条件。机制部分保留了条件，情景段也可能把它丢掉；有室内湿源，不能单独推出室外进气更湿。审查新增的必要条件、普遍排除和保证性建议，而非只查引用编号。首稿含“可以教读者”“这两段材料要并置”等编辑残留时，保留原件，将资料与指令混杂作为下一题的交接缺陷修正，不用同题反复修稿抬高首轮成绩。

把实际公开正文登记到工作台，并附原稿链接。单题一次请求只支持案例观察；只有一条路线有正文时，给该稿绝对标准评审，等待其他路线可用后补比较。

官方依据：[OpenRouter推理控制](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens)、[模型目录](https://openrouter.ai/docs/api/api-reference/models/get-models)、[Groq接口](https://console.groq.com/docs/api-reference)与[官方SDK](https://console.groq.com/docs/libraries)、[Gemini密钥](https://aistudio.google.com/docs/api-key)、[生成接口](https://ai.google.dev/api/generate-content)与[错误处理](https://aistudio.google.com/docs/troubleshooting)。
