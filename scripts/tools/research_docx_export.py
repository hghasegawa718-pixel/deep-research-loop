#!/usr/bin/env python3
"""RFC Word export for DRL: parse Markdown read-only, emit editorial DOCX + MD.

Design baseline: assets/docx-theme.json (DRL Word 排版规范 v1.0).
The exporter never rewrites the source article/state/receipts. It writes a
derived DOCX, an exact companion Markdown copy, and a JSON parity report.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    from docx.shared import Cm, Pt, RGBColor, Emu
except Exception as exc:  # pragma: no cover
    raise SystemExit("python-docx is required: pip install python-docx — " + str(exc))

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_THEME = ROOT / "assets" / "docx-theme.json"
TAGS = ("事实", "推断", "预测", "待验", "可检")
CN_NUM = ["零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三", "十四", "十五", "十六", "十七", "十八", "十九", "二十", "二十一", "二十二", "二十三", "二十四", "二十五", "二十六", "二十七", "二十八", "二十九", "三十"]


def rgb(hexstr: str) -> RGBColor:
    return RGBColor.from_string(str(hexstr).lstrip("#").upper())


def rgb6(hexstr: str) -> str:
    return str(hexstr).lstrip("#").upper()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cjk_count(text: str) -> int:
    return len(re.findall(r"[\u3400-\u9fff]", text))


def visible_count(text: str) -> int:
    # Count non-whitespace characters after Markdown syntax removal.
    t = re.sub(r"```.*?```", "", text, flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\[\^?\d+\]|\[S\d+\]", "", t)
    t = re.sub(r"[#*_`>|\-\n\r\t ]", "", t)
    return len(t)


def set_run_font(run, font_name: str, size: float | None = None, bold: bool | None = None, italic: bool | None = None, color: str | None = None):
    run.font.name = font_name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts"); rpr.insert(0, rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), font_name)
    if size is not None: run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if italic is not None: run.italic = italic
    if color: run.font.color.rgb = rgb(color)


def set_cell_shading(cell, fill: str):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:shd"))
    if old is not None: tcPr.remove(old)
    shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), rgb6(fill))
    tcPr.append(shd)


def set_cell_margins(cell, lr: int, tb: int):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcMar"))
    if old is not None: tcPr.remove(old)
    mar = OxmlElement("w:tcMar")
    for side, v in (("top", tb), ("left", lr), ("bottom", tb), ("right", lr)):
        el = OxmlElement(f"w:{side}"); el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa"); mar.append(el)
    tcPr.append(mar)


def set_cell_width(cell, cm: float):
    tcPr = cell._tc.get_or_add_tcPr()
    old = tcPr.find(qn("w:tcW"))
    if old is not None: tcPr.remove(old)
    w = OxmlElement("w:tcW"); w.set(qn("w:w"), str(int(Cm(cm).twips))); w.set(qn("w:type"), "dxa"); tcPr.append(w)


def set_table_borders(table, color: str, sz: int = 4, only_horizontal: bool = True):
    tblPr = table._tbl.tblPr
    old = tblPr.find(qn("w:tblBorders"))
    if old is not None: tblPr.remove(old)
    borders = OxmlElement("w:tblBorders")
    names = ("top", "left", "bottom", "right", "insideH", "insideV")
    for name in names:
        el = OxmlElement(f"w:{name}")
        visible = name == "insideH" if only_horizontal else True
        if not only_horizontal:
            visible = name in ("top", "bottom", "insideH")
        el.set(qn("w:val"), "single" if visible else "nil")
        if visible:
            el.set(qn("w:sz"), str(sz)); el.set(qn("w:space"), "0"); el.set(qn("w:color"), rgb6(color))
        borders.append(el)
    tblPr.append(borders)


def set_table_fixed(table, widths_cm: list[float]):
    tbl = table._tbl; tblPr = tbl.tblPr
    for tag in ("w:tblLayout", "w:tblW"):
        old = tblPr.find(qn(tag))
        if old is not None: tblPr.remove(old)
    width = OxmlElement("w:tblW"); width.set(qn("w:w"), str(int(Cm(sum(widths_cm)).twips))); width.set(qn("w:type"), "dxa"); tblPr.append(width)
    layout = OxmlElement("w:tblLayout"); layout.set(qn("w:type"), "fixed"); tblPr.append(layout)
    grid = tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for gc, cm in zip(grid.findall(qn("w:gridCol")), widths_cm): gc.set(qn("w:w"), str(int(Cm(cm).twips)))
    for row in table.rows:
        for cell, cm in zip(row.cells, widths_cm):
            set_cell_width(cell, cm)


def set_cell_borders(cell, **edges):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders"); tcPr.append(borders)
    for side, spec in edges.items():
        if spec is None: continue
        el = borders.find(qn(f"w:{side}"))
        if el is None:
            el = OxmlElement(f"w:{side}"); borders.append(el)
        for k, v in spec.items(): el.set(qn(f"w:{k}"), str(v))


def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None: trPr.append(OxmlElement("w:cantSplit"))


def set_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None: trPr.append(OxmlElement("w:tblHeader"))


def set_paragraph_bottom_border(paragraph, color: str, sz: int = 8, space: int = 1):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = pPr.find(qn("w:pBdr"))
    if pBdr is None:
        pBdr = OxmlElement("w:pBdr"); pPr.append(pBdr)
    bottom = pBdr.find(qn("w:bottom"))
    if bottom is None:
        bottom = OxmlElement("w:bottom"); pBdr.append(bottom)
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), str(sz)); bottom.set(qn("w:space"), str(space)); bottom.set(qn("w:color"), rgb6(color))


def add_hyperlink(paragraph, text: str, url: str, color: str, size: float, font: str, underline: bool = False):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r"); rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rFonts.set(qn(attr), font)
    rPr.append(rFonts)
    c = OxmlElement("w:color"); c.set(qn("w:val"), rgb6(color)); rPr.append(c)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(round(size * 2)))); rPr.append(sz)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single" if underline else "none"); rPr.append(u)
    new_run.append(rPr); t = OxmlElement("w:t"); t.text = text; t.set(qn("xml:space"), "preserve"); new_run.append(t); h.append(new_run); paragraph._p.append(h)
    return h


def add_page_field(paragraph, placeholder="1"):
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), " PAGE ")
    r = OxmlElement("w:r"); t = OxmlElement("w:t"); t.text = placeholder; r.append(t); fld.append(r); paragraph._p.append(fld)


def strip_emoji(text: str) -> str:
    # Editorial theme forbids decorative emoji; keep all substantive characters.
    return re.sub("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", "", str(text))


def strip_inline(text: str) -> str:
    text = strip_emoji(text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[\^(\d+)\]", r"[\1]", text)
    text = re.sub(r"\[S\d+\]", "", text)
    text = re.sub(r"(\*\*|__|\*|_|`|~~)", "", text)
    return text.strip()


@dataclass
class Chapter:
    title: str
    blocks: list[tuple[Any, ...]] = field(default_factory=list)


class MarkdownParser:
    def __init__(self, md: str, base_dir: Path):
        self.md = md.replace("\r\n", "\n").replace("\r", "\n")
        self.base_dir = base_dir
        self.meta: dict[str, str] = {}
        self.title = ""
        self.quote = ""
        self.chapters: list[Chapter] = []
        self.footnotes: OrderedDict[str, str] = OrderedDict()
        self.tags_seen: list[str] = []
        self.images: list[str] = []
        self.table_count = 0
        self.has_refs_section = False

    def parse(self):
        lines = self.md.split("\n")
        # YAML front matter
        if lines and lines[0].strip() == "---":
            for j in range(1, len(lines)):
                if lines[j].strip() == "---":
                    for row in lines[1:j]:
                        if ":" in row:
                            k, v = row.split(":", 1); self.meta[k.strip()] = v.strip().strip('"\'')
                    lines = lines[j + 1:]; break
        # footnote definitions
        body_lines = []
        for line in lines:
            m = re.match(r"^\[\^(\d+)\]:\s*(.*)$", line)
            if m: self.footnotes[m.group(1)] = m.group(2).strip()
            else: body_lines.append(line)
        lines = body_lines
        i = 0; current: Chapter | None = None; para: list[str] = []; pending_caption = None
        def flush():
            nonlocal para, pending_caption, current
            if para:
                txt = " ".join(x.strip() for x in para).strip(); para = []
                if not txt: return
                mcap = re.match(r"^表\s*\d+[　\s、:：.-].{0,80}$", strip_inline(txt))
                if mcap and len(txt) < 120 and (i + 1 < len(lines) and any(x.lstrip().startswith("|") for x in lines[i:i + 4])):
                    pending_caption = strip_inline(txt); return
                if current is None: current = Chapter("__lead__"); self.chapters.append(current)
                current.blocks.append(("para", txt))
        while i < len(lines):
            line = lines[i]
            if line.strip().startswith("```"):
                flush(); lang = line.strip()[3:].strip(); code = []; i += 1
                while i < len(lines) and not lines[i].strip().startswith("```"): code.append(lines[i]); i += 1
                if current is None: current = Chapter("__lead__"); self.chapters.append(current)
                current.blocks.append(("code", "\n".join(code), lang)); i += 1; continue
            if not line.strip(): flush(); i += 1; continue
            m = re.match(r"^(#{1,4})\s+(.+)$", line)
            if m:
                flush(); level = len(m.group(1)); h = strip_inline(m.group(2))
                if level == 1 and not self.title: self.title = h
                elif level <= 2:
                    if re.match(r"^(参考文献|References|参考书目)$", h, re.I):
                        self.has_refs_section = True
                        current = Chapter(h); self.chapters.append(current)
                    else:
                        current = Chapter(h); self.chapters.append(current)
                else:
                    if current is None: current = Chapter("__lead__"); self.chapters.append(current)
                    current.blocks.append(("sub", h))
                i += 1; continue
            if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1]):
                flush(); rows = []
                def cells(s): return [c.strip() for c in s.strip().strip("|").split("|")]
                rows.append(cells(line)); i += 2
                while i < len(lines) and lines[i].lstrip().startswith("|"): rows.append(cells(lines[i])); i += 1
                self.table_count += 1
                cap = pending_caption or f"表 {self.table_count}　数据表"; pending_caption = None
                if current is None: current = Chapter("__lead__"); self.chapters.append(current)
                current.blocks.append(("table", cap, rows)); continue
            m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", line.strip())
            if m:
                flush()
                if current is None:
                    current = Chapter("__lead__"); self.chapters.append(current)
                current.blocks.append(("image", m.group(1) or f"图 {len(self.images)+1}", m.group(2))); self.images.append(m.group(2)); i += 1; continue
            if line.lstrip().startswith(">"):
                flush(); q = []
                while i < len(lines) and lines[i].lstrip().startswith(">"):
                    q.append(re.sub(r"^\s*>\s?", "", lines[i])); i += 1
                qtxt = "\n".join(q).strip()
                if not self.quote and not current: self.quote = strip_inline(qtxt)
                else:
                    if current is None: current = Chapter("__lead__"); self.chapters.append(current)
                    current.blocks.append(("callout", qtxt))
                continue
            m = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$", line)
            if m:
                flush(); items = []
                while i < len(lines) and (mm := re.match(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$", lines[i])): items.append(mm.group(1)); i += 1
                if current is None: current = Chapter("__lead__"); self.chapters.append(current)
                for it in items: current.blocks.append(("list", it))
                continue
            # horizontal rule / bare footnote definition already removed / TOC-like lines skip
            if re.match(r"^\s*([-*_])\1{2,}\s*$", line): flush(); i += 1; continue
            para.append(line); i += 1
        flush(); return self


class EditorialExporter:
    def __init__(self, theme: dict, meta: dict, toc_pages: dict[str, int] | None = None):
        self.t = theme; self.c = theme["colors"]; self.f = theme["fonts"]; self.s = theme["sizes_pt"]; self.meta = meta; self.toc_pages = toc_pages or {}
        self.doc = Document(); self.body_plain: list[str] = []; self.citation_used: list[str] = []; self.raw_issues: list[str] = []; self.tags_seen: list[str] = []; self.images_done: list[str] = []
        self._setup_styles()

    def _setup_styles(self):
        d = self.doc; sec = d.sections[0]; pg = self.t["page"]
        sec.page_width = Cm(pg["width_cm"]); sec.page_height = Cm(pg["height_cm"]); sec.left_margin = Cm(pg["left_cm"]); sec.right_margin = Cm(pg["right_cm"]); sec.top_margin = Cm(pg["top_cm"]); sec.bottom_margin = Cm(pg["bottom_cm"])
        st = d.styles["Normal"]; st.font.name = self.f["serif"]; st.font.size = Pt(self.s["body"]); st.font.color.rgb = rgb(self.c["ink"])
        rpr = st.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
        if rf is None: rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rf.set(qn(a), self.f["serif"])
        pf = st.paragraph_format; pf.line_spacing = self.t["paragraph"]["line_spacing"]; pf.space_after = Pt(self.t["paragraph"]["space_after_pt"]); pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; pf.first_line_indent = Pt(self.s["body"] * self.t["paragraph"]["first_line_indent_chars"])
        for name, font, size, color, before, after, border in [("DRL Chapter", self.f["sans"], self.s["h1"], self.c["primary"], 20, 8, True), ("DRL Subhead", self.f["sans"], self.s["h2"], self.c["primary"], 12, 5, False), ("DRL Caption", self.f["sans"], self.s["caption"], self.c["muted"], 4, 4, False)]:
            from docx.enum.style import WD_STYLE_TYPE
            sty = d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH); sty.base_style = d.styles["Normal"]
            sty.font.name = font; sty.font.size = Pt(size); sty.font.bold = True if name != "DRL Caption" else False; sty.font.color.rgb = rgb(color)
            rp = sty.element.get_or_add_rPr(); rff = OxmlElement("w:rFonts")
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"): rff.set(qn(a), font)
            rp.insert(0, rff)
            pp = sty.paragraph_format; pp.first_line_indent = Pt(0); pp.space_before = Pt(before); pp.space_after = Pt(after); pp.keep_with_next = True if name != "DRL Caption" else False; pp.alignment = WD_ALIGN_PARAGRAPH.LEFT
        cp = d.core_properties; cp.title = self.meta.get("title", ""); cp.subject = f"{self.meta.get('version','v?')} · {self.meta.get('audit_status','unknown')}"; cp.author = self.meta.get("author", "Deep Research Loop"); cp.comments = self.meta.get("comments", "DRL editorial export"); cp.keywords = self.meta.get("keywords", "DRL; evidential typography")

    def para(self, text="", style=None, first_indent=True, align=None, space_before=None, space_after=None, keep_with_next=False, font=None, size=None, color=None, bold=None, italic=None, line_spacing=None):
        p = self.doc.add_paragraph(style=style) if style else self.doc.add_paragraph()
        pf = p.paragraph_format; pf.first_line_indent = Pt(self.s["body"] * 2) if first_indent else Pt(0)
        if align is not None: pf.alignment = align
        if space_before is not None: pf.space_before = Pt(space_before)
        if space_after is not None: pf.space_after = Pt(space_after)
        if line_spacing is not None: pf.line_spacing = line_spacing
        pf.keep_with_next = keep_with_next
        if text:
            r = p.add_run(text); set_run_font(r, font or (style and self.doc.styles[style].font.name) or self.f["serif"], size, bold, italic, color)
        return p

    def add_inline(self, p, text: str, size: float | None = None, color: str | None = None, font: str | None = None, bold_default: bool = False):
        text = strip_emoji(text)
        # Workbench S-key references are paragraphs or list items, not numeric
        # footnote definitions. Keep the canonical URL intact, including parentheses.
        reference = re.fullmatch(r'(\s*\[S\d+\]\s+(?:(?!https://).)*?)(https://[^\s<>]+)(\s*)', text)
        if reference:
            label, url, _ = reference.groups()
            self.add_inline(p, label, size=size, color=color, font=font, bold_default=bold_default)
            add_hyperlink(p, url, url, self.c['muted'], size or self.s['url'], font or self.f['sans'], True)
            return
        # Dual footnote/source markers are one citation in prose. A standalone
        # [Sxxx] is kept as a labelled superscript when the manuscript supplies
        # its own [Sxxx] reference list (no source marker may vanish).
        text = re.sub(r"\[(\^\d+|\d+)\]\[S\d+\]", r"[\1]", text)
        size = size or self.s["body"]; color = color or self.c["ink"]; font = font or self.f["serif"]
        # token order: markdown link, bold, italic, inline code, footnote/citation, evidence tag
        pattern = re.compile(r"(\[[^\]^]+\]\([^)]+\)|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\[\^\d+\]|\[S\d+\]|【[^】]+】|\[\d+\](?=\D|$))")
        pos = 0
        for m in pattern.finditer(text):
            if m.start() > pos:
                r = p.add_run(text[pos:m.start()]); set_run_font(r, font, size, bold_default, None, color)
            tok = m.group(0)
            if tok.startswith("[" ) and "](" in tok:
                mm = re.match(r"\[([^\]]+)\]\(([^)]+)\)", tok); r = p.add_run(mm.group(1)); set_run_font(r, font, size, True, None, self.c["primary"]); add_hyperlink(p, mm.group(1), mm.group(2), self.c["primary"], size, font, True)
                # remove plain duplicate? keep label as clickable hyperlink only: undo prior add
                p._p.remove(r._r)
            elif tok.startswith("**"):
                r = p.add_run(tok[2:-2]); set_run_font(r, font, size, True, None, color)
            elif tok.startswith("*") and len(tok) > 2:
                r = p.add_run(tok[1:-1]); set_run_font(r, font, size, True, True, color)
            elif tok.startswith("`"):
                r = p.add_run(tok[1:-1]); set_run_font(r, self.f["mono"], size - 0.5, False, None, self.c["accent"])
            elif tok.startswith("[^"):
                n = tok[2:-1]; self.citation_used.append(n); r = p.add_run(f"[{n}]"); set_run_font(r, font, self.s["citation"], False, None, self.c["citation"]); r.font.superscript = True
            elif tok.startswith("[S"):
                # Article-specific S-ledger citation: retain the explicit key
                # in superscript when the article itself carries its mapping.
                r = p.add_run(tok); set_run_font(r, font, self.s["citation"], False, None, self.c["citation"]); r.font.superscript = True
            elif tok.startswith("["):
                n = tok[1:-1]; self.citation_used.append(n); r = p.add_run(f"[{n}]"); set_run_font(r, font, self.s["citation"], False, None, self.c["citation"]); r.font.superscript = True
            elif tok.startswith("【") and tok.endswith("】"):
                tag = tok[1:-1]
                if tag in TAGS:
                    if tag not in self.tags_seen: self.tags_seen.append(tag)
                    spec = self.c["tags"][tag]; r = p.add_run(" " + tag + " "); set_run_font(r, self.f["sans"], self.s["tag"], True, None, spec["fg"])
                    r._element.get_or_add_rPr().append(self._shd(spec["bg"]))
                else:
                    if tag not in self.tags_seen: self.tags_seen.append(tag)
                    r = p.add_run(tag + " "); set_run_font(r, self.f["sans"], size, True, None, self.c["primary"])
            pos = m.end()
        if pos < len(text):
            r = p.add_run(text[pos:]); set_run_font(r, font, size, bold_default, None, color)

    @staticmethod
    def _shd(fill):
        shd = OxmlElement("w:shd"); shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), rgb6(fill)); return shd

    def page_break(self):
        p = self.doc.add_paragraph(); p.paragraph_format.space_after = Pt(0); p.add_run().add_break(WD_BREAK.PAGE)

    def cover(self, title, subtitle, quote, meta_rows, pills):
        self.para(self.meta.get("cover_label", "DEEP RESEARCH LOOP · 证据驱动研究"), first_indent=False, space_before=36, space_after=18, font=self.f["sans"], size=self.s["cover_label"], color=self.c["accent"], bold=True)
        self.body_plain.append(title)
        if quote and quote == getattr(self, "parity_source_quote", ""): self.body_plain.append(quote)
        self.para(title, first_indent=False, align=WD_ALIGN_PARAGRAPH.LEFT, space_before=24, space_after=10, font=self.f["serif"], size=self.s["cover_title"], color=self.c["primary"], bold=True, line_spacing=1.1)
        self.para(subtitle, first_indent=False, space_after=18, font=self.f["serif"], size=self.s["cover_subtitle"], color=self.c["ink"], line_spacing=1.25)
        rule = self.para("", first_indent=False, space_after=18); set_paragraph_bottom_border(rule, self.c["accent"], 12)
        if quote: self.para(quote, first_indent=False, space_after=24, font=self.f["serif"], size=self.s["cover_quote"], color=self.c["muted"], italic=True, line_spacing=1.45)
        tab = self.doc.add_table(rows=len(meta_rows), cols=2); tab.alignment = WD_TABLE_ALIGNMENT.LEFT; set_table_fixed(tab, [3.6, 12.4]); set_table_borders(tab, "FFFFFF", 0, only_horizontal=False)
        # actually all nil
        for rr, (k, v) in zip(tab.rows, meta_rows):
            for cell, txt, is_key in zip(rr.cells, (k, v), (True, False)):
                cell.text = ""; set_cell_margins(cell, 70, 45); pp = cell.paragraphs[0]; pp.paragraph_format.first_line_indent = Pt(0); pp.paragraph_format.space_after = Pt(0); r = pp.add_run(txt); set_run_font(r, self.f["sans"] if is_key else self.f["serif"], 9.2, is_key, None, self.c["muted"] if is_key else self.c["ink"])
        self.para("", first_indent=False, space_after=22)
        pt = self.doc.add_table(rows=1, cols=len(pills)); pt.alignment = WD_TABLE_ALIGNMENT.LEFT; set_table_borders(pt, "FFFFFF", 0, only_horizontal=True); set_table_fixed(pt, [16.0 / len(pills)] * len(pills))
        for cell, (label, fill, fg) in zip(pt.rows[0].cells, pills):
            set_cell_shading(cell, fill); set_cell_margins(cell, 90, 70); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; pp = cell.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER; pp.paragraph_format.space_after = Pt(0); r = pp.add_run(label); set_run_font(r, self.f["sans"], 8.2, True, None, fg)
        self.page_break()

    def heading(self, text, num=None, toc=False, border=True, parity=True):
        label = f"{CN_NUM[num] + '、' if num else ''}{text}"
        p = self.para(label, style="DRL Chapter", first_indent=False, space_before=20 if border else 12, space_after=8, keep_with_next=True)
        if border: set_paragraph_bottom_border(p, self.c["accent"], 8)
        if parity: self.body_plain.append(text)
        return p

    def subhead(self, text):
        p = self.para(text, style="DRL Subhead", first_indent=False, keep_with_next=True); self.body_plain.append(text); return p

    def para_md(self, text):
        p = self.para("", first_indent=True); self.add_inline(p, text); self.body_plain.append(strip_inline(text)); return p

    def list_item(self, text):
        p = self.para("", first_indent=False); p.paragraph_format.left_indent = Pt(18); p.paragraph_format.first_line_indent = Pt(-10); r = p.add_run("• "); set_run_font(r, self.f["sans"], self.s["body"], True, None, self.c["accent"]); self.add_inline(p, text); self.body_plain.append("• " + strip_inline(text)); return p

    def code_block(self, text):
        tab = self.doc.add_table(rows=1, cols=1); set_table_fixed(tab, [16.0]); set_table_borders(tab, self.c["rule_light"], 4, True); cell = tab.cell(0, 0); set_cell_shading(cell, self.c["surface"]); set_cell_margins(cell, 120, 90); cell.text = ""; p = cell.paragraphs[0]; p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.line_spacing = 1.05
        for i, line in enumerate(text.splitlines()):
            if i: p.add_run().add_break()
            r = p.add_run(line); set_run_font(r, self.f["mono"], 8.5, False, None, self.c["ink"])
        self.body_plain.append(text)

    def callout(self, text, accent=None, title=None):
        accent = accent or self.c["accent"]; tab = self.doc.add_table(rows=1, cols=1); set_table_fixed(tab, [16.0]); set_table_borders(tab, self.c["callout"], 0, True); cell = tab.cell(0, 0); set_cell_shading(cell, self.c["callout"]); set_cell_margins(cell, 170, 110); set_cell_borders(cell, left={"val": "single", "sz": 24, "space": 0, "color": accent})
        cell.text = ""; p = cell.paragraphs[0]; p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.line_spacing = 1.5; p.paragraph_format.space_after = Pt(0)
        if title:
            r = p.add_run(title + "　"); set_run_font(r, self.f["sans"], 9, True, None, accent)
        self.add_inline(p, text.replace("\n", " "), size=self.s["body"], color=self.c["ink"]); self.body_plain.append(strip_inline(text))

    def caption(self, text, align=WD_ALIGN_PARAGRAPH.LEFT, keep=True):
        p = self.para(text, style="DRL Caption", first_indent=False, align=align, keep_with_next=keep); return p

    def table(self, caption, rows, available_width=16.0):
        if not rows: return
        ncols = max(len(r) for r in rows); rows = [r + [""] * (ncols - len(r)) for r in rows]
        # Estimate fixed column widths from char lengths, clamp min 1.4 cm.
        lens = [max((len(strip_inline(r[c])) for r in rows), default=1) for c in range(ncols)]; weights = [max(4, min(40, x)) for x in lens]; total = sum(weights); widths = [max(1.2, available_width * w / total) for w in weights]; scale = available_width / sum(widths); widths = [w * scale for w in widths]
        chunks = [rows[: self.t["table"]["max_rows_per_part"]]]; rest = rows[self.t["table"]["max_rows_per_part"]:]
        # Repeat header on each continuation.
        while rest:
            chunks.append([rows[0]] + rest[: self.t["table"]["max_rows_per_part"] - 1]); rest = rest[self.t["table"]["max_rows_per_part"] - 1:]
        for ci, chunk in enumerate(chunks):
            if ci == 0: self.body_plain.append(caption)
            self.caption(caption + ("（续）" if ci else ""), keep=True)
            tab = self.doc.add_table(rows=len(chunk), cols=ncols); tab.alignment = WD_TABLE_ALIGNMENT.CENTER; tab.autofit = False; set_table_fixed(tab, widths); set_table_borders(tab, self.c["rule_light"], 4, only_horizontal=True)
            for ri, row in enumerate(chunk):
                tr = tab.rows[ri]; set_row_cant_split(tr)
                if ri == 0: set_row_header(tr)
                for cj, val in enumerate(row):
                    cell = tr.cells[cj]; set_cell_margins(cell, self.t["table"]["cell_margin_lr_dxa"], self.t["table"]["cell_margin_tb_dxa"]); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    if ri == 0: set_cell_shading(cell, self.c["primary"])
                    elif ri % 2 == 0: set_cell_shading(cell, self.c["surface_alt"])
                    p = cell.paragraphs[0]; p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.15; p.paragraph_format.keep_with_next = (ri < len(chunk) - 1); p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    self.add_inline(p, val, size=self.s["table_header"] if ri == 0 else self.s["table_body"], color=self.c["white"] if ri == 0 else self.c["ink"], font=self.f["sans"] if ri == 0 or cj == 0 else self.f["serif"], bold_default=(ri == 0 or cj == 0))
                    if ci == 0 or ri > 0:
                        self.body_plain.append(strip_inline(val))
            self.para("", first_indent=False, space_after=2)
        return len(chunks)

    def image(self, alt, src, base_dir):
        path = Path(src)
        if not path.is_absolute(): path = (base_dir / path).resolve()
        if not path.is_file():
            self.raw_issues.append(f"IMAGE_MISSING:{src}"); return
        try:
            p = self.doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.keep_with_next = True; p.add_run().add_picture(str(path), width=Cm(16.0))
            cap = alt if re.match(r"^图\s*\d+", alt) else f"图 {len(self.images_done)+1}　{alt}"
            self.body_plain.append(cap)
            self.caption(cap, align=WD_ALIGN_PARAGRAPH.CENTER, keep=False); self.images_done.append(alt)
        except Exception as exc:
            self.raw_issues.append(f"IMAGE_FAILED:{src}:{type(exc).__name__}")

    def summary(self, info):
        parity_mark = len(self.body_plain)
        self.heading("一页读懂", num=None, border=False)
        self.callout(info["takeaway"], title="一句话结论")
        cards = info["cards"][:6]; tab = self.doc.add_table(rows=2, cols=len(cards)); tab.alignment = WD_TABLE_ALIGNMENT.CENTER; set_table_fixed(tab, [16.0 / len(cards)] * len(cards)); set_table_borders(tab, self.c["surface_alt"], 0, only_horizontal=True)
        for c, (num, label) in enumerate(cards):
            for ri, (txt, is_num) in enumerate(((num, True), (label, False)), start=0):
                cell = tab.cell(ri, c); set_cell_shading(cell, self.c["surface"] if ri == 0 else "FFFFFF"); set_cell_margins(cell, 90, 80); cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Pt(0); p.paragraph_format.space_after = Pt(0); r = p.add_run(str(txt)); set_run_font(r, self.f["sans"], self.s["metric_number"] if is_num else self.s["metric_label"], is_num, None, self.c["accent"] if is_num else self.c["muted"])
        self.para("", first_indent=False, space_after=4)
        self.caption("三层判断｜置信度为定性判断，不具数量含义", keep=True)
        self.table("表 0　时间层 / 核心判断 / 置信度".replace("表 0", "表 S"), [["时间层", "核心判断", "置信度"]] + info["layers"], available_width=16.0)
        p = self.para("", first_indent=False, space_before=4); r = p.add_run("读法图例　"); set_run_font(r, self.f["sans"], 9, True, None, self.c["primary"])
        for tag in TAGS:
            r = p.add_run(" " + tag + " "); set_run_font(r, self.f["sans"], self.s["tag"], True, None, self.c["tags"][tag]["fg"]); r._element.get_or_add_rPr().append(self._shd(self.c["tags"][tag]["bg"])); r2 = p.add_run("  "); set_run_font(r2, self.f["sans"], 8)
        r = p.add_run("事实 / 推断 / 预测 / 待验 / 可检；结构标签用深蓝粗体。置信度是定性判断，不具数量含义。"); set_run_font(r, self.f["sans"], 8.5, False, None, self.c["muted"])
        # Synthetic executive-summary labels are presentation layer, not part of source body parity.
        del self.body_plain[parity_mark:]
        self.page_break()

    def toc(self, chapters):
        self.heading("目录", border=False)
        for i, ch in enumerate(chapters, 1):
            title = re.sub(r"^[一二三四五六七八九十百]+、\s*", "", ch.title)
            p = self.doc.add_paragraph(); pf = p.paragraph_format; pf.first_line_indent = Pt(0); pf.left_indent = Pt(0); pf.space_after = Pt(7); pf.line_spacing = 1.4; pf.tab_stops.add_tab_stop(Cm(16.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            r = p.add_run(f"{CN_NUM[i]}、{title}"); set_run_font(r, self.f["serif"], 10.5, False, None, self.c["ink"]); page = self.toc_pages.get(title) or self.toc_pages.get(f"{CN_NUM[i]}、{title}") or self.toc_pages.get(str(i)); r2 = p.add_run("\t" + str(page if page else "—")); set_run_font(r2, self.f["sans"], 9, False, None, self.c["accent"])
        self.page_break()

    def references(self, footnotes, used):
        self.heading("参考文献", border=True, parity=False)
        for num, raw in footnotes.items():
            self.body_plain.append(strip_inline(raw))
            p = self.doc.add_paragraph(); pf = p.paragraph_format; pf.first_line_indent = Pt(-21.3); pf.left_indent = Cm(0.75); pf.line_spacing = 1.15; pf.space_after = Pt(5); pf.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(f"[{num}]  "); set_run_font(r, self.f["sans"], self.s["reference"], True, None, self.c["accent"])
            urls = re.findall(r"https?://[^\s；，。)）]+", raw); title = re.sub(r"https?://[^\s；，。)）]+", "", raw).strip(" ；;。")
            rtitle = title or next((u for u in urls), raw); r = p.add_run(strip_inline(rtitle)); set_run_font(r, self.f["serif"], self.s["reference"], False, None, self.c["ink"])
            if urls:
                pu = self.doc.add_paragraph(); pu.paragraph_format.left_indent = Cm(0.75); pu.paragraph_format.first_line_indent = Pt(0); pu.paragraph_format.space_after = Pt(7); pu.paragraph_format.line_spacing = 1.0
                for j, u in enumerate(urls):
                    if j: set_run_font(pu.add_run("\n"), self.f["sans"], self.s["url"], False, None, self.c["muted"])
                    add_hyperlink(pu, u, u, self.c["muted"], self.s["url"], self.f["sans"], True)

    def header_footer(self, title, version):
        sec = self.doc.sections[0]; sec.different_first_page_header_footer = True
        hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT; hp.paragraph_format.first_line_indent = Pt(0); hp.paragraph_format.space_after = Pt(0); r = hp.add_run("DEEP RESEARCH LOOP · 证据驱动研究"); set_run_font(r, self.f["sans"], self.s["header"], False, None, self.c["muted"]); set_paragraph_bottom_border(hp, self.c["rule_light"], 4, 4)
        fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER; fp.paragraph_format.first_line_indent = Pt(0); fp.paragraph_format.space_after = Pt(0)
        r = fp.add_run(f"{title} · {version} | "); set_run_font(r, self.f["sans"], self.s["header"], False, None, self.c["muted"]); add_page_field(fp)


def normalize_order(doc):
    """Stable OOXML child order to avoid Word repair prompts. Idempotent."""
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    orders = {
        "pPr": ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr", "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap", "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange"],
        "rPr": ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "dstrike", "outline", "shadow", "emboss", "imprint", "noProof", "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs", "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath"],
        "tblPr": ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize", "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook", "tblCaption", "tblDescription", "tblPrChange"],
        "tcPr": ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar", "textDirection", "tcFitText", "vAlign", "hideMark", "headers", "cellIns", "cellDel", "cellMerge", "tcPrChange"],
        "trPr": ["cnfStyle", "divId", "gridBefore", "gridAfter", "wBefore", "wAfter", "cantSplit", "trHeight", "tblHeader", "tblCellSpacing", "jc", "hidden", "ins", "del", "trPrChange"],
    }
    for tag, seq in orders.items():
        rank = {W + n: i for i, n in enumerate(seq)}
        for el in doc.element.body.iter(W + tag):
            kids = list(el); kids_sorted = sorted(enumerate(kids), key=lambda p: (rank.get(p[1].tag, len(seq) + p[0]), p[0]))
            # only reorder when all unknown tags are placed last; lxml can move children safely
            for k in kids: el.remove(k)
            for _, k in kids_sorted: el.append(k)
    return doc


def render_pdf(docx_path: Path, pdf_path: Path) -> dict:
    """Render via LibreOffice if available, else hidden Microsoft Word COM."""
    soffice = shutil.which("soffice") or next((p for p in [r"C:\Program Files\LibreOffice\program\soffice.exe", r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"] if Path(p).is_file()), None)
    try:
        if soffice:
            cp = subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pdf_path.parent), str(docx_path)], capture_output=True, text=True, timeout=120)
            produced = pdf_path if pdf_path.is_file() else pdf_path.parent / (docx_path.stem + ".pdf")
            if produced.is_file() and produced != pdf_path: shutil.move(str(produced), str(pdf_path))
            return {"ok": pdf_path.is_file(), "backend": "libreoffice", "detail": (cp.stdout + cp.stderr)[-500:]}
        if os.name == "nt":
            import win32com.client
            app = win32com.client.DispatchEx("Word.Application"); app.Visible = False; app.DisplayAlerts = 0
            try:
                d = app.Documents.Open(str(docx_path.resolve()), ReadOnly=True, AddToRecentFiles=False, Visible=False)
                try: d.ExportAsFixedFormat(str(pdf_path.resolve()), 17)
                finally: d.Close(False)
            finally: app.Quit()
            return {"ok": pdf_path.is_file(), "backend": "word-com", "detail": ""}
    except Exception as exc:
        return {"ok": False, "backend": "none", "detail": f"{type(exc).__name__}: {exc}"[:500]}
    return {"ok": False, "backend": "none", "detail": "no soffice/Word COM available"}


def extract_toc_pages(pdf_path: Path, chapters: list[Chapter]) -> dict[str, int]:
    from pypdf import PdfReader
    rd = PdfReader(str(pdf_path)); texts = []
    for pg in rd.pages:
        try: texts.append(re.sub(r"\s+", "", pg.extract_text() or ""))
        except Exception: texts.append("")
    out = {}; start = 1
    for idx, t in enumerate(texts):
        if "目录" in t and "一、" in t: start = idx + 1
    for ch in chapters:
        title = re.sub(r"^[一二三四五六七八九十百]+、\s*", "", ch.title); needle = re.sub(r"\s+", "", title)
        avoid = re.sub(r"\s+", "", "目录")
        for idx in range(start, len(texts)):
            if needle and needle in texts[idx]: out[title] = idx + 1; start = idx; break
    return out


def main(argv=None) -> int:
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    ap = argparse.ArgumentParser(prog="drl.py export-docx", description="DRL editorial Markdown → DOCX + companion Markdown (read-only derivation)")
    ap.add_argument("--task", help="DRL task directory (optional for standalone Markdown)")
    ap.add_argument("--article", required=True, help="Source article.md (never modified)")
    ap.add_argument("--state", help="research-state.json (defaults to TASK/research-state.json)")
    ap.add_argument("--out", help="Output DOCX path; default deliverables/DRL-<short-title>-精排版-v<version>.docx under task or article dir")
    ap.add_argument("--theme", default="drl-editorial", help="Theme name or JSON path")
    ap.add_argument("--title", default=""); ap.add_argument("--subtitle", default="默认自动生成")
    ap.add_argument("--takeaway", default=""); ap.add_argument("--version", default=""); ap.add_argument("--author", default="Deep Research Loop")
    ap.add_argument("--metadata-json", help="Optional editorial metadata JSON: title/subtitle/quote/takeaway/layers/version/cover_label")
    ap.add_argument("--render", choices=["auto", "none"], default="auto", help="auto: try LibreOffice/Word PDF for real TOC page numbers; none: fast deterministic no external renderer")
    ap.add_argument("--toc-pages-json", help="Existing real page mapping; avoids estimation when renderer unavailable")
    ap.add_argument("--md-out", help="Companion Markdown output path (default same dir/stem.md or .md exact copy)")
    ns = ap.parse_args(argv)
    article = Path(ns.article).expanduser().resolve(); task = Path(ns.task).expanduser().resolve() if ns.task else (article.parent if ns.state is None and (article.parent / "research-state.json").is_file() else None)
    if not article.is_file(): print(json.dumps({"ok": False, "errors": ["ARTICLE_MISSING"]}, ensure_ascii=False)); return 2
    state_path = Path(ns.state).expanduser().resolve() if ns.state else ((task / "research-state.json") if task else None)
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path and state_path.is_file() else {}
    theme = json.loads(DEFAULT_THEME.read_text(encoding="utf-8")) if ns.theme == "drl-editorial" else json.loads(Path(ns.theme).read_text(encoding="utf-8"))
    md = article.read_text(encoding="utf-8-sig"); parser = MarkdownParser(md, article.parent).parse(); meta_in = json.loads(Path(ns.metadata_json).read_text(encoding="utf-8")) if ns.metadata_json else {}
    title = ns.title or meta_in.get("title") or parser.title or state.get("task", {}).get("title") or "DRL 研究报告"
    version = ns.version or meta_in.get("version") or state.get("task", {}).get("version") or "v1.0"
    subtitle = meta_in.get("subtitle") or ("证据驱动研究 · 编辑精排版" if ns.subtitle == "默认自动生成" else ns.subtitle)
    quote = meta_in.get("quote") or parser.quote or ""
    sources = len(state.get("sources") or []); claims = len(state.get("claims") or []); han = cjk_count(md)
    # Detect canonical audits without inventing verdicts.
    audit_candidates = list(article.parent.glob("red-team-audit-r*.json")) + list((article.parent.parent.parent / "receipts").glob("red-team-audit-r*.json"))
    if task:
        audit_candidates += list((task / "receipts").glob("red-team-audit-r*.json")) + list((task / "manuscript").rglob("red-team-audit-r*.json"))
    audits = sorted({p.resolve() for p in audit_candidates if p.is_file()}, key=lambda p: (p.stat().st_mtime, p.name))
    verdict = ""; blockers = None; rounds = len(audits)
    if audits:
        try:
            last = json.loads(audits[-1].read_text(encoding="utf-8")); verdict = str(last.get("verdict") or ""); blockers = sum(1 for f in last.get("findings", []) if str(f.get("severity", "")).upper() == "BLOCKER")
        except Exception: pass
    delivery = state.get("delivery") or {}; verdict = meta_in.get("verdict") or delivery.get("verdict") or verdict or "未检测到 canonical 审计"
    audit_text = (f"R{rounds} · {verdict}" if rounds else str(verdict))
    as_of = state.get("task", {}).get("as_of") or time.strftime("%Y-%m-%d")
    takeaway = ns.takeaway or meta_in.get("takeaway") or delivery.get("takeaway") or delivery.get("one_line_conclusion") or "未提供结构化一句话结论；请以正文与已封签交付为准。"
    if len(takeaway) > 90: takeaway = takeaway[:89] + "…"
    metrics = [str(sources), str(claims), f"{han:,}", str(rounds), version]
    cards = meta_in.get("cards") or list(zip(metrics, ["来源", "主张", "正文汉字", "审稿轮次", "版本"]))
    layers = meta_in.get("layers") or delivery.get("judgment_layers") or [["短期", "未提供结构化判断", "待正文核定"], ["中期", "未提供结构化判断", "待正文核定"], ["长期", "未提供结构化判断", "待正文核定"]]
    layers = [[str(x) for x in (r if isinstance(r, (list, tuple)) else [r])][:3] for r in layers][:3]
    mode_label = {"academic-tech": "学术/技术深潜", "forensic": "法证/事实核查", "due-diligence": "商业/投资尽调", "opinion-quant": "舆情/社媒定量", "detective": "公开信息调查"}.get(state.get("task", {}).get("mode"), state.get("task", {}).get("mode") or meta_in.get("mode") or "编辑研究")
    excerpt_raw = md[:2500]
    cover_meta = [["研究问题", state.get("task", {}).get("question") or meta_in.get("question") or "见正文"], ["研究模式", mode_label], ["推演方法", meta_in.get("method") or "证据台账 / 红队盲审 / 逐句溯源"], ["证据基础", f"{sources} 个已记录来源 · {claims} 条主张" if state else "以正文引注为准"], ["独立审稿", audit_text], ["版本日期", f"{version} · {as_of}"]]
    audit_fill = theme["colors"]["tags"]["事实"] if rounds and str(verdict).lower() == "pass" else (theme["colors"]["tags"]["推断"] if rounds else theme["colors"]["tags"]["可检"])
    pills = [(f"{'R'+str(rounds) if rounds else '审稿'} {verdict if rounds else '待核验'}", audit_fill["bg"], audit_fill["fg"]), (f"{blockers if blockers is not None else '?'} BLOCKER", theme["colors"]["surface"], theme["colors"]["primary"]), (f"{sources} 来源", theme["colors"]["surface"], theme["colors"]["primary"]), (f"{claims} 主张", theme["colors"]["surface"], theme["colors"]["primary"]), (f"{han:,} 字", theme["colors"]["surface"], theme["colors"]["primary"])]
    meta = {"title": title, "version": version, "audit_status": audit_text, "author": ns.author, "comments": f"DRL editorial export; sources={sources}; claims={claims}; chars={han}; tables={parser.table_count}; images={len(parser.images)}", "keywords": f"DRL; {mode_label}; {verdict}; {version}", "cover_label": meta_in.get("cover_label") or "DEEP RESEARCH LOOP · 证据驱动研究", "takeaway": takeaway}
    out = Path(ns.out).expanduser().resolve() if ns.out else ((task / "deliverables" if task else article.parent) / f"DRL-{re.sub(r'[\\/:*?\"<>|\\s]+', '-', title)[:32]}-精排版-{version}.docx"); out.parent.mkdir(parents=True, exist_ok=True)
    toc_pages = json.loads(Path(ns.toc_pages_json).read_text(encoding="utf-8")) if ns.toc_pages_json else {}
    chapters = parser.chapters
    toc_chapters = [ch for ch in chapters if ch.title != "__lead__"]

    def build(toc_map):
        ex = EditorialExporter(theme, meta, toc_map); ex.images_done = []; ex.parity_source_quote = parser.quote or ""; ex.cover(title, subtitle, quote, cover_meta, pills); ex.summary({"takeaway": takeaway, "cards": cards, "layers": layers}); ex.toc(toc_chapters)
        chapter_no = 0
        for ch in chapters:
            if ch.title != "__lead__":
                chapter_no += 1
                ex.heading(re.sub(r"^[一二三四五六七八九十百]+、\s*", "", ch.title), num=chapter_no)
            for blk in ch.blocks:
                kind = blk[0]
                if kind == "para": ex.para_md(blk[1])
                elif kind == "sub": ex.subhead(blk[1])
                elif kind == "list": ex.list_item(blk[1])
                elif kind == "callout": ex.callout(blk[1])
                elif kind == "code": ex.code_block(blk[1])
                elif kind == "table": ex.table(blk[1], blk[2])
                elif kind == "image": ex.image(blk[1], blk[2], article.parent)
        if parser.footnotes: ex.references(parser.footnotes, ex.citation_used)
        ex.header_footer(title, version); normalize_order(ex.doc); ex.doc.save(str(out))
        return ex
    ex = build(toc_pages); render_info = {"ok": False, "backend": "none", "detail": "render disabled"}; pdf_path = None; toc_status = "provided" if toc_pages else "unverified_no_paginator"
    if ns.render == "auto":
        pdf_path = out.with_suffix(".pdf"); render_info = render_pdf(out, pdf_path)
        if render_info.get("ok") and not toc_pages:
            try:
                toc_pages = extract_toc_pages(pdf_path, toc_chapters); (out.parent / (out.stem + ".toc_pages.json")).write_text(json.dumps(toc_pages, ensure_ascii=False, indent=2), encoding="utf-8"); toc_status = "verified_pdf_two_pass" if toc_pages else "unmapped"; ex = build(toc_pages); render_info2 = render_pdf(out, pdf_path); render_info["second_pass"] = render_info2
            except Exception as exc: toc_status = "render_extract_failed"; render_info["toc_error"] = str(exc)[:300]
    # Companion Markdown exact copy (source stays untouched).
    md_out = Path(ns.md_out).expanduser().resolve() if ns.md_out else out.with_suffix(".md")
    if md_out != article: shutil.copyfile(article, md_out)
    used = sorted(set(ex.citation_used), key=lambda x: int(x) if x.isdigit() else x); defined = list(parser.footnotes.keys()); dangling = sorted(set(used) - set(defined)); unused = sorted(set(defined) - set(used), key=lambda x: int(x) if x.isdigit() else x)
    raw_residue = []
    for raw in [r"\*\*", r"\[\^\d+\]", r"\[S\d+\]"]:
        if re.search(raw, "\n".join(ex.body_plain), re.M): raw_residue.append(raw)
    src_chars = cjk_count(md); dst_chars = cjk_count("\n".join(ex.body_plain)); ratio = (abs(dst_chars - src_chars) / src_chars) if src_chars else 0.0
    report = {"ok": len(raw_residue) == 0 and not dangling and not ex.raw_issues, "schema": "drl-docx-export-v1", "theme": ns.theme, "source": {"article": str(article), "sha256": sha256(article), "unchanged": True, "han": han, "visible_chars": visible_count(md)}, "docx": {"path": str(out), "sha256": sha256(out), "bytes": out.stat().st_size}, "markdown_copy": {"path": str(md_out), "sha256": sha256(md_out), "bytes": md_out.stat().st_size}, "pdf": {"path": str(pdf_path) if pdf_path and pdf_path.is_file() else None, "render": render_info}, "toc": {"status": toc_status, "pages": toc_pages}, "counts": {"chapters": len(toc_chapters), "tables": parser.table_count, "images": len(parser.images), "footnotes": len(defined), "citation_refs": len(ex.citation_used), "tags_seen": ex.tags_seen}, "parity": {"source_han": src_chars, "docx_body_han": dst_chars, "relative_error": round(ratio, 6), "within_1pct": abs(dst_chars - src_chars) <= max(2, src_chars * theme["verification"]["character_tolerance"]), "dangling_citations": dangling, "unused_references": unused, "raw_markdown_residue": raw_residue, "issues": ex.raw_issues}, "metadata": {"title": title, "version": version, "subject": meta["audit_status"], "auditor": "Deep Research Loop"}}
    if not report["ok"] or not report["parity"]["within_1pct"]: report["ok"] = False
    (out.parent / (out.stem + ".export.json")).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2)); return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
