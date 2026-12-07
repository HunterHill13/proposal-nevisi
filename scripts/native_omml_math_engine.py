#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
native_omml_math_engine.py - Office Math Markup Language (OMML) Math Engine
Proposal-Nevisi Engine v14.0 (Layer 4: Formatting & Typesetting)

Converts LaTeX math expressions into Microsoft Word native OMML (<m:oMath> / <m:oMathPara>)
and clean Unicode representations, preventing raw LaTeX syntax leakage ($...$, \\frac, \\sqrt)
into DOCX documents and narrative texts.

100% General-Purpose: Zero hardcoded project subjects.
"""

import re
import xml.etree.ElementTree as ET
from typing import Dict, List, Any, Optional, Tuple

try:
    import latex2mathml.converter
    HAS_LATEX2MATHML = True
except ImportError:
    HAS_LATEX2MATHML = False

from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

class NativeOmmlMathEngine:
    """Converts LaTeX mathematical equations into native OMML XML and clean Unicode."""

    # Unicode Greek and Math Symbol Mappings
    LATEX_TO_UNICODE = {
        r'\alpha': 'α', r'\beta': 'β', r'\gamma': 'γ', r'\delta': 'δ',
        r'\epsilon': 'ε', r'\zeta': 'ζ', r'\eta': 'η', r'\theta': 'θ',
        r'\iota': 'ι', r'\kappa': 'κ', r'\lambda': 'λ', r'\mu': 'μ',
        r'\nu': 'ν', r'\xi': 'ξ', r'\pi': 'π', r'\rho': 'ρ',
        r'\sigma': 'σ', r'\tau': 'τ', r'\upsilon': 'υ', r'\phi': 'φ',
        r'\chi': 'χ', r'\psi': 'ψ', r'\omega': 'ω',
        r'\Gamma': 'Γ', r'\Delta': 'Δ', r'\Theta': 'Θ', r'\Lambda': 'Λ',
        r'\Xi': 'Ξ', r'\Pi': 'Π', r'\Sigma': 'Σ', r'\Phi': 'Φ',
        r'\Psi': 'Ψ', r'\Omega': 'Ω',
        r'\pm': '±', r'\mp': '∓', r'\times': '×', r'\div': '÷',
        r'\cdot': '·', r'\approx': '≈', r'\neq': '≠', r'\ne': '≠',
        r'\le': '≤', r'\leq': '≤', r'\ge': '≥', r'\geq': '≥',
        r'\infty': '∞', r'\partial': '∂', r'\nabla': '∇',
        r'\sum': '∑', r'\prod': '∏', r'\int': '∫',
        r'\in': '∈', r'\notin': '∉', r'\subset': '⊂', r'\subseteq': '⊆',
        r'\rightarrow': '→', r'\leftarrow': '←', r'\leftrightarrow': '↔',
        r'\Rightarrow': '⇒', r'\Leftarrow': '⇐', r'\Leftrightarrow': '⇔',
        r'\implies': '⇒', r'\quad': '  ', r'\qquad': '    ',
        r'\sim': '∼', r'\propto': '∝',
        r'\max': 'max', r'\min': 'min', r'\ln': 'ln', r'\log': 'log', r'\exp': 'exp', r'\%': '%',
        r'\sqrt': '√'
    }

    SUPERSCRIPTS = {
        '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
        '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
        '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
        'n': 'ⁿ', 'i': 'ⁱ'
    }

    SUBSCRIPTS = {
        '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
        '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
        '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
        'a': 'ₐ', 'e': 'ₑ', 'h': 'ₕ', 'i': 'ᵢ', 'j': 'ⱼ',
        'k': 'ₖ', 'l': 'ₗ', 'm': 'ₘ', 'n': 'ₙ', 'o': 'ₒ',
        'p': 'ₚ', 'r': 'ᵣ', 's': 'ₛ', 't': 'ₜ', 'u': 'ᵤ',
        'v': 'ᵥ', 'x': 'ₓ'
    }

    @classmethod
    def strip_latex_delimiters(cls, expr: str) -> Tuple[str, bool]:
        """Strips $, $$, \\[, \\], \\(, \\) and indicates whether it was display math."""
        s = expr.strip()
        is_display = False
        if s.startswith('$$') and s.endswith('$$'):
            return s[2:-2].strip(), True
        if s.startswith(r'\[') and s.endswith(r'\]'):
            return s[2:-2].strip(), True
        if s.startswith('$') and s.endswith('$'):
            return s[1:-1].strip(), False
        if s.startswith(r'\(') and s.endswith(r'\)'):
            return s[2:-2].strip(), False
        return s, is_display

    @classmethod
    def _extract_braced_arg(cls, s: str, start_idx: int) -> Tuple[Optional[str], int]:
        """Extracts content inside matching braces { ... } supporting arbitrary nesting."""
        if start_idx >= len(s) or s[start_idx] != '{':
            return None, start_idx
        depth = 0
        for i in range(start_idx, len(s)):
            if s[i] == '{':
                depth += 1
            elif s[i] == '}':
                depth -= 1
                if depth == 0:
                    return s[start_idx + 1:i], i + 1
        return None, start_idx

    @classmethod
    def _replace_fractions_unicode(cls, text: str) -> str:
        """Recursively translates nested \\frac{a}{b} -> (a / b) from inside out."""
        while True:
            idx = text.rfind(r'\frac')
            if idx == -1:
                break
            arg1_start = text.find('{', idx + 5)
            if arg1_start == -1 or text[idx + 5:arg1_start].strip() != '':
                # Handle unbraced fraction e.g. \frac 1 2
                break
            arg1, next_pos = cls._extract_braced_arg(text, arg1_start)
            if arg1 is None:
                break
            arg2_start = text.find('{', next_pos)
            if arg2_start == -1 or text[next_pos:arg2_start].strip() != '':
                break
            arg2, end_pos = cls._extract_braced_arg(text, arg2_start)
            if arg2 is None:
                break
            replacement = f'({arg1} / {arg2})'
            text = text[:idx] + replacement + text[end_pos:]
        return text

    @classmethod
    def _replace_sqrts_unicode(cls, text: str) -> str:
        """Recursively translates nested \\sqrt[n]{x} and \\sqrt{x} from inside out."""
        while True:
            idx = text.rfind(r'\sqrt')
            if idx == -1:
                break
            p = idx + 5
            while p < len(text) and text[p].isspace():
                p += 1
            deg_str = ""
            if p < len(text) and text[p] == '[':
                close_br = text.find(']', p + 1)
                if close_br != -1:
                    deg_str = text[p + 1:close_br].strip()
                    p = close_br + 1
                    while p < len(text) and text[p].isspace():
                        p += 1
            if p >= len(text) or text[p] != '{':
                m = re.match(r'\s*([0-9a-zA-Z])', text[p:])
                if m:
                    replacement = f'{deg_str}√({m.group(1)})' if deg_str else f'√({m.group(1)})'
                    text = text[:idx] + replacement + text[p + len(m.group(0)):]
                    continue
                break
            arg, end_pos = cls._extract_braced_arg(text, p)
            if arg is None:
                break
            replacement = f'{deg_str}√({arg})' if deg_str else f'√({arg})'
            text = text[:idx] + replacement + text[end_pos:]
        return text

    @classmethod
    def convert_latex_to_unicode(cls, latex_expr: str) -> str:
        """
        Translates a LaTeX expression into a clean, human-readable Unicode representation.
        Zero raw backslashes, braces, or command names (frac, sqrt, bar, hat) remain.
        """
        clean, _ = cls.strip_latex_delimiters(latex_expr)

        # 0. Unwrap sizing commands and \text{...} / \mathrm{...} / \mathbf{...}
        clean = re.sub(r'\\(?:left|right|big|Big|bigg|Bigg)\b', '', clean)
        clean = re.sub(r'\\(?:text|mathrm|mathbf)\{([^{}]*)\}', r'\1', clean)
        
        # 1. Recursive nested fractions \frac{a}{b} -> (a / b)
        clean = cls._replace_fractions_unicode(clean)

        # 2. Recursive nested square roots \sqrt{x} -> √(x)
        clean = cls._replace_sqrts_unicode(clean)

        # 3. Replace hats and bars / accents
        clean = re.sub(r'\\hat\{([^{}]+)\}', r'\1̂', clean)
        clean = re.sub(r'\\hat\s+([a-zA-Z0-9])', r'\1̂', clean)
        clean = re.sub(r'\\(?:bar|overline)\{([^{}]+)\}', r'\1̄', clean)
        clean = re.sub(r'\\(?:bar|overline)\s+([a-zA-Z0-9])', r'\1̄', clean)
        clean = re.sub(r'\\tilde\{([^{}]+)\}', r'\1̃', clean)
        clean = re.sub(r'\\vec\{([^{}]+)\}', r'\1⃗', clean)
        clean = re.sub(r'\\dot\{([^{}]+)\}', r'\1̇', clean)
        clean = re.sub(r'\\ddot\{([^{}]+)\}', r'\1̈', clean)

        # 4. Command-bounded Greek & Math symbol substitution (longest first)
        for sym in sorted(cls.LATEX_TO_UNICODE.keys(), key=len, reverse=True):
            uni = cls.LATEX_TO_UNICODE[sym]
            if sym.startswith('\\') and sym[-1].isalpha():
                clean = re.sub(re.escape(sym) + r'(?![a-zA-Z])', lambda _m, u=uni: u, clean)
            else:
                clean = clean.replace(sym, uni)

        # 5. Replace superscripts ^2 or ^{...}
        def _sub_sup(m):
            val = m.group(1) or m.group(2)
            return "".join(cls.SUPERSCRIPTS.get(c, c) for c in val)
        clean = re.sub(r'\^\{([^{}]+)\}|\^([0-9a-zA-Z])', _sub_sup, clean)

        # 6. Replace subscripts _1 or _{...}
        def _sub_sub(m):
            val = m.group(1) or m.group(2)
            return "".join(cls.SUBSCRIPTS.get(c, c) for c in val)
        clean = re.sub(r'_\{([^{}]+)\}|_([0-9a-zA-Z])', _sub_sub, clean)

        # 7. Strip residual LaTeX command keywords if any slipped through
        clean = re.sub(r'\\(?:frac|sqrt|bar|overline|hat|tilde|vec|dot|ddot|mathbf|mathrm|text)\b', '', clean)

        # 8. Clean residual braces, backslashes, and extra spaces
        clean = clean.replace('{', '').replace('}', '').replace('\\', '').strip()
        clean = re.sub(r'\s+', ' ', clean)
        return clean

    @classmethod
    def _parse_omml_script_arg(cls, text: str, pos: int) -> Tuple[str, int]:
        """Parses a single subscript/superscript argument ({...} or single char/command) into OMML."""
        n = len(text)
        while pos < n and text[pos].isspace():
            pos += 1
        if pos >= n:
            return "", pos
        if text[pos] == '{':
            arg, end_pos = cls._extract_braced_arg(text, pos)
            if arg is not None:
                return cls._convert_latex_to_omml_body_native(arg), end_pos
        m_cmd = re.match(r'\\[a-zA-Z]+', text[pos:])
        if m_cmd:
            cmd = m_cmd.group(0)
            uni = cls.LATEX_TO_UNICODE.get(cmd, cmd)
            return f'<m:r><m:t>{uni}</m:t></m:r>', pos + len(cmd)
        ch = text[pos]
        esc = '&amp;' if ch == '&' else ('&lt;' if ch == '<' else ('&gt;' if ch == '>' else ch))
        return f'<m:r><m:t>{esc}</m:t></m:r>', pos + 1

    @classmethod
    def _parse_omml_atom(cls, text: str, i: int) -> Tuple[str, int]:
        """Parses a single base atom (fraction, sqrt, n-ary, delimiter, group, command, or char)."""
        n = len(text)
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            return "", i

        # Unwrap sizing/spacing/display commands (\left, \right, \big, \displaystyle, \limits, \,, \;, \:)
        m_size = re.match(r'\\(?:left|right|big|Big|bigg|Bigg|displaystyle|limits)(?![a-zA-Z])\s*|\\[,;:]\s*', text[i:])
        if m_size:
            return cls._parse_omml_atom(text, i + len(m_size.group(0)))

        # \frac{num}{den}
        if re.match(r'\\frac(?![a-zA-Z])', text[i:]):
            p = i + 5
            while p < n and text[p].isspace():
                p += 1
            if p < n and text[p] == '{':
                num, p2 = cls._extract_braced_arg(text, p)
                while p2 < n and text[p2].isspace():
                    p2 += 1
                if num is not None and p2 < n and text[p2] == '{':
                    den, p3 = cls._extract_braced_arg(text, p2)
                    if den is not None:
                        num_omml = cls._convert_latex_to_omml_body_native(num)
                        den_omml = cls._convert_latex_to_omml_body_native(den)
                        return f'<m:f><m:num>{num_omml}</m:num><m:den>{den_omml}</m:den></m:f>', p3

        # \sqrt[deg]{arg} or \sqrt{arg}
        if re.match(r'\\sqrt(?![a-zA-Z])', text[i:]):
            p = i + 5
            while p < n and text[p].isspace():
                p += 1
            deg_omml = ""
            if p < n and text[p] == '[':
                close_b = text.find(']', p + 1)
                if close_b != -1:
                    deg_omml = cls._convert_latex_to_omml_body_native(text[p + 1:close_b])
                    p = close_b + 1
                    while p < n and text[p].isspace():
                        p += 1
            if p < n and text[p] == '{':
                arg, p2 = cls._extract_braced_arg(text, p)
                if arg is not None:
                    arg_omml = cls._convert_latex_to_omml_body_native(arg)
                    if deg_omml:
                        return f'<m:rad><m:deg>{deg_omml}</m:deg><m:e>{arg_omml}</m:e></m:rad>', p2
                    return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:e>{arg_omml}</m:e></m:rad>', p2

        # \text{...}, \mathrm{...}, \mathbf{...}
        m_txt = re.match(r'\\(text|mathrm|mathbf)\s*\{', text[i:])
        if m_txt:
            p = i + len(m_txt.group(0)) - 1
            arg, p2 = cls._extract_braced_arg(text, p)
            if arg is not None:
                esc = arg.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                return f'<m:r><m:rPr><m:nor/></m:rPr><m:t>{esc}</m:t></m:r>', p2

        # Accents: \hat, \bar, \overline, \tilde, \vec (both braced {x} and unbraced x)
        m_acc_unbraced = re.match(r'\\(hat|bar|overline|tilde|vec)\s+([a-zA-Z0-9])', text[i:])
        if m_acc_unbraced:
            acc_type = m_acc_unbraced.group(1)
            chr_map = {"hat": "^", "bar": "¯", "overline": "¯", "tilde": "~", "vec": "→"}
            chr_val = chr_map.get(acc_type, "^")
            arg_omml = cls._convert_latex_to_omml_body_native(m_acc_unbraced.group(2))
            return f'<m:acc><m:accPr><m:chr m:val="{chr_val}"/></m:accPr><m:e>{arg_omml}</m:e></m:acc>', i + len(m_acc_unbraced.group(0))

        m_acc = re.match(r'\\(hat|bar|overline|tilde|vec)\s*\{', text[i:])
        if m_acc:
            acc_type = m_acc.group(1)
            p = i + len(m_acc.group(0)) - 1
            arg, p2 = cls._extract_braced_arg(text, p)
            if arg is not None:
                chr_map = {"hat": "^", "bar": "¯", "overline": "¯", "tilde": "~", "vec": "→"}
                chr_val = chr_map.get(acc_type, "^")
                arg_omml = cls._convert_latex_to_omml_body_native(arg)
                return f'<m:acc><m:accPr><m:chr m:val="{chr_val}"/></m:accPr><m:e>{arg_omml}</m:e></m:acc>', p2

        # N-ary operators: \sum, \prod, \int with optional _{...}^{...} and body <m:e>
        m_nary = re.match(r'\\(sum|prod|int)(?![a-zA-Z])', text[i:])
        if m_nary:
            op_chr = {"sum": "∑", "prod": "∏", "int": "∫"}[m_nary.group(1)]
            p = i + len(m_nary.group(0))
            sub_omml, sup_omml = "", ""
            for _ in range(2):
                while p < n and text[p].isspace():
                    p += 1
                if p < n and text[p] == '_' and not sub_omml:
                    sub_omml, p = cls._parse_omml_script_arg(text, p + 1)
                elif p < n and text[p] == '^' and not sup_omml:
                    sup_omml, p = cls._parse_omml_script_arg(text, p + 1)
            body_omml, p_end = cls._parse_omml_atom_with_scripts(text, p)
            sub_xml = f'<m:sub>{sub_omml}</m:sub>' if sub_omml else '<m:sub/>'
            sup_xml = f'<m:sup>{sup_omml}</m:sup>' if sup_omml else '<m:sup/>'
            return (
                f'<m:nary><m:naryPr><m:chr m:val="{op_chr}"/></m:naryPr>'
                f'{sub_xml}{sup_xml}<m:e>{body_omml}</m:e></m:nary>'
            ), p_end

        # Braced group {...}
        if text[i] == '{':
            inner, p2 = cls._extract_braced_arg(text, i)
            if inner is not None:
                return cls._convert_latex_to_omml_body_native(inner), p2

        # Balanced (...) and [...] -> <m:d>
        if text[i] in ('(', '['):
            open_ch = text[i]
            close_ch = ')' if open_ch == '(' else ']'
            depth = 0
            j = i
            while j < n:
                if text[j] == open_ch:
                    depth += 1
                elif text[j] == close_ch:
                    depth -= 1
                    if depth == 0:
                        inner_omml = cls._convert_latex_to_omml_body_native(text[i + 1:j])
                        return (
                            f'<m:d><m:dPr><m:begChr m:val="{open_ch}"/><m:endChr m:val="{close_ch}"/></m:dPr>'
                            f'<m:e>{inner_omml}</m:e></m:d>'
                        ), j + 1
                j += 1

        # Greek / symbol command
        m_cmd = re.match(r'\\[a-zA-Z]+', text[i:])
        if m_cmd:
            cmd = m_cmd.group(0)
            uni = cls.LATEX_TO_UNICODE.get(cmd, cmd)
            return f'<m:r><m:t>{uni}</m:t></m:r>', i + len(cmd)

        # Identifier or number token
        m_tok = re.match(r'[a-zA-Z0-9\.]+', text[i:])
        if m_tok:
            tok = m_tok.group(0)
            if len(tok) == 1 or tok.replace('.', '').isdigit():
                return f'<m:r><m:t>{tok}</m:t></m:r>', i + len(tok)
            return f'<m:r><m:t>{tok}</m:t></m:r>', i + len(tok)

        char = text[i]
        if char in ('&', '<', '>'):
            esc = '&amp;' if char == '&' else ('&lt;' if char == '<' else '&gt;')
            return f'<m:r><m:t>{esc}</m:t></m:r>', i + 1
        if char == '-':
            return '<m:r><m:t>−</m:t></m:r>', i + 1
        return f'<m:r><m:t>{char}</m:t></m:r>', i + 1

    @classmethod
    def _parse_omml_atom_with_scripts(cls, text: str, i: int) -> Tuple[str, int]:
        """Parses an OMML atom along with any postfix subscript (_) and superscript (^)."""
        n = len(text)
        atom_omml, next_i = cls._parse_omml_atom(text, i)
        if not atom_omml and next_i == i:
            return atom_omml, next_i

        sub_omml, sup_omml = None, None
        p = next_i
        for _ in range(2):
            while p < n and text[p].isspace():
                p += 1
            if p < n and text[p] == '_' and sub_omml is None:
                sub_omml, p = cls._parse_omml_script_arg(text, p + 1)
            elif p < n and text[p] == '^' and sup_omml is None:
                sup_omml, p = cls._parse_omml_script_arg(text, p + 1)
            else:
                break

        if sub_omml is not None and sup_omml is not None:
            return f'<m:sSubSup><m:e>{atom_omml}</m:e><m:sub>{sub_omml}</m:sub><m:sup>{sup_omml}</m:sup></m:sSubSup>', p
        if sub_omml is not None:
            return f'<m:sSub><m:e>{atom_omml}</m:e><m:sub>{sub_omml}</m:sub></m:sSub>', p
        if sup_omml is not None:
            return f'<m:sSup><m:e>{atom_omml}</m:e><m:sup>{sup_omml}</m:sup></m:sSup>', p
        return atom_omml, next_i

    @classmethod
    def _convert_latex_to_omml_body_native(cls, text: str) -> str:
        """
        Recursively translates LaTeX math expressions directly into native OMML elements
        (<m:f>, <m:rad>, <m:acc>, <m:d>, <m:nary>, <m:sSub>, <m:sSup>, <m:sSubSup>, <m:r>).
        """
        text = text.strip()
        if not text:
            return ""

        parts = []
        i = 0
        n = len(text)

        while i < n:
            if text[i].isspace():
                i += 1
                continue
            atom_omml, next_i = cls._parse_omml_atom_with_scripts(text, i)
            if not atom_omml and next_i == i:
                i += 1
                continue
            parts.append(atom_omml)
            i = next_i

        return "".join(parts)

    @classmethod
    def convert_latex_to_omml(cls, latex_expr: str, is_display: bool = False) -> str:
        """
        Converts LaTeX mathematical expression to OMML XML string.
        Falls back to building OMML from MathML or Unicode text.
        """
        clean_latex, disp = cls.strip_latex_delimiters(latex_expr)
        is_display = is_display or disp

        if HAS_LATEX2MATHML:
            try:
                mathml_str = latex2mathml.converter.convert(clean_latex)
                omml_body = cls._convert_mathml_to_omml(mathml_str)
                if omml_body:
                    if is_display:
                        return (
                            f'<m:oMathPara {nsdecls("m")}>'
                            f'<m:oMath>{omml_body}</m:oMath>'
                            f'</m:oMathPara>'
                        )
                    else:
                        return f'<m:oMath {nsdecls("m")}>{omml_body}</m:oMath>'
            except Exception:
                pass

        # Fallback 1: Native recursive OMML element parser (zero external deps)
        native_body = cls._convert_latex_to_omml_body_native(clean_latex)
        if native_body:
            if is_display:
                return (
                    f'<m:oMathPara {nsdecls("m")}>'
                    f'<m:oMath>{native_body}</m:oMath>'
                    f'</m:oMathPara>'
                )
            else:
                return f'<m:oMath {nsdecls("m")}>{native_body}</m:oMath>'

        # Fallback 2: Clean Unicode embedded in standard OMML run
        unicode_math = cls.convert_latex_to_unicode(clean_latex)
        escaped_text = (
            unicode_math.replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
        )
        run_xml = f'<m:r><m:t>{escaped_text}</m:t></m:r>'
        if is_display:
            return (
                f'<m:oMathPara {nsdecls("m")}>'
                f'<m:oMath>{run_xml}</m:oMath>'
                f'</m:oMathPara>'
            )
        else:
            return f'<m:oMath {nsdecls("m")}>{run_xml}</m:oMath>'

    @classmethod
    def _convert_mathml_to_omml(cls, mathml_str: str) -> str:
        """Parses MathML XML tree and converts supported mathematical elements into OMML XML."""
        root = ET.fromstring(mathml_str)
        return cls._elem_to_omml(root)

    @classmethod
    def _elem_to_omml(cls, elem: ET.Element) -> str:
        tag = elem.tag.split('}')[-1]  # ignore namespace

        if tag in ['math', 'mrow', 'mstyle']:
            return "".join(cls._elem_to_omml(child) for child in elem)

        elif tag == 'mfrac':
            children = list(elem)
            if len(children) >= 2:
                num = cls._elem_to_omml(children[0])
                den = cls._elem_to_omml(children[1])
                return f'<m:f><m:num>{num}</m:num><m:den>{den}</m:den></m:f>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'msqrt':
            inner = "".join(cls._elem_to_omml(c) for c in elem)
            return f'<m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:e>{inner}</m:e></m:rad>'

        elif tag == 'mroot':
            children = list(elem)
            if len(children) >= 2:
                base = cls._elem_to_omml(children[0])
                deg = cls._elem_to_omml(children[1])
                return f'<m:rad><m:deg>{deg}</m:deg><m:e>{base}</m:e></m:rad>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'msup':
            children = list(elem)
            if len(children) >= 2:
                base = cls._elem_to_omml(children[0])
                sup = cls._elem_to_omml(children[1])
                return f'<m:sSup><m:e>{base}</m:e><m:sup>{sup}</m:sup></m:sSup>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'msub':
            children = list(elem)
            if len(children) >= 2:
                base = cls._elem_to_omml(children[0])
                sub = cls._elem_to_omml(children[1])
                return f'<m:sSub><m:e>{base}</m:e><m:sub>{sub}</m:sub></m:sSub>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'msubsup':
            children = list(elem)
            if len(children) >= 3:
                base_txt = (children[0].text or "").strip()
                sub = cls._elem_to_omml(children[1])
                sup = cls._elem_to_omml(children[2])
                if base_txt in ('∑', '∏', '∫'):
                    return f'<m:nary><m:naryPr><m:chr m:val="{base_txt}"/></m:naryPr><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup><m:e/></m:nary>'
                base = cls._elem_to_omml(children[0])
                return f'<m:sSubSup><m:e>{base}</m:e><m:sub>{sub}</m:sub><m:sup>{sup}</m:sup></m:sSubSup>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'munderover':
            children = list(elem)
            if len(children) >= 3:
                base = cls._elem_to_omml(children[0])
                low = cls._elem_to_omml(children[1])
                upp = cls._elem_to_omml(children[2])
                return f'<m:limUpp><m:e><m:limLow><m:e>{base}</m:e><m:lim>{low}</m:lim></m:limLow></m:e><m:lim>{upp}</m:lim></m:limUpp>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'munder':
            children = list(elem)
            if len(children) >= 2:
                base = cls._elem_to_omml(children[0])
                low = cls._elem_to_omml(children[1])
                return f'<m:limLow><m:e>{base}</m:e><m:lim>{low}</m:lim></m:limLow>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag == 'mover':
            children = list(elem)
            if len(children) >= 2:
                base = cls._elem_to_omml(children[0])
                raw_acc = (children[1].text or "^").strip()
                accent = "¯" if raw_acc in ("¯", "_", "macron") else raw_acc
                return f'<m:acc><m:accPr><m:chr m:val="{accent}"/></m:accPr><m:e>{base}</m:e></m:acc>'
            return "".join(cls._elem_to_omml(c) for c in children)

        elif tag in ['mi', 'mn', 'mo', 'mtext']:
            text = elem.text or ""
            escaped = (
                text.replace('&', '&amp;')
                .replace('<', '&lt;')
                .replace('>', '&gt;')
            )
            return f'<m:r><m:t>{escaped}</m:t></m:r>'

        else:
            return "".join(cls._elem_to_omml(child) for child in elem)

    @classmethod
    def clean_text_of_latex(cls, text: str) -> str:
        """
        Replaces all inline ($...$) and display ($$...$$) LaTeX expressions
        with clean, legible Unicode text.
        """
        if not text:
            return ""

        # Display math first: $$...$$ or \[...\]
        def _repl_disp(m):
            return " " + cls.convert_latex_to_unicode(m.group(0)) + " "
        text = re.sub(r'\$\$([^$]+)\$\$|\\\[([\s\S]+?)\\\]', _repl_disp, text)

        # Inline math ($...$ or \(...\)), protecting currency ($2.15, $1,200, $1,200-$3,500)
        def _repl_inline(m):
            inner = m.group(1) if m.group(1) is not None else m.group(2)
            if m.group(1) is not None:
                # Require at least one math indicator and reject pure currency ranges
                if not re.search(r'(?:[\\\^_=<>+/α-ωΑ-Ω*]|^[A-Za-z](?:_{?[A-Za-z0-9]+}?|\^{?[A-Za-z0-9]+}?)?$)', inner.strip()):
                    return m.group(0)
            return cls.convert_latex_to_unicode(m.group(0))
        text = re.sub(r'(?<!\\)\$(?!\d+(?:[.,]\d+)*[kKmMbB+%]?(?:\s|$|[-–,.\)/]))([^$\n]+?)\$|\\\(([\s\S]+?)\\\)', _repl_inline, text)

        return text

    @classmethod
    def insert_math_into_paragraph(cls, paragraph, latex_expr: str, is_display: bool = False):
        """
        Inserts native OMML XML equation into a python-docx Paragraph.
        Falls back to run text if XML parsing fails.
        """
        omml_xml = cls.convert_latex_to_omml(latex_expr, is_display=is_display)
        try:
            elem = parse_xml(omml_xml)
            paragraph._p.append(elem)
            return elem
        except Exception:
            clean_uni = cls.convert_latex_to_unicode(latex_expr)
            run = paragraph.add_run(clean_uni)
            run.italic = True
            return run

native_omml_math_engine = NativeOmmlMathEngine
