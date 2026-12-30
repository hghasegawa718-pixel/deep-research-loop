from __future__ import annotations
import json, zipfile, re
from pathlib import Path
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/tools/research_docx_export.py"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
NS = {"w": W[1:-1]}

def _fixture(tmp_path):
    art = tmp_path / "article.md"
    art.write_text("# 受控排版样例\n\n> 编辑级排版服务证据链。\n\n## 研究背景\n\n正文含【事实】与【推断】、**粗体**、*斜体*、`code` 和引用[^1][S001]。\n\n> 【事实】重点框结论。\n\n- 要点一[^2]\n- 要点二【预测】\n\n表 1　证据矩阵\n\n| 项目 | 强度 | 说明 |\n|---|---|---|\n| A | 高 | 一手资料 |\n| B | 中 | 交叉来源 |\n| C | 低 | 待补证 |\n\n## 结论\n\n结构标签【方法】应为深蓝粗体。\n\n[^1]: 官方资料：https://example.org/a\n[^2]: 二手资料：https://example.org/b\n", encoding="utf-8")
    state = {"task": {"title": "受控排版样例", "question": "如何验证排版？", "mode": "academic-tech", "as_of": "2026-12-30"}, "sources": [{"id": "S001"}, {"id": "S002"}], "claims": [{"id": "C1"}], "delivery": {"takeaway": "版式服务证据链，不改写内容。", "judgment_layers": [["短期", "结构清晰", "高"], ["中期", "可维护", "中"], ["长期", "可复用", "中"]]}}
    sp = tmp_path / "research-state.json"; sp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    return art, sp

def _run(tmp_path, art, sp, *extra):
    import subprocess, sys
    out = tmp_path / "out/report.docx"
    r = subprocess.run([sys.executable, str(SCRIPT), "--article", str(art), "--state", str(sp), "--out", str(out), "--render", "none", *extra], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r, out, json.loads(r.stdout)

def test_export_md_docx_theme_ooxml_parity(tmp_path):
    art, sp = _fixture(tmp_path); before = art.read_bytes(); r, out, rep = _run(tmp_path, art, sp)
    assert r.returncode == 0 and rep["ok"], r.stderr
    assert out.is_file() and (tmp_path / "out/report.md").read_bytes() == before
    assert art.read_bytes() == before and rep["source"]["unchanged"] is True
    assert rep["counts"]["chapters"] == 2 and rep["counts"]["tables"] == 1 and rep["counts"]["footnotes"] == 2
    assert rep["parity"]["within_1pct"] and not rep["parity"]["dangling_citations"] and not rep["parity"]["raw_markdown_residue"]
    assert {"事实", "推断", "预测", "方法"} <= set(rep["counts"]["tags_seen"])
    with zipfile.ZipFile(out) as z:
        doc = etree.fromstring(z.read("word/document.xml")); header = etree.fromstring(z.read("word/header1.xml")); footer=etree.fromstring(z.read("word/footer1.xml")); rels=etree.fromstring(z.read("word/_rels/document.xml.rels"))
        text = "".join(doc.xpath("//w:t/text()", namespaces=NS))
        assert "**" not in text and not re.search(r"^#{1,6}\s", text, re.M) and "[S001]" not in text and "[^1]" not in text
        assert "受控排版样例" in text and "一、研究背景" in text and "二、结论" in text
        # eastAsia explicitly set on serif runs and primary colors used
        xml = z.read("word/document.xml").decode("utf-8")
        assert all(x in xml for x in ["1F3864", "C0504D", "E3F1E7", "FBF0D5", "DCE9F7", "222B35"])
        assert any("Noto Serif CJK SC" in (r.get(W+"eastAsia") or "") for r in doc.xpath("//w:rFonts", namespaces=NS))
        # superscript citations; header/footer fields; hyperlink relationships
        assert doc.xpath("//w:vertAlign[@w:val='superscript']", namespaces=NS)
        assert footer.xpath("//w:fldSimple[contains(@w:instr,'PAGE')]", namespaces=NS)
        assert header.xpath("//w:pBdr/w:bottom", namespaces=NS)
        assert len(rels.xpath("//*[local-name()='Relationship' and @TargetMode='External']")) >= 2
        # table: tblLayout fixed, header repeat, cantSplit, only horizontal borders visible, shading/keepNext
        assert doc.xpath("//w:tblLayout[@w:type='fixed']", namespaces=NS)
        assert doc.xpath("//w:tblHeader", namespaces=NS) and len(doc.xpath("//w:cantSplit", namespaces=NS)) >= 4
        assert doc.xpath("//w:tblBorders/w:insideV[@w:val='nil']", namespaces=NS)
        assert doc.xpath("//w:shd[@w:fill='1F3864']", namespaces=NS) and doc.xpath("//w:shd[@w:fill='F4F7FB']", namespaces=NS)
        assert doc.xpath("//w:tbl//w:keepNext", namespaces=NS)
    # core props
    from docx import Document
    d = Document(str(out)); assert d.core_properties.title == "受控排版样例" and "sources=" in d.core_properties.comments and "v1.0" in d.core_properties.subject

def test_long_table_split_and_toc_input(tmp_path):
    art, sp = _fixture(tmp_path); rows="\n".join(f"| R{i} | {i} | 说明{i} |" for i in range(1,16)); s=art.read_text(encoding="utf-8").replace("| A | 高 | 一手资料 |\n| B | 中 | 交叉来源 |\n| C | 低 | 待补证 |",rows); art.write_text(s,encoding="utf-8")
    toc=tmp_path/"toc.json"; toc.write_text(json.dumps({"研究背景":4,"结论":6},ensure_ascii=False),encoding="utf-8")
    r,out,rep=_run(tmp_path,art,sp,"--toc-pages-json",str(toc)); assert r.returncode==0 and rep["toc"]["status"]=="provided" and rep["toc"]["pages"]["结论"]==6
    from docx import Document
    d=Document(str(out)); caps=[p.text for p in d.paragraphs if p.text.startswith("表 1")]
    assert "表 1　证据矩阵" in caps and "表 1　证据矩阵（续）" in caps


def test_explicit_s_ledger_citations_and_lead_are_preserved(tmp_path):
    art = tmp_path / "article.md"
    art.write_text("# 真实来源样例\n\n这是一段带明确来源键的正文。[S001]\n\n## 核验结果\n\n结论正文。[S001]\n\n## 参考文献\n\n- [S001] 官方文档. https://example.org/source\n", encoding="utf-8")
    sp = tmp_path / "research-state.json"; sp.write_text(json.dumps({"task": {"title": "真实来源样例", "question": "引用是否保留？", "mode": "academic-tech", "as_of": "2026-12-30"}, "sources": [{"id": "S001"}], "claims": []}, ensure_ascii=False), encoding="utf-8")
    r, out, rep = _run(tmp_path, art, sp)
    assert r.returncode == 0 and rep["ok"], r.stderr
    assert rep["counts"]["chapters"] == 2
    from docx import Document
    d = Document(str(out)); text = "\n".join(p.text for p in d.paragraphs) + "\n" + "\n".join(c.text for t in d.tables for row in t.rows for c in row.cells)
    assert "[S001]" in text and "一、核验结果" in text and "二、参考文献" in text
    assert "一、前言" not in text and "一、__lead__" not in text
    # Both body citation runs are real superscripts, not dropped/plain brackets.
    sup = [run.text for p in d.paragraphs for run in p.runs if run.font.superscript]
    assert len(sup) >= 2 and all(x == "[S001]" for x in sup)
