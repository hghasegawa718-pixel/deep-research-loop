# 信息获取广度与深度升级指南（deep-research-loop 3.0.0）

本文档说明如何使用 `deep-research-loop` 3.0.0 新增的三组零第三方依赖（Python 3.10+ stdlib-first）只读采集脚本，在**全球跨语种广度**与**原始文档/站点纵深**两个维度扩展证据边界。所有脚本均保存原始字节与 SHA-256 凭证（`receipts.json`），支持 `--proxy`，并在 stdout 输出单行 UTF-8 JSON 摘要。

---

## 一、广度扩展：`scripts/engine/research_global_breadth.py`

面向免费、免 Key 的官方开放 API，打破单一语种或单一搜索引擎的信息茧房：

| 子命令 | 官方数据源 | 核心价值 | 典型用法 |
|---|---|---|---|
| `gdelt` | GDELT v2 DOC API（100+ 语种） | 发现跨国/跨语种新闻报道分布（语种、来源国、域名）与声量时间线（`timelinevol`） | `python scripts/engine/research_global_breadth.py gdelt --query "AI regulation" --mode artlist --timespan 3m --output-dir out/gdelt` |
| `arxiv` | arXiv Atom API | 获取 CS/数学/物理前沿预印本元数据、摘要、主分类、DOI 与直达 PDF 链接 | `python scripts/engine/research_global_breadth.py arxiv --query "deep research agent" --sort submittedDate --max-results 20 --output-dir out/arxiv` |
| `pubmed` | NCBI E-utilities (`esearch` + `esummary`) | 检索生物医学与临床一手文献（PMID、期刊、发表日期、作者、DOI、PubMed 链接） | `python scripts/engine/research_global_breadth.py pubmed --query "CRISPR base editing" --max-results 20 --output-dir out/pubmed` |
| `hn` | Hacker News Algolia API | 采集高信号一线工程师/从业者讨论（按 `story` 或 `comment` 过滤，含积分与评论数） | `python scripts/engine/research_global_breadth.py hn --query "deep research" --tags story --max-results 25 --output-dir out/hn` |
| `wiki-multilang` | MediaWiki API (`langlinks` + `extracts` + `extlinks`) | 并行拉取同一主题多语种词条并**交叉对比外部参考链接**，直接暴露仅存在于中文、英文、日文或德文语境下的本地一手官方来源 | `python scripts/engine/research_global_breadth.py wiki-multilang --title "Semiconductor" --langs zh,en,ja,de --output-dir out/wiki` |

### 广度组合建议
1. **全球议题/政策/舆情**：先跑 `gdelt`（`artlist` + `timelinevol`）摸清非英语国家报道分布，再用 `wiki-multilang` 挖掘各国政府/监管机构独有外链。
2. **前沿技术/科研**：并行跑 `arxiv`（或医学类 `pubmed`）与 `hn`，将学术一手论文与工程落地反馈互证。

---

## 二、纵深发现：`scripts/engine/research_deep_crawl.py`

从“只看搜索结果摘要”转向“直达官网目录与一手附件”：

1. **官方 Sitemap 发现（`sitemap`）**
   - 自动读取 `robots.txt` 中的 `Sitemap:` 声明与 `/sitemap.xml`，支持 `sitemapindex` 递归与 `.xml.gz` 解压。
   - 配合 `--pattern` 正则过滤官方公告、财报、研究报告或政策目录，并保留 `lastmod` 更新时间。
   - 示例：`python scripts/engine/research_deep_crawl.py sitemap --site https://example.org --pattern "/reports/|/research/" --max-urls 200 --output-dir out/sm`

2. **RSS 2.0 / Atom 订阅拉取（`rss`）**
   - 统一解析官方博客、监管通报、预印本更新流，支持 `--query` 正则过滤与 `--limit` 截断。
   - 示例：`python scripts/engine/research_deep_crawl.py rss --url https://blog.python.org/feeds/posts/default --limit 20 --output-dir out/rss`

3. **受控一手外链单跳（`link-hop`）**
   - 抓取种子页后，将所有出站链接自动分类并按优先级排序：`pdf_attachment` > `doi_or_paper` > `dataset_or_code` > `gov_or_edu` > `same_domain` > `external`。
   - 支持 `--filter primary|pdf|same-domain|all` 与 `--fetch-top N`（默认 1.0 秒礼貌间隔），把高价值 PDF、数据集、论文或政府页面直接落盘并生成 SHA-256 凭证。
   - 示例：`python scripts/engine/research_deep_crawl.py link-hop --url https://example.org/study --filter primary --fetch-top 5 --output-dir out/hop`

---

## 三、深度文档与结构化表格抽取：`scripts/engine/research_deep_doc.py`

将 `link-hop` 或 `arxiv` 获取到的长文档、网页报告或原始数据表转化为可精确定位（Locator）的结构化证据：

- **HTML**：生成带章节锚点的 `document.md`，将页面中所有 `<table>` 无损导出为 `tables/table_001.csv` 与 `tables.json`，并自动提取出站 PDF/CSV/Excel/DOI 链接。
- **CSV / TSV / JSON**：输出字段 Schema、行数、空值数、数值列 min/max 与样本值，并支持 `--query` 行级过滤（输出 `filtered_rows.json`）。
- **PDF**：按 `pypdf` → `fitz`（PyMuPDF）→ `pdfplumber` → `pdftotext` 顺序尝试提取分页文本（`pages.jsonl`）；若当前环境无任何 PDF 解析器，仍会完整保存原始 PDF 与 SHA-256 并在摘要中明确标记 `pdf_extractor: "unavailable"`，绝不崩溃。
- **精准定位（`--query REGEX`）**：统一输出 `doc-index.json` 与 `doc-summary.md`，给出精确 `locator`（如 `p.14`、`Section 2 (Regional Metrics)`、`Table 1 Row 2`、`Row 5`）及上下文摘录，便于长文撰写时直接核验与溯源引用。

```bash
python scripts/engine/research_deep_doc.py --input path/or/url --output-dir out/doc --query "GDP|inflation" --max-pages 200
```
