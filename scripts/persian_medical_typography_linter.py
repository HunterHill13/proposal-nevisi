#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
persian_medical_typography_linter.py - Persian Medical Typography & Orthography Linter
Proposal-Nevisi Engine v14.0 (Layer 4: Formatting & Typesetting)

Enforces standard academic Persian orthography:
- Zero-Width Non-Joiner (ZWNJ / نیم‌فاصله) for verbal prefixes and noun suffixes
- Persian numeral normalization while protecting DOIs, PMIDs, URLs, citations [1], and math
- First-mention Latin translation insertion for critical medical terminology
- Extensible via typography_rules.yaml

100% General-Purpose: Zero hardcoded project subjects.
"""

import os
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

EN_TO_FA_DIGITS = {
    '0': '۰', '1': '۱', '2': '۲', '3': '۳', '4': '۴',
    '5': '۵', '6': '۶', '7': '۷', '8': '۸', '9': '۹'
}

def to_persian_digits(num_str: str) -> str:
    """Converts ASCII digits to Persian Unicode digits."""
    return "".join(EN_TO_FA_DIGITS.get(c, c) for c in str(num_str))

@dataclass
class LintResult:
    original_text: str
    formatted_text: str
    transformations_count: int
    rule_applications: List[Dict[str, Any]] = field(default_factory=list)
    is_modified: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "transformations_count": self.transformations_count,
            "is_modified": self.is_modified,
            "rule_applications": self.rule_applications,
            "formatted_text": self.formatted_text
        }

class PersianMedicalTypographyLinter:
    """Lints and standardizes Persian scientific prose with configurable orthography rules."""

    DEFAULT_RULES = {
        "zwnj_rules": [
            {"pattern": r'\bمی\s+([آ-ی])', "replacement": r'می‌\1', "description": "نیم‌فاصله بعد از پیشوند می"},
            {"pattern": r'\bنمی\s+([آ-ی])', "replacement": r'نمی‌\1', "description": "نیم‌فاصله بعد از پیشوند نمی"},
            {"pattern": r'([آ-ی])\s+های\b', "replacement": r'\1‌های', "description": "نیم‌فاصله قبل از پسوند های"},
            {"pattern": r'([آ-ی])\s+ها\b', "replacement": r'\1‌ها', "description": "نیم‌فاصله قبل از پسوند ها"},
            {"pattern": r'([آ-ی])\s+تر\b', "replacement": r'\1‌تر', "description": "نیم‌فاصله قبل از پسوند تر"},
            {"pattern": r'([آ-ی])\s+ترین\b', "replacement": r'\1‌ترین', "description": "نیم‌فاصله قبل از پسوند ترین"},
            {"pattern": r'([آ-ی])\s+ای\b', "replacement": r'\1‌ای', "description": "نیم‌فاصله قبل از پسوند ای"}
        ],
        "digit_rules": {"enabled": True},
        "medical_terms": [
            {"pattern": r'\bآپوپتوز\b', "replacement": "آپوپتوز (Apoptosis)", "apply_once": True, "description": "درج معادل لاتین آپوپتوز در اولین ذکر"},
            {"pattern": r'\bانکولیتیک\b', "replacement": "انکولیتیک (Oncolytic)", "apply_once": True, "description": "درج معادل لاتین انکولیتیک در اولین ذکر"},
            {"pattern": r'\bسیتوتوکسیسیته\b', "replacement": "سیتوتوکسیسیته (Cytotoxicity)", "apply_once": True, "description": "درج معادل لاتین سیتوتوکسیسیته در اولین ذکر"},
            {"pattern": r'\bهم‌افزایی\b', "replacement": "هم‌افزایی (Synergism)", "apply_once": True, "description": "درج معادل لاتین هم‌افزایی در اولین ذکر"},
            {"pattern": r'\bآنتاگونیسم\b', "replacement": "آنتاگونیسم (Antagonism)", "apply_once": True, "description": "درج معادل لاتین آنتاگونیسم در اولین ذکر"}
        ]
    }

    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.seen_medical_terms = set()

    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        target_path = config_path
        if not target_path:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            cand_path = os.path.join(script_dir, "typography_rules.yaml")
            if os.path.exists(cand_path):
                target_path = cand_path

        if target_path and os.path.exists(target_path) and HAS_YAML:
            try:
                with open(target_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                    if isinstance(data, dict):
                        return data
            except Exception:
                pass
        return self.DEFAULT_RULES

    def reset_first_mention_tracker(self):
        """Resets the state of seen terms across new documents."""
        self.seen_medical_terms.clear()

    def format_text(self, text: str) -> str:
        """Shortcut applying all typography and formatting rules."""
        return self.lint(text).formatted_text

    def lint(self, text: str) -> LintResult:
        """
        Lints text and applies ZWNJ, numeral conversion, and first-mention medical expansions.
        Protects math expressions, DOIs, URLs, and citation brackets from unwanted modification.
        """
        if not text:
            return LintResult(original_text="", formatted_text="", transformations_count=0)

        current_text = str(text)
        transform_count = 0
        rule_logs = []

        # 1. Protect tokens that should never be converted (Math, DOIs, URLs, Citations, Bibliography lines)
        protected_tokens: List[str] = []
        def _protect(match):
            idx = len(protected_tokens)
            protected_tokens.append(match.group(0))
            return f"__TYPO_PROT_{idx}__"

        # Protect headings, table rows, and code fences before prose linting
        current_text = re.sub(r'(?m)^#{1,4}\s+[^\n]+$', _protect, current_text)
        current_text = re.sub(r'(?m)^\|[^\n]+\|$', _protect, current_text)
        current_text = re.sub(r'```[\s\S]*?```', _protect, current_text)
        # Protect bibliography reference lines e.g. [1] Author A... or 1. Author A...
        current_text = re.sub(r'(?m)^(?:\[\d+\]|\d+\.)\s+[A-Za-z][^\n]+$', _protect, current_text)
        # Protect inline code blocks `...`
        current_text = re.sub(r'`[^`\n]+`', _protect, current_text)
        # Protect Display & Inline Math ($$...$$, $...$, \[...\], \(...\))
        current_text = re.sub(r'\$\$[^$]+\$\$|\$[^$\n]+\$', _protect, current_text)
        current_text = re.sub(r'\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\)', _protect, current_text)
        # Protect URLs & DOIs
        current_text = re.sub(r'https?://[^\s]+|10\.\d{4,9}/[-._;()/:A-Za-z0-9]+', _protect, current_text)
        # Protect English standards (CONSORT 2010), Latin author-year citations (Bray et al., 2024), numeric units, and equations
        current_text = re.sub(r'\b(?:CONSORT|PRISMA|STROBE|QUADAS|ARRIVE|SYRCLE|SPIRIT|STARD|GRADE)\s*[-–]?\s*\d{0,4}\b', _protect, current_text, flags=re.IGNORECASE)
        current_text = re.sub(r'\b[A-Z][A-Za-z\-]+(?:\s+et\s+al\.?)?,?\s*\(?(?:19|20)\d{2}\)?', _protect, current_text)
        current_text = re.sub(r'\b\d+(?:\.\d+)?\s*(?:(?:uM|µM|nM|mM|mg/kg|mg/ml|μg/mL|ng/mL|mg/dL|mmol/L|Gy|Hz)\b|%)', _protect, current_text, flags=re.IGNORECASE)
        current_text = re.sub(
            r'\b(?:p|z|n|r|t|F|E|B|T|df|OR|AOR|HR|RR|IRR|CI|IC50|EC50|LD50|AUC|ROC|SD|SE|SEM|IQR|CV|CVI|CVR|ICC|SUS|DEFF|MOI)\s*(?:[=<>≤≥:]|±)\s*\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?',
            _protect,
            current_text,
            flags=re.IGNORECASE,
        )
        # Protect Citation brackets e.g. [1], [2, 3], [1-4]
        current_text = re.sub(r'\[\d+(?:[\s,\-–]+\d+)*\]', _protect, current_text)
        # Protect PMIDs
        current_text = re.sub(r'PMID:\s*\d+', _protect, current_text)
        # Protect English text and mathematical notation inside parentheses e.g. (Apoptosis), (p < 0.05), (CI = 0.45)
        current_text = re.sub(r'\([A-Za-z0-9_\-\s,\./%α-ωΑ-Ω→⇌⇄<>=\+\^±]+\)', _protect, current_text)
        # Protect software names & version strings (e.g. SPSS 27, GraphPad Prism 9.5, v14.3.9) from Persian digit localization
        current_text = re.sub(
            r'\b(?:v\d+(?:\.\d+)+|(?:SPSS|GraphPad\s+Prism|Stata|RevMan|CompuSyn|R)\s+v?\d+(?:\.\d+)*)\b',
            _protect,
            current_text,
        )

        # Snapshot/restore seen_medical_terms so lint() is stateless across independent calls
        prior_seen = set(self.seen_medical_terms)
        try:
            return self._lint_body(text, current_text, protected_tokens, transform_count, rule_logs)
        finally:
            self.seen_medical_terms = prior_seen

    def _lint_body(self, text: str, current_text: str, protected_tokens: List[str], transform_count: int, rule_logs: List[Dict[str, Any]]) -> LintResult:

        # 2. Apply ZWNJ Rules
        zwnj_rules = self.config.get("zwnj_rules", self.DEFAULT_RULES["zwnj_rules"])
        for r in zwnj_rules:
            pat = r.get("pattern", "")
            repl = r.get("replacement", "")
            desc = r.get("description", "")
            if pat:
                new_text, n_subs = re.subn(pat, repl, current_text)
                if n_subs > 0:
                    transform_count += n_subs
                    rule_logs.append({"rule": desc, "count": n_subs})
                    current_text = new_text

        # 3. Apply Medical Terminology Rules (First Mention Only, Skip if already followed by protected paren)
        medical_rules = self.config.get("medical_terms", self.DEFAULT_RULES["medical_terms"])
        for r in medical_rules:
            pat = r.get("pattern", "")
            repl = r.get("replacement", "")
            desc = r.get("description", "")
            apply_once = r.get("apply_once", True)

            if pat:
                if pat in self.seen_medical_terms and apply_once:
                    continue

                # Avoid expanding if already followed by a protected parenthetical token or '('
                guarded_pat = pat + r'(?!\s*(?:__TYPO_PROT_\d+__|\())'

                # Check if term is already expanded in the text
                if apply_once and re.search(pat + r'\s*(?:__TYPO_PROT_\d+__|\()', current_text):
                    self.seen_medical_terms.add(pat)
                    continue

                def _term_sub(m):
                    term_matched = m.group(0)
                    if apply_once:
                        if pat in self.seen_medical_terms:
                            return term_matched
                        self.seen_medical_terms.add(pat)
                    return repl

                new_text, n_subs = re.subn(guarded_pat, _term_sub, current_text, count=1 if apply_once else 0)
                if n_subs > 0:
                    transform_count += n_subs
                    rule_logs.append({"rule": desc, "count": n_subs})
                    current_text = new_text

        # 4. Apply Digit Conversion to Persian Numerals in Persian prose
        if self.config.get("digit_rules", {}).get("enabled", True):
            # Only match standalone numbers or numbers surrounded by Persian letters/spaces
            # Avoid replacing inside formulas with operators =, <, >, ±, etc.
            digit_pattern = re.compile(r'(?<![=<>±×÷/a-zA-Z_\-])\b([0-9]+)\b(?![=<>±×÷/a-zA-Z_\-])')
            def _digit_sub(m):
                return to_persian_digits(m.group(1))

            new_text, n_subs = digit_pattern.subn(_digit_sub, current_text)
            if n_subs > 0:
                transform_count += n_subs
                rule_logs.append({"rule": "تبدیل اعداد انگلیسی به فارسی در متن", "count": n_subs})
                current_text = new_text

        # 5. Restore Protected Tokens (reverse order so nested tokens resolve cleanly)
        for idx in range(len(protected_tokens) - 1, -1, -1):
            current_text = current_text.replace(f"__TYPO_PROT_{idx}__", protected_tokens[idx])

        return LintResult(
            original_text=text,
            formatted_text=current_text,
            transformations_count=transform_count,
            rule_applications=rule_logs,
            is_modified=(transform_count > 0)
        )

persian_medical_typography_linter = PersianMedicalTypographyLinter()


_QUANT_UNIT_OR_METRIC_RE = re.compile(
    r'(?:درصد|میانگین|انحراف\s*معیار|میانه|طول|دوز|تعداد|نمره|امتیاز|سن|مدت|غلظت|تیتر|نسبت|'
    r'%|mg|µg|ug|mcg|ml|mm|cm|kg|iu|pfu|vp|mean|sd|median|iqr|auc|ic50)',
    re.IGNORECASE,
)


_STANDARD_SEC11_ACRONYMS = {
    "WHO", "FDA", "EMA", "GMP", "PCR", "ELISA", "RNA", "DNA", "MRNA", "AUC", "IC50",
    "OR", "HR", "RR", "CI", "SD", "IQR", "SUS", "SANRA", "JBI", "PRISMA", "CONSORT",
    "STROBE", "QUADAS", "NOS", "GRADE", "OSF", "IRB", "HIV", "HBV", "HCV", "COVID",
    "RSV", "LNP", "UTR", "SCCS", "VAERS", "VSD", "MHRA", "AE", "SAE", "VE", "PE",
    "OOP", "CHE", "HIS", "MTT", "DMSO", "PBS", "FBS", "ATCC", "STR", "SPSS",
    "ROC", "BSL", "IRCT", "ARRIVE", "STARD", "DEFF", "EPV", "PMID", "DOI", "MESH", "MeSH",
}


def lint_section11_variable_table(proposal_text: str) -> Dict[str, Any]:
    """
    Type-Unit & Quality Semantic Linter for Section 11 variable tables:
    1. Verifies any row with quantitative reporting/unit tokens declares 'کمی' / 'quantitative'.
    2. Flags rows with empty/missing reporting indicator cells.
    3. Flags undefined uppercase acronyms in Section 11 not expanded in Sec 5 or Sec 11.
    """
    from core_policies import parse_proposal_sections
    sections = parse_proposal_sections(proposal_text or "")
    sec11 = sections.get(11, "")
    sec5 = sections.get(5, "")
    if not sec11:
        return {"is_consistent": True, "violations_count": 0, "violations": []}

    lines = [ln.strip() for ln in sec11.splitlines() if ln.strip().startswith("|")]
    if len(lines) < 3:
        return {"is_consistent": True, "violations_count": 0, "violations": []}

    headers = [c.strip() for c in lines[0].strip("|").split("|")]
    nature_idx: Optional[int] = None
    unit_indices: List[int] = []
    for idx, hdr in enumerate(headers):
        h_low = hdr.lower()
        if any(k in h_low for k in ("ماهیت", "نوع داده", "نوع متغیر", "data type", "data nature")) or h_low.strip() == "نوع":
            nature_idx = idx
        if any(k in h_low for k in ("گزارش", "واحد", "مقیاس", "اندازه‌گیری", "اندازه گیری", "unit", "reporting", "scale", "metric")):
            unit_indices.append(idx)

    if nature_idx is None or not unit_indices:
        return {"is_consistent": True, "violations_count": 0, "violations": []}

    sec1_to_11 = "\n".join(sections.get(i, "") for i in range(1, 12))
    _ext_standard = {
        "TNF", "BMI", "QALY", "DALY", "ICER", "CTP", "CKD", "AKI",
        "NSCLC", "T2DM", "ICU", "MRI", "CT",
    }
    defined_acronyms = (
        set(re.findall(r'(?:\(|,\s*|:\s*)([A-Z][A-Za-z0-9\-]{1,10})\)', sec1_to_11))
        | set(re.findall(r'(?:\*\*|\b)([A-Z][A-Za-z0-9\-]{1,10})(?:\*\*)?\s*(?::|—|–)', sec1_to_11))
        | _ext_standard
    )

    violations: List[Dict[str, Any]] = []
    for row_ln in lines[2:]:
        if set(row_ln.replace("|", "").replace("-", "").replace(":", "").strip()) == set():
            continue
        cells = [c.strip() for c in row_ln.strip("|").split("|")]
        if len(cells) <= max([nature_idx] + unit_indices):
            continue
        var_name = cells[0] if cells else ""
        nature_val = cells[nature_idx]
        unit_text = " ".join(cells[u] for u in unit_indices).strip()

        if var_name and (not unit_text or unit_text in ("-", "—", "N/A")):
            violations.append({
                "issue_type": "MISSING_REPORTING_METRIC",
                "variable": var_name,
                "data_nature": nature_val,
                "unit_or_reporting": unit_text,
            })

        if _QUANT_UNIT_OR_METRIC_RE.search(unit_text):
            if not any(q in nature_val.lower() for q in ("کمی", "quantitative", "numeric", "continuous", "discrete")):
                violations.append({
                    "issue_type": "TYPE_UNIT_MISMATCH",
                    "variable": var_name,
                    "data_nature": nature_val,
                    "unit_or_reporting": unit_text,
                })

        for acr in re.findall(r'\b([A-Z]{2,8})\b', row_ln):
            if acr not in _STANDARD_SEC11_ACRONYMS and acr not in defined_acronyms:
                violations.append({
                    "issue_type": "UNDEFINED_ACRONYM_IN_SECTION11",
                    "variable": var_name,
                    "acronym": acr,
                })

    return {
        "is_consistent": len(violations) == 0,
        "violations_count": len(violations),
        "violations": violations,
    }


_ECHO_STOPWORDS = {
    "در", "به", "از", "با", "و", "یا", "که", "را", "این", "آن", "برای", "بر", "تا", "است", "شد", "شود",
    "می‌شود", "می شود", "های", "ها", "یک", "های", "the", "and", "or", "of", "in", "to", "for", "with", "by", "as", "is", "are",
}


def detect_intra_sentence_phrase_echo(text: str, min_words: int = 3, max_words: int = 7) -> Dict[str, Any]:
    """
    Intra-Sentence Redundancy Guard:
    Detects repeated contiguous content n-grams (3-7 words) appearing >= 2 times
    within the same sentence due to rushed surgical edits.
    """
    if not text or not text.strip():
        return {"has_echo": False, "echoes_count": 0, "echoes": []}

    sentences = re.split(r'[.؟!\n]+', text)
    echoes: List[Dict[str, Any]] = []

    for sent in sentences:
        clean = re.sub(r'\[[^\]]+\]', ' ', sent)
        clean = re.sub(r'[*_`#|]', ' ', clean).replace("\u200c", " ")
        tokens = [t.strip('،,;:"\'()[]«»') for t in clean.split() if t.strip('،,;:"\'()[]«»')]
        if len(tokens) < min_words * 2:
            continue

        found_in_sent = False
        for n in range(min(max_words, len(tokens) // 2), min_words - 1, -1):
            seen_positions: Dict[Tuple[str, ...], int] = {}
            for i in range(len(tokens) - n + 1):
                gram = tuple(tok.lower() for tok in tokens[i:i + n])
                content_toks = [g for g in gram if g not in _ECHO_STOPWORDS and not g.isdigit() and len(g) > 1]
                if len(content_toks) < 2:
                    continue
                if gram in seen_positions and (i - seen_positions[gram]) >= n:
                    echoes.append({
                        "phrase": " ".join(tokens[i:i + n]),
                        "sentence_excerpt": sent.strip()[:140],
                    })
                    found_in_sent = True
                    break
                if gram not in seen_positions:
                    seen_positions[gram] = i
            if found_in_sent:
                break

    return {
        "has_echo": len(echoes) > 0,
        "echoes_count": len(echoes),
        "echoes": echoes,
    }
