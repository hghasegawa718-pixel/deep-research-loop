# DRL Word 精排版交付规范（3.3.0）

基线来源：`DRL-Word版排版规范建议-v1.md`，主题令牌落盘 `assets/docx-theme.json`，实现 `scripts/tools/research_docx_export.py`。正式最终交付 = Markdown 内容源 + DOCX 精排版；PDF 为可选预览/分页校对。

## 命令

```powershell
python scripts/drl.py export-docx ^
  --task TASK ^
  --article manuscript/drafts/vNNNN/article.md ^
  --state research-state.json ^
  --out deliverables/DRL-短标题-精排版-v1.0.docx ^
  --render auto
```

- `--render auto`：优先 LibreOffice，其次隐藏 Microsoft Word COM 生成 PDF；第一遍写占位目录→PDF→`pypdf` 搜索章节标题真实页码→写回并重建→第二遍PDF。没有渲染器时仍产出 DOCX，但 `toc.status=unverified_no_paginator`，不得伪称真实页码已核。
- `--render none`：快速确定性导出，不产/不核 PDF，目录显示 `—`，`toc.status=unverified_no_paginator`。
- `--toc-pages-json`：已有真实分页映射时复用。
- `--metadata-json` / `--takeaway`：补编辑元数据。也可写 `research-state.json.delivery`：`takeaway`（≤90字一句话结论）、`judgment_layers`（短/中/长期三行 `[时间层,核心判断,置信度]`）、`verdict`。缺失时封面/摘要明确标未提供/未检测，不编造审计通过或统计。
- 输出：主 `.docx`、同名 `.md`（原稿逐字节副本）、`.export.json`、成功分页时 `.pdf` 与 `.toc_pages.json`。原稿/state/result/receipts只读不改。

## 主题与结构

- 颜色：主 `#1F3864`、强调 `#C0504D`、正文 `#222B35`、辅助 `#5A6675`、分隔 `#C9D2E0/#DCE2EC`、浅底 `#F2F5FA/#F4F7FB/#F6F8FC`；标签固定 事实绿/推断琥珀/预测蓝/待验紫/可检灰；改主题只改 JSON。
- 字体：正文 Noto Serif CJK SC 10.5pt、行距1.60、首行缩进2字符、两端对齐、段后5pt；一级章题 Noto Sans CJK SC 16pt 粗体海军蓝，红色下边框，不使用 Word 内置 Heading；封面34/19pt，表头8.8pt白粗，表体8.6pt，注释8.5pt，引用上标7.5pt灰蓝，URL7.8pt灰。
- 页面 A4，左右2.0/上2.2/下2.0cm，内容宽16cm。第一页无页眉页脚；其后页眉右对齐 `DEEP RESEARCH LOOP · 证据驱动研究`+浅分隔线，页脚居中 `标题 · 版本 | PAGE域`。
- 固定顺序：封面（左上红标、主副标题、红分隔线、引语≤2行、2列6行元信息无框表、状态胶囊）→一页读懂（一句话结论重点框、4–6数字卡、时间层三层判断表、五类读法图例+定性置信声明）→目录（中文数字章号、点线、真实页码）→正文→参考文献→可选附录。
- 正文 Markdown 解析：`##/###`→章/节；段落/粗斜体/代码/列表/引用重点框/代码块/表/图；【事实/推断/预测/待验/可检】→8pt粗体前景+浅底色胶囊；其他【结构标签】→深蓝粗体引导词后空格；emoji按主题规范剥离；作者原有引用不改证据等级。
- 引用：`[^n]`→上标`[n]`灰蓝；`[S###]`内部编号不原样露出；参考文献编号砖红粗体悬挂缩进0.75cm，标题/URL分行，URL灰7.8pt可点击长链接自动换行。
- 表格：题在上灰粗8.5pt keep_with_next；深蓝表头白字、固定列宽总16cm、行间横线0.5pt浅灰、无竖线、隔行F4F7FB、左右内边距110dxa上下70dxa、cantSplit、表头tblHeader、除末行外段落keepNext；每part最多12数据行，超出拆`（续）`并重复表头。
- 图：图片宽16cm居中，图题在下偏灰；缺图记`IMAGE_MISSING`不静默；图内中文字体/配色源图自带，PIL 绘图用 Noto CJK TTC index=2(SC)，不用 matplotlib 默认中文字体。
- 重点框：1×1表浅底`#F6F8FC`+左3pt砖红/蓝/绿边，标题9pt粗随边色；摘要框和引用框使用。

## 自动验收（`.export.json`）

`ok=true` 需同时满足：无原始 `**`/`[S###]`/`[^n]`残留；无悬空引用；断言无未定义标签；所有图片可读；全篇汉字 parity 相对误差≤1%（小样最少允许2字舍入）；`toc.status`为`verified_pdf_two_pass`或显式`unverified_no_paginator`。真实稿 `--render auto` 成功时另须 Word/LibreOffice 能打开且 PDF 可读、页数记录进报告。

OOXML：保存前对 `pPr/rPr/tblPr/tcPr/trPr` 子元素稳定排序，重复节点复用；所有中文字体显式`w:eastAsia`。验收项与建议稿§6一一对应；docx 可由 python-docx 重开、XML可解析；真正 Word 渲染由可选 COM/LO 完成。

## 最终报告附件顺序

1. Markdown 内容源（可编辑、可追溯）。
2. DOCX 精排版主交付。
3. 有 PDF 时列预览与页数；有分页JSON/export.json列为验收证据但无需堆给读者。
4. 顶部保留当前 gateway/enforcement/status 等声明；`export ok=true`仅说明排版导出成功，不洗白 legacy/draft。
