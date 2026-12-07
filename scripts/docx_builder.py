#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Master Persian Academic Word Document (.docx) Generator for Proposal-Nevisi Skill
Implements the approved, publication-grade academic layout:
- Dubai typography (10.5pt body, 1.15 line spacing)
- Official Cover Page with University header, bilingual title card, dynamic structural metadata table, and neutral running chrome
- Navy (#1A365D) 14pt Bold Section Headings (H1) with classic 55-character blue line (─────────────────────────────────────────────────────── #2B6CB0)
- Burgundy (#742A2A) 11.5pt Bold Subheadings (H2 / ###)
- Steel Blue / Navy (#2B6CB0) 10.5pt Bold Level 3 Subheadings (H3 / ####)
- Teal (#0D5C75) Callout Boxes with light shading (#F0F4F8) for Epistemic Transparency (>)
- Publication-Grade Tables: Navy (#1A365D) header, alternating zebra shading (#F8FAFC / #FFFFFF), subtle horizontal borders (#E2E8F0), cantSplit and tblHeader
- Native Microsoft Word OMML equations and formulas
- Zero Soft Line Breaks to permanently prevent Word justification stretching bugs
- Robust bidi tokens (\u200F / \u200E) and markdown bold parsing
"""

import os
import sys
import re
import json
import shutil
import tempfile
import argparse
from typing import Dict, List, Any, Optional
import docx
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

try:
    from scripts.native_omml_math_engine import NativeOmmlMathEngine
except ImportError:
    try:
        from native_omml_math_engine import NativeOmmlMathEngine
    except ImportError:
        NativeOmmlMathEngine = None

def latex_to_omml_element(latex_code: str):
    """Converts LaTeX math string to Word native OMML XML element solely via NativeOmmlMathEngine."""
    if NativeOmmlMathEngine is None:
        return None
    try:
        omml_str = NativeOmmlMathEngine.convert_latex_to_omml(latex_code, is_display=True)
        return parse_xml(omml_str) if omml_str else None
    except Exception:
        return None

def set_cell_shading(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def apply_rtl_right(p, space_before=2.5, space_after=3.5, line_spacing=1.15):
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing

    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn('w:bidi'))
    if bidi is None:
        pPr.append(parse_xml(f'<w:bidi {nsdecls("w")} w:val="1"/>'))
    else:
        bidi.set(qn('w:val'), '1')

    jc = pPr.find(qn('w:jc'))
    if jc is None:
        pPr.append(parse_xml(f'<w:jc {nsdecls("w")} w:val="start"/>'))
    else:
        jc.set(qn('w:val'), 'start')

def apply_rtl_justify(p, space_before=2.5, space_after=3.5, line_spacing=1.15):
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing

    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn('w:bidi'))
    if bidi is None:
        pPr.append(parse_xml(f'<w:bidi {nsdecls("w")} w:val="1"/>'))
    else:
        bidi.set(qn('w:val'), '1')

    jc = pPr.find(qn('w:jc'))
    if jc is None:
        pPr.append(parse_xml(f'<w:jc {nsdecls("w")} w:val="both"/>'))
    else:
        jc.set(qn('w:val'), 'both')

def apply_rtl_center(p, space_before=2.5, space_after=3.5, line_spacing=1.15):
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing

    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn('w:bidi'))
    if bidi is None:
        pPr.append(parse_xml(f'<w:bidi {nsdecls("w")} w:val="1"/>'))
    else:
        bidi.set(qn('w:val'), '1')

    jc = pPr.find(qn('w:jc'))
    if jc is None:
        pPr.append(parse_xml(f'<w:jc {nsdecls("w")} w:val="center"/>'))
    else:
        jc.set(qn('w:val'), 'center')

def set_p_rtl(p, space_before=2.5, space_after=3.5, line_spacing=1.15, align="both"):
    if align in ["center", "middle"]:
        apply_rtl_center(p, space_before, space_after, line_spacing)
    elif align in ["right", "start"]:
        apply_rtl_right(p, space_before, space_after, line_spacing)
    else:
        apply_rtl_justify(p, space_before, space_after, line_spacing)

def add_r(p, text, font_name="Dubai", size_pt=10.5, bold=False, italic=False, color_rgb=(0x2D, 0x37, 0x48), is_rtl=True):
    if text is None:
        return
    text = str(text).replace('\r\n', ' ').replace('\n', ' ').replace('\r', ' ')
    text = re.sub(r'[^\x09\x0A\x0D\x20-\uD7FF\uE000-\uFFFD]', '', text)
    run = p.add_run(text)
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color_rgb)

    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml(f'<w:rFonts {nsdecls("w")} w:ascii="{font_name}" w:hAnsi="{font_name}" w:cs="{font_name}"/>')
        rPr.append(rFonts)
    else:
        rFonts.set(qn('w:cs'), font_name)
        rFonts.set(qn('w:ascii'), font_name)
        rFonts.set(qn('w:hAnsi'), font_name)

    rtl_elem = rPr.find(qn('w:rtl'))
    if is_rtl:
        if rtl_elem is None:
            rPr.append(parse_xml(f'<w:rtl {nsdecls("w")} w:val="1"/>'))
        else:
            rtl_elem.set(qn('w:val'), '1')
    else:
        if rtl_elem is not None:
            rPr.remove(rtl_elem)

    sz_half_pts = str(int(round(size_pt * 2)))
    sz_elem = rPr.find(qn('w:sz'))
    if sz_elem is None:
        rPr.append(parse_xml(f'<w:sz {nsdecls("w")} w:val="{sz_half_pts}"/>'))
    else:
        sz_elem.set(qn('w:val'), sz_half_pts)

    szCs_elem = rPr.find(qn('w:szCs'))
    if szCs_elem is None:
        rPr.append(parse_xml(f'<w:szCs {nsdecls("w")} w:val="{sz_half_pts}"/>'))
    else:
        szCs_elem.set(qn('w:val'), sz_half_pts)

    bCs_elem = rPr.find(qn('w:bCs'))
    if bold:
        if bCs_elem is None:
            rPr.append(parse_xml(f'<w:bCs {nsdecls("w")}/>'))
    else:
        if bCs_elem is not None:
            rPr.remove(bCs_elem)

    iCs_elem = rPr.find(qn('w:iCs'))
    if italic:
        if iCs_elem is None:
            rPr.append(parse_xml(f'<w:iCs {nsdecls("w")}/>'))
    else:
        if iCs_elem is not None:
            rPr.remove(iCs_elem)

    return run

def add_bidi_text(p, text, font_name="Dubai", size_pt=10.5, bold=False, italic=False, color_rgb=(0x2D, 0x37, 0x48)):
    if not text:
        return
    # Split valid inline math $...$ (excluding currency like $1,200) and render as native <m:oMath>
    if NativeOmmlMathEngine is not None and "$" in str(text):
        _inline_math_re = re.compile(r'((?<!\\)\$(?!\d+(?:[.,]\d+)*[kKmMbB+%]?(?:\s|$|[-–,.\)/]))([^$\n]+?)\$)')
        parts = []
        last_idx = 0
        for m in _inline_math_re.finditer(str(text)):
            inner = m.group(2)
            if re.search(r'(?:[\\\^_=<>+/α-ωΑ-Ω*]|^[A-Za-z](?:_{?[A-Za-z0-9]+}?|\^{?[A-Za-z0-9]+}?)?$)', inner.strip()):
                if m.start() > last_idx:
                    parts.append(("text", str(text)[last_idx:m.start()]))
                parts.append(("math", m.group(1)))
                last_idx = m.end()
        if parts:
            if last_idx < len(str(text)):
                parts.append(("text", str(text)[last_idx:]))
            for kind, seg in parts:
                if kind == "math":
                    NativeOmmlMathEngine.insert_math_into_paragraph(p, seg, is_display=False)
                else:
                    add_bidi_text(p, seg, font_name=font_name, size_pt=size_pt, bold=bold, italic=italic, color_rgb=color_rgb)
            return
    if NativeOmmlMathEngine is not None:
        try:
            text = NativeOmmlMathEngine.clean_text_of_latex(text)
        except Exception:
            pass
    text = str(text).replace('\r\n', ' ').replace('\n', ' ').replace('\r', ' ')
    pattern = r'(\[[0-9,\s\-–]+\]|\([A-Za-z\u00C0-\u024F0-9_\-\s,\./%α-ωΑ-Ω→⇌⇄<>=\+\^±":;\']+\)|[A-Za-z\u00C0-\u024F0-9_\-\./%α-ωΑ-Ω\+\^±"]+(?:\s+[A-Za-z\u00C0-\u024F0-9_\-\./%α-ωΑ-Ω\+\^±":<>=→⇌⇄]+)*|[→⇌⇄]|(?:<=|>=|[<>=])\s*\d+(?:\.\d+)?)'
    tokens = re.split(pattern, text)
    for tok in tokens:
        if not tok:
            continue
        has_persian = any('\u0600' <= c <= '\u06FF' for c in tok)
        if re.match(r'^\s*\[[0-9,\s\-–]+\]\s*$', tok):
            clean_tok = tok.strip()
            add_r(p, f"\u200F{clean_tok}\u200F", font_name=font_name, size_pt=size_pt, bold=True, color_rgb=(0x1A, 0x36, 0x5D), is_rtl=True)
        elif tok.startswith('(') and tok.endswith(')') and not has_persian:
            inner = tok[1:-1]
            add_r(p, "\u200F(", font_name=font_name, size_pt=size_pt, bold=bold, italic=italic, color_rgb=color_rgb, is_rtl=True)
            add_r(p, f"\u200E{inner}\u200E", font_name="Times New Roman", size_pt=size_pt, bold=bold, italic=italic, color_rgb=color_rgb, is_rtl=False)
            add_r(p, ")\u200F", font_name=font_name, size_pt=size_pt, bold=bold, italic=italic, color_rgb=color_rgb, is_rtl=True)
        elif not has_persian and re.search(r'[A-Za-z\u00C0-\u024F0-9→⇌⇄<>=]', tok):
            add_r(p, f"\u200E{tok}\u200E", font_name="Times New Roman", size_pt=size_pt, bold=bold, italic=italic, color_rgb=color_rgb, is_rtl=False)
        else:
            add_r(p, tok, font_name=font_name, size_pt=size_pt, bold=bold, italic=italic, color_rgb=color_rgb, is_rtl=True)

def add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=10.5, default_bold=False, default_italic=False, color_rgb=(0x2D, 0x37, 0x48)):
    text = re.sub(r'`([^`\n]+)`', r'\1', str(text or ""))
    # Protect inline math $...$ BEFORE splitting *italic* / **bold** so $a * b$ isn't torn apart
    math_slots: List[str] = []
    _math_prot_re = re.compile(r'((?<!\\)\$(?!\d+(?:[.,]\d+)*[kKmMbB+%]?(?:\s|$|[-–,.\)/]))([^$\n]+?)\$)')

    def _stash_math(m):
        if re.search(r'(?:[\\\^_=<>+/α-ωΑ-Ω*]|^[A-Za-z](?:_{?[A-Za-z0-9]+}?|\^{?[A-Za-z0-9]+}?)?$)', m.group(2).strip()):
            idx = len(math_slots)
            math_slots.append(m.group(1))
            return f"__DOCX_MATH_{idx}__"
        return m.group(0)

    if "$" in text:
        text = _math_prot_re.sub(_stash_math, text)

    segments = re.split(r'(\*\*.*?\*\*|(?<![A-Za-z0-9])\*[^\*\n]+?\*(?![A-Za-z0-9]))', text)
    for seg in segments:
        if not seg:
            continue
        b = default_bold
        it = default_italic
        clean = seg
        if seg.startswith('**') and seg.endswith('**') and len(seg) >= 4:
            b = True
            clean = seg[2:-2]
        elif seg.startswith('*') and seg.endswith('*') and len(seg) >= 2:
            it = True
            clean = seg[1:-1]
        for idx, m_expr in enumerate(math_slots):
            clean = clean.replace(f"__DOCX_MATH_{idx}__", m_expr)
        add_bidi_text(p, clean, font_name=font_name, size_pt=size_pt, bold=b, italic=it, color_rgb=color_rgb)

def add_title(doc, main_title):
    """Title heading: Navy (#1A365D) 16pt bold center."""
    p = doc.add_paragraph()
    apply_rtl_center(p, space_before=16, space_after=12)
    add_r(p, main_title, font_name="Dubai", size_pt=16, bold=True, color_rgb=(0x1A, 0x36, 0x5D))
    return p

def add_h1(doc, text, with_blue_line=True):
    """Section Heading 1: Navy (#1A365D) 14pt bold right-aligned followed by 55-char blue line."""
    p = doc.add_paragraph()
    apply_rtl_right(p, space_before=16, space_after=3)
    add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=14, default_bold=True, color_rgb=(0x1A, 0x36, 0x5D))

    if with_blue_line:
        p_line = doc.add_paragraph()
        apply_rtl_right(p_line, space_before=0, space_after=8)
        add_r(p_line, "───────────────────────────────────────────────────────", font_name="Dubai", size_pt=8.5, bold=False, color_rgb=(0x2B, 0x6C, 0xB0), is_rtl=True)
    return p

def add_h2(doc, text):
    """Subheading 2: Burgundy (#742A2A) 11.5pt bold right-aligned."""
    p = doc.add_paragraph()
    apply_rtl_right(p, space_before=12, space_after=4)
    add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=11.5, default_bold=True, color_rgb=(0x74, 0x2A, 0x2A))
    return p

def add_h3(doc, text):
    """Subheading 3: Steel Blue / Navy (#2B6CB0) 10.5pt bold right-aligned."""
    p = doc.add_paragraph()
    apply_rtl_right(p, space_before=8, space_after=3)
    add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=10.5, default_bold=True, color_rgb=(0x2B, 0x6C, 0xB0))
    return p

def add_body_p(doc, text):
    """Standard body paragraph: Dubai 10.5pt, line_spacing 1.15, fully justified without soft breaks."""
    p = doc.add_paragraph()
    apply_rtl_justify(p, space_before=2.5, space_after=3.5, line_spacing=1.15)
    add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=10.5, color_rgb=(0x2D, 0x37, 0x48))
    return p

def add_bullet_p(doc, text):
    """Standard bullet paragraph with stylish #2B6CB0 square bullet."""
    p = doc.add_paragraph()
    apply_rtl_justify(p, space_before=2.0, space_after=2.5, line_spacing=1.15)
    add_r(p, "▪ ", font_name="Dubai", size_pt=10, bold=True, color_rgb=(0x2B, 0x6C, 0xB0), is_rtl=True)
    add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=10.5, color_rgb=(0x2D, 0x37, 0x48))
    return p

def add_numbered_p(doc, num, text):
    """Numbered item paragraph with bold prefix and crisp justified body."""
    p = doc.add_paragraph()
    apply_rtl_justify(p, space_before=2.5, space_after=3.0, line_spacing=1.15)
    add_formatted_bidi_text(p, f"{num}. {text}", font_name="Dubai", size_pt=10.5, color_rgb=(0x2D, 0x37, 0x48))
    return p

def add_callout_box(doc, text):
    """Epistemic transparency, custom heading, or methodological note callout box with teal border and light fill."""
    raw_clean = text.replace('>', '').replace('[!NOTE]', '').strip()
    if not raw_clean:
        return None

    is_pub_bias = bool(
        re.search(
            r'(?:سوگیری\s+انتشار|publication\s+bias|صفر\s+مطالعه|negative\s+evidence|شواهد\s+منفی)',
            raw_clean,
            re.IGNORECASE,
        )
    )
    prefix_label = ""
    body_text = raw_clean

    if is_pub_bias:
        body_text = re.sub(
            r'^(?:◄\s*)?\*?\*?شفافیت معرفتی پیرامون سوگیری انتشار(?:\s*\(Publication Bias\))?:?\*?\*?:?\s*',
            '',
            raw_clean,
        ).strip()
        if not body_text:
            body_text = raw_clean
        prefix_label = "◄ شفافیت معرفتی پیرامون سوگیری انتشار (Publication Bias): "
    else:
        m_bold = re.match(r'^(?:◄\s*)?\*\*([^*]+?)\*\*:?\s*(.+)$', raw_clean)
        m_arrow = re.match(r'^◄\s*([^:]+):\s*(.+)$', raw_clean)
        if m_bold:
            prefix_label = f"◄ {m_bold.group(1).strip().rstrip(':')}: "
            body_text = m_bold.group(2).strip()
        elif m_arrow:
            prefix_label = f"◄ {m_arrow.group(1).strip()}: "
            body_text = m_arrow.group(2).strip()
        else:
            prefix_label = "◄ یادداشت روش‌شناختی: "

    p = doc.add_paragraph()
    apply_rtl_justify(p, space_before=5, space_after=5)
    pPr = p._p.get_or_add_pPr()
    pBdr = parse_xml(f'''<w:pBdr {nsdecls("w")}>
        <w:right w:val="single" w:sz="24" w:space="12" w:color="0D5C75"/>
    </w:pBdr>''')
    pPr.append(pBdr)
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F0F4F8"/>'))
    add_r(p, prefix_label, font_name="Dubai", size_pt=10.5, bold=True, color_rgb=(0x0D, 0x5C, 0x75))
    add_formatted_bidi_text(p, body_text, font_name="Dubai", size_pt=10, default_italic=True, color_rgb=(0x2D, 0x37, 0x48))
    return p

def add_formula_box(doc, formula_text, explanation=None):
    """Inserts math equation using native OMML or fallback formula box."""
    omml_elem = latex_to_omml_element(formula_text)
    if omml_elem is not None:
        p = doc.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        jc = parse_xml(f'<w:jc {nsdecls("w")} w:val="center"/>')
        spacing = parse_xml(f'<w:spacing {nsdecls("w")} w:before="100" w:after="80"/>')
        pPr.append(spacing)
        pPr.append(jc)
        p._p.append(omml_elem)
        if explanation:
            p_exp = doc.add_paragraph()
            apply_rtl_right(p_exp, space_before=1, space_after=4)
            add_r(p_exp, explanation, font_name="Dubai", size_pt=9.5, italic=True, color_rgb=(0x4A, 0x55, 0x68))
        return p

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:bidi {nsdecls("w")}/>'))
    pPr.append(parse_xml(f'<w:jc {nsdecls("w")} w:val="center"/>'))
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8F9FA"/>'))
    pBdr = parse_xml(f'''<w:pBdr {nsdecls("w")}>
        <w:top w:val="single" w:sz="4" w:space="4" w:color="CBD5E0"/>
        <w:left w:val="single" w:sz="4" w:space="4" w:color="CBD5E0"/>
        <w:bottom w:val="single" w:sz="4" w:space="4" w:color="CBD5E0"/>
        <w:right w:val="single" w:sz="24" w:space="8" w:color="1A365D"/>
    </w:pBdr>''')
    pPr.append(pBdr)

    if NativeOmmlMathEngine is not None:
        try:
            NativeOmmlMathEngine.insert_math_into_paragraph(p, formula_text, is_display=True)
            return p
        except Exception:
            pass

    run = p.add_run(formula_text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(11)
    run.bold = True
    run.font.color.rgb = RGBColor(0x1A, 0x20, 0x2C)
    return p

def add_ref_item(doc, text):
    """English or Persian reference item with clean hanging indent."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.15

    has_persian_letters = any('\u0620' <= c <= '\u06EF' or c in ('\u067E', '\u0686', '\u0698', '\u06AF', '\u06A9', '\u06CC') for c in text)
    if has_persian_letters:
        apply_rtl_justify(p, space_before=2, space_after=3, line_spacing=1.15)
        add_formatted_bidi_text(p, text, font_name="Dubai", size_pt=10, color_rgb=(0x2D, 0x37, 0x48))
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pPr = p._p.get_or_add_pPr()
        bidi = pPr.find(qn('w:bidi'))
        if bidi is None:
            pPr.append(parse_xml(f'<w:bidi {nsdecls("w")} w:val="0"/>'))
        else:
            bidi.set(qn('w:val'), '0')
        fa_to_en = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
        clean_ref_text = text.translate(fa_to_en)
        ref_segs = re.split(r'(\*\*.*?\*\*|(?<![A-Za-z0-9])\*[^\*\n]+?\*(?![A-Za-z0-9]))', clean_ref_text)
        for seg in ref_segs:
            if not seg:
                continue
            b_ref, it_ref, seg_txt = False, False, seg
            if seg.startswith('**') and seg.endswith('**') and len(seg) >= 4:
                b_ref, seg_txt = True, seg[2:-2]
            elif seg.startswith('*') and seg.endswith('*') and len(seg) >= 2:
                it_ref, seg_txt = True, seg[1:-1]
            add_r(p, seg_txt, font_name="Times New Roman", size_pt=9.5, bold=b_ref, italic=it_ref, color_rgb=(0x2D, 0x37, 0x48), is_rtl=False)
    return p

def is_table_separator(line: str) -> bool:
    clean = line.strip()
    if not clean or not clean.startswith('|'):
        return False
    inner = clean.strip('|')
    parts = [p.strip() for p in inner.split('|')]
    return bool(parts) and all(bool(re.match(r'^:?-+:?$', p)) for p in parts)

def render_styled_table(doc, table_lines):
    """Publication-grade table with navy header, zebra striping, cantSplit, and tblHeader."""
    rows = []
    for line in table_lines:
        line_clean = line.strip()
        if not line_clean or is_table_separator(line_clean):
            continue
        cells = [c.strip() for c in line_clean.split('|')[1:-1]]
        if cells:
            rows.append(cells)

    if not rows:
        return

    num_rows = len(rows)
    num_cols = len(rows[0])
    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    tblPr = table._tbl.tblPr
    tblPr.append(parse_xml(f'<w:bidiVisual {nsdecls("w")}/>'))
    tblBorders = parse_xml(f'<w:tblBorders {nsdecls("w")}><w:top w:val="single" w:sz="8" w:color="1A365D"/><w:bottom w:val="single" w:sz="12" w:color="1A365D"/><w:insideH w:val="single" w:sz="4" w:color="E2E8F0"/><w:insideV w:val="none"/><w:left w:val="none"/><w:right w:val="none"/></w:tblBorders>')
    tblPr.append(tblBorders)

    for r_idx, row_data in enumerate(rows):
        is_header = (r_idx == 0)
        tr = table.rows[r_idx]._tr
        trPr = tr.get_or_add_trPr()
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

        for c_idx, cell_value in enumerate(row_data):
            if c_idx < len(table.rows[r_idx].cells):
                cell = table.cell(r_idx, c_idx)
                cell.text = ""
                p = cell.paragraphs[0]

                if is_header:
                    set_cell_shading(cell, "1A365D")
                    set_cell_margins(cell, top=80, bottom=80, left=80, right=80)
                    apply_rtl_center(p, space_before=2, space_after=2, line_spacing=1.15)
                    add_formatted_bidi_text(p, cell_value, font_name="Dubai", size_pt=9.5, default_bold=True, color_rgb=(0xFF, 0xFF, 0xFF))
                else:
                    bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
                    set_cell_shading(cell, bg)
                    set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
                    align_fn = apply_rtl_center if c_idx == 0 else apply_rtl_right
                    align_fn(p, space_before=2, space_after=2, line_spacing=1.15)
                    if "■" in cell_value or "●" in cell_value:
                        add_r(p, "●", font_name="Dubai", size_pt=10, bold=True, color_rgb=(0x2B, 0x6C, 0xB0))
                    else:
                        add_formatted_bidi_text(p, cell_value, font_name="Dubai", size_pt=9.0, default_bold=False, color_rgb=(0x2D, 0x37, 0x48))

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

_ARCHETYPE_COVER_MAP: Dict[str, Dict[str, str]] = {
    "narrative_review": {
        "archetype_label": "مرور روایتی ساختاریافته و سنتز شواهد (Narrative Review)",
        "appraisal_framework": "ارزیابی کیفی مقالات مرور روایتی بر مبنای مقیاس بین‌المللی SANRA",
    },
    "scoping_review": {
        "archetype_label": "مرور دامنه‌ای نقادانه و سنتز شواهد (PRISMA-ScR & JBI Framework)",
        "appraisal_framework": "عدم ارزیابی ریسک سوگیری فردی به دلیل ماهیت نگاشت شواهد (مطابق راهنمای رسمی PRISMA-ScR و JBI)",
    },
    "usability": {
        "archetype_label": "ارزیابی کاربردپذیری و سلامت دیجیتال (Nielsen-Landauer & SUS)",
        "appraisal_framework": "ممیزی اکتشافی کاربردپذیری نیلسن (Nielsen Heuristics) و مقیاس استاندارد SUS",
    },
    "health_systems": {
        "archetype_label": "پژوهش نظام سلامت و اقتصاد سلامت (WHO WHS & NHA)",
        "appraisal_framework": "گایدلاین مشاهده‌ای STROBE و مقیاس ارزیابی کیفیت نیوکاسل-اتاوا (NOS)",
    },
    "epidemiological": {
        "archetype_label": "مطالعه اپیدمیولوژیک و همه‌گیرشناسی تحلیلی (STROBE Framework)",
        "appraisal_framework": "گایدلاین بین‌المللی STROBE و مقیاس ریسک سوگیری نیوکاسل-اتاوا (NOS)",
    },
    "clinical_rct": {
        "archetype_label": "کارآزمایی بالینی تصادفی‌سازی‌شده (CONSORT 2010 Clinical Trial)",
        "appraisal_framework": "ابزار ریسک سوگیری ککرین نسخه ۲ (Cochrane RoB-2) و استاندارد CONSORT 2010",
    },
    "diagnostic": {
        "archetype_label": "مطالعه دقت تشخیصی و نشانگر زیستی (STARD 2015 Diagnostic)",
        "appraisal_framework": "ابزار ارزیابی ریسک سوگیری مطالعات تشخیصی (QUADAS-2) و گایدلاین STARD 2015",
    },
    "in_vivo": {
        "archetype_label": "مطالعه تجربی درون‌تنی مدل حیوانی (ARRIVE 2.0 In Vivo)",
        "appraisal_framework": "ابزار ریسک سوگیری مطالعات حیوانی SYRCLE و گایدلاین بین‌المللی ARRIVE 2.0",
    },
    "in_vitro": {
        "archetype_label": "مطالعه تجربی برون‌تن سلولی و مولکولی (OECD GCCP & MIQE)",
        "appraisal_framework": "ابزار کیفی مطالعات سلولی ToxRTool / NTP OHAT و استاندارد زیست‌فناوری آزمایشگاهی",
    },
    "unknown": {
        "archetype_label": "طرح پژوهشی علوم پزشکی منطبق با چارچوب سامانه پژوهشیار",
        "appraisal_framework": "چارچوب ممیزی علمی و بیواستاتیک متناسب با طراحی مطالعه",
    },
}


def _truncate_word_safe(text: str, max_len: int = 110) -> str:
    """Truncates text cleanly on a word boundary without cutting mid-word."""
    clean = re.sub(r'\s+', ' ', str(text or "")).strip()
    if len(clean) <= max_len:
        return clean
    cut = clean[:max_len].rsplit(' ', 1)[0].strip()
    if not cut:
        cut = clean[:max_len].strip()
    return cut + "..."


def _clean_cover_location(text: str, max_len: int = 220) -> str:
    """Normalizes cover-page study_location without ever appending ellipsis ('...' / '…')."""
    clean = re.sub(r'\s+', ' ', str(text or "")).strip()
    clean = re.sub(r'^[*▪•\-\s]+', '', clean).replace("**", "").strip()
    clean = re.sub(r'(?:\.\.\.|…)+$', '', clean).strip()
    if len(clean) <= max_len:
        return clean
    window = clean[:max_len]
    for delim in ("؛", ";", "—", "-", "،", ","):
        pos = window.rfind(delim)
        if pos >= max_len // 3:
            trimmed = window[:pos].strip().rstrip("؛;—-،,")
            if trimmed:
                return trimmed
    cut = window.rsplit(" ", 1)[0].strip()
    return cut if cut else window.strip()


def extract_proposal_metadata(md_text: str) -> Dict[str, str]:
    """Extracts cover-page metadata dynamically from proposal Markdown via core_policies."""
    from core_policies import classify_study_archetype, parse_proposal_sections

    sections = parse_proposal_sections(md_text)
    sec1 = sections.get(1, "")

    fa_title = ""
    en_title = ""
    if sec1:
        m_fa = re.search(
            r"(?:عنوان\s*فارسی(?:\s*\([^\)]*\))?\s*:?\s*\**\s*(?:\r?\n)*)\s*([^\n]+)",
            sec1,
            re.IGNORECASE,
        )
        if m_fa:
            fa_title = re.sub(r'^[*▪•\-\s]+|\**$', '', m_fa.group(1)).strip()

        m_en = re.search(
            r"(?:عنوان\s*انگلیسی(?:\s*\([^\)]*\))?\s*:?\s*\**\s*(?:\r?\n)*)\s*([A-Za-z0-9][^\n]+)",
            sec1,
            re.IGNORECASE,
        )
        if m_en:
            en_title = re.sub(r'^[*▪•\-\s]+|\**$', '', m_en.group(1)).strip()

        if not fa_title:
            for sline in sec1.splitlines():
                clean_l = re.sub(r'^[*▪•\-\s]+', '', sline).strip()
                if clean_l and "عنوان" not in clean_l and not re.match(r'^[A-Za-z]', clean_l):
                    fa_title = clean_l
                    break

    if not fa_title:
        m_h1 = re.search(r'^#\s+(.+)$', md_text, re.MULTILINE)
        if m_h1:
            cand = m_h1.group(1).strip()
            if not cand.startswith("پروپوزال طرح تحقیقاتی دانشگاهی"):
                fa_title = cand

    sec_for_type = dict(sections)
    if len(sections) <= 15 and 14 in sec_for_type and re.search(
        r'(?:^|\n)##?\s*(?:14|۱۴)[\.\-:]?\s*(?:منابع|فهرست\s*منابع|references)',
        md_text,
        re.IGNORECASE,
    ):
        sec_for_type.pop(14, None)

    archetype = classify_study_archetype(md_text if not sec_for_type else "", sections=sec_for_type)
    if archetype == "unknown":
        archetype = classify_study_archetype(md_text)
    arch_info = _ARCHETYPE_COVER_MAP.get(archetype, _ARCHETYPE_COVER_MAP["unknown"])

    probe_domain = f"{fa_title} {en_title} {sections.get(2, '')[:500]}".lower()
    if archetype == "health_systems" or any(k in probe_domain for k in ("هزینه‌های کمرشکن", "اقتصاد سلامت", "نظام سلامت", "سیاست‌گذاری", "kakwani", "catastrophic health")):
        domain_label = "سیاست‌گذاری سلامت، اپیدمیولوژی و اقتصاد سلامت"
    elif archetype == "usability" or any(k in probe_domain for k in ("کاربردپذیری", "سلامت دیجیتال", "اپلیکیشن", "رابط کاربری", "usability", "mhealth")):
        domain_label = "انفورماتیک پزشکی، سلامت دیجیتال و مهندسی فاکتورهای انسانی"
    elif any(k in probe_domain for k in ("ویروس", "واکسن", "پاتوژن", "عفون", "viral", "vaccine", "infection")):
        domain_label = "میکروب‌شناسی پزشکی، ایمونولوژی و بیماری‌های عفونی"
    elif any(k in probe_domain for k in ("سرطان", "تومور", "نئوپلاسم", "کارسینوما", "انکولوژی", "cancer", "neoplasm", "tumor")):
        domain_label = "انکولوژی، فارماکولوژی و علوم زیست‌پزشکی"
    elif any(k in probe_domain for k in ("قلب", "عروق", "پرفشاری", "فشار خون", "cardio", "heart", "hypertension")):
        domain_label = "بیماری‌های قلب و عروق، پزشکی بالینی و فیزیوپاتولوژی"
    elif any(k in probe_domain for k in ("مغز", "اعصاب", "آلزایمر", "پارکینسون", "neuro", "brain", "cognitive")):
        domain_label = "علوم اعصاب، نورولوژی بالینی و شناختی"
    elif any(k in probe_domain for k in ("دیابت", "انسولین", "غدد", "diabetes", "endocrine", "metabolic")):
        domain_label = "بیماری‌های غدد درون‌ریز، متابولیسم و علوم بالینی"
    else:
        domain_label = "علوم پزشکی، بالینی و بهداشت عمومی"

    sec16 = sections.get(16, "")
    study_location = "مرکز تحقیقات و واحدهای مجری دانشگاه علوم پزشکی"
    if sec16:
        for loc_line in sec16.splitlines():
            clean_loc = re.sub(r'^[*▪•\-\s]+', '', loc_line).replace("**", "").strip()
            if clean_loc and len(clean_loc) > 8 and not clean_loc.startswith("<!--"):
                first_sent = re.split(r'[\.\n]', clean_loc)[0].strip()
                study_location = _clean_cover_location(first_sent, max_len=220)
                break

    sec_cnt = len(sections)
    if sec_cnt >= 20 or sec_cnt == 0:
        sections_count_label = "۲۸ بخش منطبق بر شیوه‌نامه وزارت بهداشت"
    else:
        sections_count_label = f"ساختار {sec_cnt} بخشی پژوهشیار (منطبق بر شیوه‌نامه وزارت بهداشت)"

    return {
        "fa_title": fa_title,
        "english_title": en_title,
        "project_category": "پیشنهاد طرح پژوهشی دانشگاهی",
        "archetype_key": archetype,
        "archetype_label": arch_info["archetype_label"],
        "domain_label": domain_label,
        "study_location": study_location,
        "appraisal_framework": arch_info["appraisal_framework"],
        "sections_count_label": sections_count_label,
    }


def render_official_cover_page(
    doc,
    main_title: str,
    english_title: Optional[str] = None,
    meta_info: Optional[Dict[str, str]] = None,
):
    """Generates the official Pajooheshyar cover page with national medical research header, title card, and dynamic protocol metadata."""
    meta = dict(meta_info or {})
    effective_fa_title = main_title
    if meta.get("fa_title") and (not effective_fa_title or effective_fa_title.startswith("پروپوزال طرح تحقیقاتی دانشگاهی")):
        effective_fa_title = meta["fa_title"]
    effective_en_title = english_title or meta.get("english_title") or ""

    p_gov = doc.add_paragraph()
    apply_rtl_center(p_gov, space_before=4, space_after=1)
    add_r(p_gov, "جمهوری اسلامی ایران", font_name="Dubai", size_pt=11.0, bold=True, color_rgb=(0x4A, 0x55, 0x68))

    p_min = doc.add_paragraph()
    apply_rtl_center(p_min, space_before=0, space_after=1)
    add_r(p_min, "وزارت بهداشت، درمان و آموزش پزشکی", font_name="Dubai", size_pt=13.0, bold=True, color_rgb=(0x1A, 0x36, 0x5D))

    p_sub = doc.add_paragraph()
    apply_rtl_center(p_sub, space_before=0, space_after=4)
    add_r(p_sub, "معاونت تحقیقات و فناوری — سامانه ملی پژوهشیار", font_name="Dubai", size_pt=11.0, bold=True, color_rgb=(0x0D, 0x5C, 0x75))

    p_form = doc.add_paragraph()
    apply_rtl_center(p_form, space_before=0, space_after=6)
    add_r(p_form, "فرم رسمی پیشنهاد طرح پژوهشی (پروپوزال تحقیقاتی ۲۸ بخشی)", font_name="Dubai", size_pt=10.5, bold=True, color_rgb=(0x74, 0x2A, 0x2A))

    t_box = doc.add_table(rows=1, cols=1)
    t_box.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_box._tbl.tblPr.append(parse_xml(f'<w:bidiVisual {nsdecls("w")}/>'))
    t_box.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
    cell_t = t_box.cell(0, 0)
    cell_t.width = Inches(6.8)
    set_cell_shading(cell_t, "F8FAFC")
    set_cell_margins(cell_t, top=100, bottom=100, left=140, right=140)

    tcPr_t = cell_t._tc.get_or_add_tcPr()
    tcPr_t.append(parse_xml(f'<w:tcBorders {nsdecls("w")}><w:top w:val="single" w:sz="6" w:color="CBD5E0"/><w:left w:val="single" w:sz="6" w:color="CBD5E0"/><w:bottom w:val="single" w:sz="6" w:color="CBD5E0"/><w:right w:val="single" w:sz="36" w:color="1A365D"/></w:tcBorders>'))

    pt1 = cell_t.paragraphs[0]
    apply_rtl_center(pt1, space_before=2, space_after=2)
    add_r(pt1, "عنوان رسمی پیشنهاد طرح پژوهشی", font_name="Dubai", size_pt=10.5, bold=True, color_rgb=(0x0D, 0x5C, 0x75))

    pt2 = cell_t.add_paragraph()
    apply_rtl_center(pt2, space_before=2, space_after=4)
    add_r(pt2, effective_fa_title, font_name="Dubai", size_pt=11.5, bold=True, color_rgb=(0x1A, 0x20, 0x2C))

    if effective_en_title:
        pt3 = cell_t.add_paragraph()
        pt3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pt3.paragraph_format.space_before = Pt(2)
        pt3.paragraph_format.space_after = Pt(2)
        add_r(pt3, effective_en_title, font_name="Times New Roman", size_pt=9.5, italic=True, color_rgb=(0x4A, 0x55, 0x68), is_rtl=False)

    p_thdr = doc.add_paragraph()
    apply_rtl_right(p_thdr, space_before=8, space_after=4)
    add_r(p_thdr, "مشخصات و متادیتای ساختاری طرح در سامانه پژوهشیار:", font_name="Dubai", size_pt=10, bold=True, color_rgb=(0x1A, 0x36, 0x5D))

    meta_headers = ["شاخص متدولوژیک و اجرایی", "مشخصات و استاندارد پیشنهاد طرح"]
    meta_rows = [
        ["نوع طرح پژوهشی", meta.get("project_category", "پیشنهاد طرح پژوهشی دانشگاهی")],
        ["نوع و طراحی مطالعه", meta.get("archetype_label", _ARCHETYPE_COVER_MAP["unknown"]["archetype_label"])],
        ["حوزه تخصصی و گرایش", meta.get("domain_label", "علوم پزشکی، بالینی و بهداشت عمومی")],
        ["محل اجرای پژوهش", meta.get("study_location", "مرکز تحقیقات و واحدهای مجری دانشگاه علوم پزشکی")],
        ["چارچوب ارزیابی نقادانه", meta.get("appraisal_framework", _ARCHETYPE_COVER_MAP["unknown"]["appraisal_framework"])],
        ["ساختار بخش‌های رسمی", meta.get("sections_count_label", "۲۸ بخش منطبق بر شیوه‌نامه وزارت بهداشت")]
    ]

    t_meta = doc.add_table(rows=len(meta_rows) + 1, cols=2)
    t_meta.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_meta._tbl.tblPr.append(parse_xml(f'<w:bidiVisual {nsdecls("w")}/>'))
    t_meta.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for _mr in t_meta.rows:
        _mr._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    col_w_meta = [Inches(2.4), Inches(4.4)]
    for c_i, h_text in enumerate(meta_headers):
        cell = t_meta.cell(0, c_i)
        cell.text = ""
        cell.width = col_w_meta[c_i]
        set_cell_shading(cell, "1A365D")
        set_cell_margins(cell, top=80, bottom=80, left=80, right=80)
        p = cell.paragraphs[0]
        apply_rtl_center(p, space_before=2, space_after=2)
        add_r(p, h_text, font_name="Dubai", size_pt=9.5, bold=True, color_rgb=(0xFF, 0xFF, 0xFF))

    for r_i, r_vals in enumerate(meta_rows):
        bg = "F8FAFC" if r_i % 2 == 1 else "FFFFFF"
        for c_i, val in enumerate(r_vals):
            cell = t_meta.cell(r_i + 1, c_i)
            cell.text = ""
            cell.width = col_w_meta[c_i]
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=60, bottom=60, left=80, right=80)
            p = cell.paragraphs[0]
            align_fn = apply_rtl_center if c_i == 0 else apply_rtl_right
            align_fn(p, space_before=2, space_after=2)
            add_r(p, val, font_name="Dubai", size_pt=9, bold=(c_i == 0), color_rgb=(0x2D, 0x37, 0x48))

    doc.add_page_break()

def build_proposal_docx(md_path: str, output_docx_path: str, font_name: str = "Dubai", meta_info: Optional[Dict[str, str]] = None):
    doc = Document()

    for s in doc.sections:
        s.page_width = Inches(8.27)
        s.page_height = Inches(11.69)
        s.top_margin = Inches(0.8)
        s.bottom_margin = Inches(0.8)
        s.left_margin = Inches(0.8)
        s.right_margin = Inches(0.8)
        s._sectPr.append(parse_xml(f'<w:bidi {nsdecls("w")}/>'))
        s._sectPr.append(parse_xml(f'<w:rtlGutter {nsdecls("w")}/>'))
        s.different_first_page_header_footer = True

        hp = s.header.paragraphs[0]
        apply_rtl_right(hp, space_before=0, space_after=0)
        add_r(hp, "پیشنهاد طرح پژوهشی دانشگاهی | شیوه‌نامه رسمی وزارت بهداشت", font_name=font_name, size_pt=8.5, color_rgb=(0x71, 0x80, 0x96))

        fp = s.footer.paragraphs[0]
        apply_rtl_center(fp, space_before=0, space_after=0)
        add_r(fp, "سند رسمی پروپوزال پژوهشی — سامانه پژوهشیار", font_name=font_name, size_pt=8.5, color_rgb=(0xA0, 0xAE, 0xC0))

    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()

    resolved_meta = extract_proposal_metadata(md_text)
    # Sibling PROPOSAL_SPEC.json / PROPOSAL_RESEARCH_DOSSIER.json lookup + explicit key normalization
    md_dir = os.path.dirname(os.path.abspath(md_path))
    spec_override: Dict[str, Any] = {}
    for sib_name in ("PROPOSAL_RESEARCH_DOSSIER.json", "PROPOSAL_SPEC.json"):
        sib_path = os.path.join(md_dir, sib_name)
        if os.path.exists(sib_path):
            try:
                with open(sib_path, "r", encoding="utf-8") as sf:
                    sib_data = json.load(sf)
                if isinstance(sib_data, dict):
                    spec_override.update(sib_data)
            except Exception:
                pass
    if meta_info:
        spec_override.update({k: v for k, v in meta_info.items() if v is not None})

    def _apply_cover_overrides(src: Dict[str, Any]):
        from core_policies import _normalize_explicit_archetype_token
        for k in ("title_en", "english_title", "research_title_en", "title_fa", "fa_title", "university", "department"):
            if src.get(k):
                resolved_meta[k] = str(src[k])
        if src.get("title_fa") and not resolved_meta.get("fa_title"):
            resolved_meta["fa_title"] = str(src["title_fa"])
        if src.get("research_title_en") and not resolved_meta.get("english_title"):
            resolved_meta["english_title"] = str(src["research_title_en"])
        if src.get("title_en") and not resolved_meta.get("english_title"):
            resolved_meta["english_title"] = str(src["title_en"])
        raw_arch = src.get("study_family") or src.get("archetype_key") or src.get("archetype") or src.get("framework") or src.get("study_type")
        if raw_arch:
            arch_key = _normalize_explicit_archetype_token(str(raw_arch))
            if arch_key and arch_key in _ARCHETYPE_COVER_MAP:
                resolved_meta["archetype_key"] = arch_key
                resolved_meta["archetype_label"] = _ARCHETYPE_COVER_MAP[arch_key]["archetype_label"]
                resolved_meta["appraisal_framework"] = _ARCHETYPE_COVER_MAP[arch_key]["appraisal_framework"]
        for src_k, dst_k in [
            ("project_category", "project_category"),
            ("project_type", "project_category"),
            ("archetype_label", "archetype_label"),
            ("appraisal_framework", "appraisal_framework"),
            ("domain_label", "domain_label"),
            ("study_location", "study_location"),
            ("research_setting", "study_location"),
            ("setting", "study_location"),
            ("location", "study_location"),
        ]:
            if src.get(src_k):
                val_str = str(src[src_k]).strip()
                resolved_meta[dst_k] = _clean_cover_location(val_str, max_len=220) if dst_k == "study_location" else val_str

    if spec_override:
        _apply_cover_overrides(spec_override)

    lines = md_text.splitlines()

    # Determine if this is a full research proposal requiring official cover page and blue heading rules
    has_sec1 = any(re.match(r'^##\s+(?:۱|1)\.', l.strip()) for l in lines)
    is_full_proposal = len(lines) >= 15 or has_sec1

    in_table = False
    table_lines = []
    in_math_block = False
    math_block_lines = []
    math_block_end = "$$"
    in_callout = False
    callout_lines = []
    is_refs = False
    cover_rendered = False

    for line in lines:
        stripped = line.strip()

        if in_math_block:
            if stripped.endswith(math_block_end):
                tail = stripped[:-len(math_block_end)].strip()
                if tail:
                    math_block_lines.append(tail)
                add_formula_box(doc, " ".join(math_block_lines).strip())
                math_block_lines = []
                in_math_block = False
            else:
                math_block_lines.append(stripped)
            continue

        if stripped in ("$$", r"\[") or (stripped.startswith('$$') and not stripped.endswith('$$')) or (stripped.startswith(r'\[') and not stripped.endswith(r'\]')):
            if in_callout and callout_lines:
                add_callout_box(doc, "\n".join(callout_lines))
                callout_lines = []
                in_callout = False
            if in_table and table_lines:
                render_styled_table(doc, table_lines)
                table_lines = []
                in_table = False
            in_math_block = True
            math_block_end = "$$" if stripped.startswith('$$') else r"\]"
            first_part = "" if stripped in ("$$", r"\[") else stripped[2:].strip()
            math_block_lines = [first_part] if first_part else []
            continue

        if stripped.startswith('>'):
            if in_table and table_lines:
                render_styled_table(doc, table_lines)
                table_lines = []
                in_table = False
            in_callout = True
            callout_lines.append(stripped)
            continue
        elif in_callout:
            add_callout_box(doc, "\n".join(callout_lines))
            callout_lines = []
            in_callout = False

        if stripped.startswith('|') and stripped.endswith('|'):
            in_table = True
            table_lines.append(stripped)
            continue
        elif in_table:
            render_styled_table(doc, table_lines)
            table_lines = []
            in_table = False

        if not stripped or stripped == '---':
            continue

        if re.match(r'^#{1,2}\s*(?:بخش\s*)?(?:(?:۱۴|14)|(?:۲۸|28))[\.\:\-\s]+.*منابع', stripped):
            is_refs = True

        if stripped.startswith('# '):
            title_text = stripped[2:].strip()
            if is_full_proposal and not cover_rendered:
                render_official_cover_page(
                    doc,
                    title_text,
                    english_title=resolved_meta.get("english_title"),
                    meta_info=resolved_meta,
                )
                cover_rendered = True
            else:
                add_title(doc, title_text)
            continue
        elif stripped.startswith('## '):
            if is_full_proposal and not cover_rendered:
                render_official_cover_page(
                    doc,
                    resolved_meta.get("fa_title") or "پروپوزال طرح تحقیقاتی دانشگاهی",
                    english_title=resolved_meta.get("english_title"),
                    meta_info=resolved_meta,
                )
                cover_rendered = True
            h1_text = stripped[3:].strip()
            add_h1(doc, h1_text, with_blue_line=is_full_proposal)
            continue
        elif stripped.startswith('### '):
            add_h2(doc, stripped[4:].strip())
            continue
        elif stripped.startswith('#### '):
            add_h3(doc, stripped[5:].strip())
            continue
        elif is_refs and (re.match(r'^\d+\.\s+', stripped) or re.match(r'^\[\d+\]\s*', stripped)):
            add_ref_item(doc, stripped)
            continue

        is_formula_line = (
            (stripped.startswith('$$') and stripped.endswith('$$') and len(stripped) > 4) or
            (stripped.startswith(r'\[') and stripped.endswith(r'\]')) or
            (stripped.startswith('$') and stripped.endswith('$') and stripped.count('$') == 2 and len(stripped) > 2 and ('=' in stripped or r'\frac' in stripped)) or
            stripped.startswith('Growth Inhibition (%) =') or
            stripped.startswith('CI =') or
            stripped.startswith('E = N - T') or
            bool(re.match(r'^[nN]\s*=\s*\\frac', stripped))
        )
        if is_formula_line:
            clean_form = stripped
            if clean_form.startswith('$$') and clean_form.endswith('$$'):
                clean_form = clean_form[2:-2].strip()
            elif clean_form.startswith(r'\[') and clean_form.endswith(r'\]'):
                clean_form = clean_form[2:-2].strip()
            elif clean_form.startswith('$') and clean_form.endswith('$'):
                clean_form = clean_form[1:-1].strip()
            add_formula_box(doc, clean_form)
        elif stripped.startswith('* ') or stripped.startswith('- '):
            add_bullet_p(doc, stripped[2:].strip())
        elif re.match(r'^\d+\.\s+', stripped):
            m = re.match(r'^(\d+)\.\s+(.*)', stripped)
            add_numbered_p(doc, m.group(1), m.group(2).strip())
        else:
            add_body_p(doc, stripped)

    if in_callout and callout_lines:
        add_callout_box(doc, "\n".join(callout_lines))
    if in_math_block and math_block_lines:
        add_formula_box(doc, " ".join(math_block_lines).strip())
    if in_table and table_lines:
        render_styled_table(doc, table_lines)

    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tf:
        temp_docx = tf.name
    try:
        doc.save(temp_docx)
        shutil.copy2(temp_docx, output_docx_path)
    finally:
        if os.path.exists(temp_docx):
            try:
                os.remove(temp_docx)
            except Exception:
                pass

    try:
        report = DocxBuilder.inspect_docx_file(output_docx_path, source_md_path=md_path, expected_font=font_name)
        report_path = os.path.join(os.path.dirname(os.path.abspath(output_docx_path)), "DOCX_INSPECTION_REPORT.json")
        with open(report_path, "w", encoding="utf-8") as rf:
            json.dump(report, rf, ensure_ascii=False, indent=2)
    except Exception:
        pass

    print(f"Master Word DOCX successfully generated at: {output_docx_path}", file=sys.stderr)

class DocxBuilder:
    @classmethod
    def build_docx_from_markdown(
        cls,
        md_content_or_path: str,
        output_docx_path: str,
        font_name: str = "Dubai",
        meta_info: Optional[Dict[str, str]] = None,
    ):
        cls.build_docx(md_content_or_path, output_docx_path, font_name=font_name, meta_info=meta_info)

    @classmethod
    def build_docx(
        cls,
        md_content_or_path: str,
        output_docx_path: str,
        font_name: str = "Dubai",
        meta_info: Optional[Dict[str, str]] = None,
    ):
        if os.path.isfile(md_content_or_path):
            build_proposal_docx(md_content_or_path, output_docx_path, font_name=font_name, meta_info=meta_info)
        else:
            with tempfile.NamedTemporaryFile(mode="w", suffix=".md", delete=False, encoding="utf-8") as tf:
                tf.write(md_content_or_path)
                temp_md = tf.name
            try:
                build_proposal_docx(temp_md, output_docx_path, font_name=font_name, meta_info=meta_info)
            finally:
                if os.path.exists(temp_md):
                    os.remove(temp_md)

    @classmethod
    def inspect_docx_file(
        cls,
        docx_path: str,
        source_md_path: Optional[str] = None,
        expected_font: str = "Dubai",
    ) -> Dict[str, Any]:
        if not os.path.exists(docx_path):
            return {"inspection_status": "FILE_NOT_FOUND", "file_exists": False, "verified": False}

        try:
            doc = Document(docx_path)
        except Exception as e:
            return {"inspection_status": "MALFORMED_DOCX", "verified": False, "error": str(e)}

        if len(doc.paragraphs) == 0 and len(doc.tables) == 0:
            return {"inspection_status": "EMPTY_DOCX", "verified": False, "paragraphs_count": 0, "tables_count": 0}

        h1_headings: List[str] = []
        h2_headings: List[str] = []
        h1_numbers: List[int] = []
        has_bidi = False
        has_expected_font = False
        omml_elements_count = 0
        justified_soft_breaks_count = 0
        leaked_latex_tokens: List[str] = []
        leaked_markdown_tokens: List[str] = []

        digits_map = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
        latex_leak_re = re.compile(r'\\(?:frac|sqrt|sum|prod|int|alpha|beta|gamma|sigma|Delta|pm|times|cdot|leq|geq|approx|neq)\b|\$\$|(?<!\\)\$(?!\d)(?![\)\s])[^$\n\u0600-\u06FF]{1,80}\$')
        md_leak_re = re.compile(r'(?:\*\*[^*]+\*\*|^#{1,4}\s+|`[^`\n]+`)')

        for p in doc.paragraphs:
            p_xml = p._p.xml
            if "<w:bidi" in p_xml:
                has_bidi = True
            if f'w:cs="{expected_font}"' in p_xml or f'w:ascii="{expected_font}"' in p_xml:
                has_expected_font = True
            omml_elements_count += p_xml.count("<m:oMath")
            if 'w:val="both"' in p_xml and '<w:br' in p_xml and '<w:br w:type="page"' not in p_xml:
                justified_soft_breaks_count += 1

            p_text = p.text.strip()
            for lm in latex_leak_re.findall(p_text):
                leaked_latex_tokens.append(lm)
            if md_leak_re.search(p_text):
                leaked_markdown_tokens.append(p_text[:60])

            m_h1 = re.match(r'^(?:بخش\s*)?([0-9]{1,2}|[۰-۹]{1,2})[\.\:\-]\s+', p_text)
            is_h1_size = ('w:sz w:val="28"' in p_xml or 'w:szCs w:val="28"' in p_xml or any(r.font.size and r.font.size.pt >= 13.5 for r in p.runs))

            if m_h1 and is_h1_size:
                num_str = m_h1.group(1).translate(digits_map)
                num_val = int(num_str) if num_str.isdigit() else None
                if num_val and 1 <= num_val <= 28:
                    h1_headings.append(p_text)
                    h1_numbers.append(num_val)
            elif re.match(r'^(?:13|۱۳)\-(?:[0-9]{1,2}|[۰-۹]{1,2})\.\s+', p_text):
                h2_headings.append(p_text)

        tables_count = len(doc.tables)
        has_table_headers = False
        all_tables_have_tblHeader = True
        all_rows_have_cantSplit = True
        if tables_count > 0:
            first_tbl = doc.tables[0]
            if len(first_tbl.rows) > 0 and len(first_tbl.rows[0].cells) > 0:
                has_table_headers = True
            for tbl in doc.tables:
                tbl_xml = tbl._tbl.xml
                omml_elements_count += tbl_xml.count("<m:oMath")
                if len(tbl.rows) > 0:
                    # Multi-row data tables require <w:tblHeader/>; 1x1 cover/callout boxes do not
                    if len(tbl.rows) > 1:
                        row0_xml = tbl.rows[0]._tr.xml
                        if "<w:tblHeader" not in row0_xml:
                            all_tables_have_tblHeader = False
                    for r in tbl.rows:
                        if "<w:cantSplit" not in r._tr.xml:
                            all_rows_have_cantSplit = False
                        for cell in r.cells:
                            for cp in cell.paragraphs:
                                cp_text = cp.text.strip()
                                for lm in latex_leak_re.findall(cp_text):
                                    leaked_latex_tokens.append(lm)
                                if md_leak_re.search(cp_text):
                                    leaked_markdown_tokens.append(cp_text[:60])
        else:
            all_tables_have_tblHeader = False
            all_rows_have_cantSplit = False

        source_has_math = False
        if source_md_path and os.path.exists(source_md_path):
            try:
                with open(source_md_path, "r", encoding="utf-8") as smf:
                    src_txt = smf.read()
                source_has_math = bool(re.search(r'\$\$[^$]+\$\$|\\\[[\s\S]+?\\\]|\\(?:frac|sqrt|sum|prod|int)\b', src_txt))
            except Exception:
                pass

        first_page_header_suppressed = all(bool(s.different_first_page_header_footer) for s in doc.sections) if doc.sections else False
        cover_page_present = any(
            any(sig in p.text for sig in ("پروپوزال طرح پژوهشی", "پیشنهاد طرح پژوهشی", "عنوان فارسی", "مشخصات و متادیتای ساختاری طرح"))
            for p in doc.paragraphs[:15]
        )

        cover_metadata_summary: Dict[str, str] = {}
        cover_truncated_fields: List[str] = []
        for tbl in doc.tables[:4]:
            if len(tbl.rows) >= 2 and len(tbl.rows[0].cells) >= 2:
                for row in tbl.rows[1:]:
                    if len(row.cells) >= 2:
                        k_txt = row.cells[0].text.strip()
                        v_txt = row.cells[1].text.strip()
                        if k_txt:
                            cover_metadata_summary[k_txt] = v_txt
                            if v_txt.endswith("...") or v_txt.endswith("…"):
                                cover_truncated_fields.append(k_txt)
                if cover_metadata_summary:
                    break

        premature_approval_re = re.compile(
            r"(?:طرح\s+(?:پژوهشی|تحقیقاتی)\s+مصوب|محل\s+اجرای\s+مصوب|استاندارد\s+مصوب\s+طرح)"
        )
        premature_approval_terms_detected: List[str] = []
        for p in doc.paragraphs[:20]:
            for m in premature_approval_re.findall(p.text):
                if m not in premature_approval_terms_detected:
                    premature_approval_terms_detected.append(m)
        for s in doc.sections:
            for m in premature_approval_re.findall(s.header.paragraphs[0].text if s.header.paragraphs else ""):
                if m not in premature_approval_terms_detected:
                    premature_approval_terms_detected.append(m)
        for k_txt, v_txt in cover_metadata_summary.items():
            for m in premature_approval_re.findall(f"{k_txt} {v_txt}"):
                if m not in premature_approval_terms_detected:
                    premature_approval_terms_detected.append(m)

        is_28_section = (max(h1_numbers) > 14) if h1_numbers else False
        if is_28_section:
            sections_present = len(h1_headings) >= 28
            subsecs_present = True
        else:
            sections_present = len(h1_headings) >= 14
            subsecs_present = len(h2_headings) >= 14

        has_duplicate_h1 = len(h1_numbers) != len(set(h1_numbers))
        is_strictly_ordered = (h1_numbers == sorted(h1_numbers)) if h1_numbers else False

        hard_05_pass = (len(leaked_latex_tokens) == 0) and (omml_elements_count > 0 if source_has_math else True)
        tables_ok = (all_tables_have_tblHeader and all_rows_have_cantSplit) if tables_count > 0 else True
        hard_07_pass = bool(
            has_bidi
            and has_expected_font
            and justified_soft_breaks_count == 0
            and first_page_header_suppressed
            and len(leaked_markdown_tokens) == 0
            and cover_page_present
            and len(cover_truncated_fields) == 0
            and len(premature_approval_terms_detected) == 0
            and tables_ok
        )
        is_valid = bool(
            sections_present
            and subsecs_present
            and has_bidi
            and has_expected_font
            and tables_count >= 1
            and not has_duplicate_h1
            and is_strictly_ordered
            and hard_05_pass
            and hard_07_pass
        )

        issues: List[str] = []
        if has_duplicate_h1:
            issues.append("DUPLICATED_SECTION")
        if not is_strictly_ordered:
            issues.append("WRONG_SECTION_ORDER")
        if not sections_present or not subsecs_present:
            issues.append("MISSING_SECTIONS")
        if len(leaked_latex_tokens) > 0:
            issues.append("LEAKED_LATEX_TOKENS")
        if source_has_math and omml_elements_count == 0:
            issues.append("MISSING_OMML_EQUATIONS")
        if len(leaked_markdown_tokens) > 0:
            issues.append("LEAKED_MARKDOWN_TOKENS")
        if justified_soft_breaks_count > 0:
            issues.append("JUSTIFIED_SOFT_BREAKS")
        if not has_bidi:
            issues.append("MISSING_BIDI_RTL")
        if not has_expected_font:
            issues.append("MISSING_EXPECTED_FONT")
        if not first_page_header_suppressed:
            issues.append("FIRST_PAGE_HEADER_NOT_SUPPRESSED")
        if not cover_page_present:
            issues.append("MISSING_COVER_PAGE")
        if tables_count > 0 and not all_tables_have_tblHeader:
            issues.append("TABLE_MISSING_TBLHEADER")
        if tables_count > 0 and not all_rows_have_cantSplit:
            issues.append("TABLE_ROW_MISSING_CANTSPLIT")
        if len(cover_truncated_fields) > 0:
            issues.append("COVER_TRUNCATED_FIELDS")
        if len(premature_approval_terms_detected) > 0:
            issues.append("PREMATURE_APPROVAL_TERMS")

        status = "INSPECTION_PASSED"
        if not is_valid:
            if has_duplicate_h1:
                status = "DUPLICATED_SECTION_DETECTED"
            elif not is_strictly_ordered:
                status = "WRONG_SECTION_ORDER"
            else:
                status = "STRUCTURAL_DEFECT"

        return {
            "inspection_status": status,
            "docx_path": docx_path,
            "verified": is_valid,
            "paragraphs_count": len(doc.paragraphs),
            "h1_headings_count": len(h1_headings),
            "h1_headings_detected": h1_headings[:15],
            "h1_numbers": h1_numbers,
            "has_duplicate_sections": has_duplicate_h1,
            "is_strictly_ordered": is_strictly_ordered,
            "all_14_sections_present": sections_present,
            "h2_subsections_count": len(h2_headings),
            "sec_13_subsections_present": subsecs_present,
            "tables_count": tables_count,
            "has_table_headers": has_table_headers,
            "openxml_rtl_bidi_detected": has_bidi,
            "dubai_font_detected": has_expected_font,
            "source_has_math": source_has_math,
            "omml_elements_count": omml_elements_count,
            "leaked_latex_tokens": leaked_latex_tokens,
            "leaked_markdown_tokens": leaked_markdown_tokens,
            "justified_soft_breaks_count": justified_soft_breaks_count,
            "all_tables_have_tblHeader": all_tables_have_tblHeader,
            "all_rows_have_cantSplit": all_rows_have_cantSplit,
            "first_page_header_suppressed": first_page_header_suppressed,
            "cover_page_present": cover_page_present,
            "cover_metadata_summary": cover_metadata_summary,
            "cover_truncated_fields": cover_truncated_fields,
            "premature_approval_terms_detected": premature_approval_terms_detected,
            "font_verified": has_expected_font,
            "hard_05_pass": hard_05_pass,
            "hard_07_pass": hard_07_pass,
            "issues": issues
        }

def main():
    parser = argparse.ArgumentParser(description="Master Persian Research Proposal Word Docx Generator")
    parser.add_argument("input_md", help="Path to input Markdown proposal file")
    parser.add_argument("output_docx", help="Path to output Word .docx file")
    parser.add_argument("--font", default="Dubai", help="Persian font name (default: Dubai)")
    parser.add_argument("--spec-file", default="", help="Optional PROPOSAL_SPEC.json metadata file")
    args = parser.parse_args()
    meta_info = None
    if args.spec_file and os.path.exists(args.spec_file):
        try:
            with open(args.spec_file, "r", encoding="utf-8") as sf:
                loaded = json.load(sf)
            if isinstance(loaded, dict):
                meta_info = loaded.get("meta_info") or loaded
        except Exception:
            pass
    build_proposal_docx(args.input_md, args.output_docx, font_name=args.font, meta_info=meta_info)

if __name__ == "__main__":
    main()
