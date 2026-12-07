#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
numeric_entailment_gate.py - Layer 1.5 Zero-Token Numeric Entailment Gate (v15.1)

Deterministically verifies that quantitative numbers/percentages/p-values/effect sizes
in cited sentences of Sections 2, 3, and 4 exist in the referenced EVIDENCE_CARDS.json
record (resolved via CITATION_MAP.json). Zero LLM tokens.
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List, Optional

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from core_policies import normalize_digits_to_ascii
from deterministic_proposal_gate import _expand_citation_brackets

_SENT_SPLIT_RE = re.compile(
    r"(?<!\bFig)(?<!\bDr)(?<!\bet al)(?<!\bvs)(?<!\be\.g)(?<!\bi\.e)(?<!\bNo)(?<!\bvol)(?<!\bpp)(?<=[.!?؟۔])\s+|\n+",
    re.IGNORECASE,
)
_NUM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])(\d+(?:,\d{3})*(?:\.\d+)?)(\s*%)?(?![A-Za-z0-9_])")
_BRACKET_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]")
_PID_STRIP_RE = re.compile(
    r"(?:PMID\s*:\s*\d+|DOI\s*:\s*[^\s,;)\]]+|10\.\d{4,9}/[^\s,;)\]]+)",
    re.IGNORECASE,
)
_NON_EMPIRICAL_PRE_RE = re.compile(
    r"(?:نوع|فاز|مرحله|گرید|تیپ|بخش|جدول|شکل|ردیف|type|phase|stage|grade|class|table|fig(?:ure)?\.?)\s*$",
    re.IGNORECASE,
)
_NON_EMPIRICAL_POST_RE = re.compile(
    r"^\s*(?:ساعت|دقیقه|ثانیه)\b",
)
_PVAL_RE = re.compile(r"\bp\s*(<=|<|≤|=)\s*(0?\.\d+)\b", re.IGNORECASE)


def _extract_numeric_tokens(text: str, with_spans: bool = False):
    """Extracts (num_str, pct_suffix) handling unary minus vs. a-b ranges and filtering IDs like COVID-19."""
    results = []
    for m in _NUM_TOKEN_RE.finditer(text):
        start = m.start()
        end = m.end()
        num_str = m.group(1).replace(",", "")
        if start > 0 and text[start - 1] in "-–—":
            # Filter alphanumeric hyphenated IDs like COVID-19, IL-6, Bcl-2
            if start >= 2 and text[start - 2].isalpha():
                continue
            # Unary minus only if preceded by whitespace, start, or opener/operator
            if start == 1 or text[start - 2] in " \t\n(=<>±[,;":
                num_str = "-" + num_str
        # Skip non-empirical qualifiers (e.g. دیابت نوع 2, فاز 2, 48 ساعت) unless paired with %
        if not m.group(2) and "." not in num_str and not num_str.startswith("-"):
            pre_ctx = text[max(0, start - 20):start]
            post_ctx = text[end:min(len(text), end + 20)]
            if _NON_EMPIRICAL_PRE_RE.search(pre_ctx) or _NON_EMPIRICAL_POST_RE.search(post_ctx):
                continue
        if with_spans:
            results.append((num_str, m.group(2), m.start(1), m.end(1)))
        else:
            results.append((num_str, m.group(2)))
    return results


def _norm_persian_numeric(text: str) -> str:
    return (
        normalize_digits_to_ascii(text or "")
        .replace("\u066A", "%")
        .replace("\u066B", ".")
        .replace("\u066C", ",")
    )


def _extract_card_p_values(card: Dict[str, Any]) -> List[tuple]:
    texts: List[str] = [
        str(card.get("title") or ""),
        str(card.get("model_or_population") or ""),
        str(card.get("intervention") or ""),
    ]
    for f in card.get("verified_quantitative_findings") or []:
        if isinstance(f, dict):
            texts.append(str(f.get("value") or ""))
            texts.append(str(f.get("verbatim_quote") or ""))
        else:
            texts.append(str(f))
    for c in card.get("key_mechanistic_claims") or []:
        texts.append(str(c))
    combined = _norm_persian_numeric(" ".join(texts))
    pvals: List[tuple] = []
    for m in _PVAL_RE.finditer(combined):
        try:
            pvals.append((m.group(1), float(m.group(2))))
        except ValueError:
            pass
    return pvals


def _extract_card_numbers(card: Dict[str, Any]) -> List[float]:
    texts: List[str] = [
        str(card.get("title") or ""),
        str(card.get("model_or_population") or ""),
        str(card.get("intervention") or ""),
    ]
    for f in card.get("verified_quantitative_findings") or []:
        if isinstance(f, dict):
            texts.append(str(f.get("value") or ""))
            texts.append(str(f.get("verbatim_quote") or ""))
        else:
            texts.append(str(f))
    for c in card.get("key_mechanistic_claims") or []:
        texts.append(str(c))
    combined = _norm_persian_numeric(" ".join(texts))
    vals: List[float] = []
    for num_str, _ in _extract_numeric_tokens(combined):
        try:
            vals.append(float(num_str))
        except ValueError:
            pass
    return vals


def run_numeric_entailment_gate(
    sections: Dict[Any, str],
    evidence_cards: Dict[str, Any],
    citation_map: Optional[Dict[str, str]] = None,
    target_sections: tuple = (2, 3, 4),
) -> Dict[str, Any]:
    """Checks cited sentences in Sections 2-4 for unverified quantitative numbers."""
    norm_secs = {str(k): v for k, v in (sections or {}).items()}
    cards = (evidence_cards or {}).get("cards") or []
    card_by_cid = {
        str(c.get("cite_id") or c.get("id") or f"R{idx:02d}"): c
        for idx, c in enumerate(cards, 1)
    }
    cmap = citation_map or {}
    defects: List[Dict[str, Any]] = []

    for sid in target_sections:
        raw_text = norm_secs.get(str(sid), "")
        if not raw_text:
            continue
        for sent in _SENT_SPLIT_RE.split(raw_text):
            sent_ascii = _norm_persian_numeric(sent).strip()
            if not sent_ascii or "[" not in sent_ascii:
                continue
            cited_nums = _expand_citation_brackets(sent_ascii)
            if not cited_nums:
                continue

            # Strip citation brackets and PMID/DOI identifiers before extracting numeric claims
            cleaned_sent = _PID_STRIP_RE.sub("", _BRACKET_RE.sub("", sent_ascii))
            sent_numbers: List[tuple] = []
            pval_thresh_spans = {
                (pm_m.start(2), pm_m.end(2)): (pm_m.group(1), float(pm_m.group(2)))
                for pm_m in re.finditer(r"\bp\s*(<=|<|≤)\s*(0?\.\d+)\b", cleaned_sent, re.IGNORECASE)
            }
            ci_95_spans = set()
            for cm_m in re.finditer(
                r"(?:(95)\s*(?:%|درصد)\s*(?:CI|confidence|فاصله)|(?:CI|فاصله\s*اطمینان)\s*(95)\s*(?:%|درصد)?)",
                cleaned_sent,
                re.IGNORECASE,
            ):
                grp = 1 if cm_m.group(1) else 2
                ci_95_spans.add((cm_m.start(grp), cm_m.end(grp)))

            for num_str, pct_suffix, tok_s, tok_e in _extract_numeric_tokens(cleaned_sent, with_spans=True):
                # Skip publication years (1900-2035) unless paired with % or decimal
                if "." not in num_str and not num_str.startswith("-") and not pct_suffix:
                    val = int(num_str)
                    if 1900 <= val <= 2035:
                        continue
                sent_numbers.append((num_str, tok_s, tok_e))

            if not sent_numbers:
                continue

            allowed_numbers: List[float] = []
            allowed_pvals: List[tuple] = []
            resolved_cids: List[str] = []
            unmapped_nums: List[int] = []
            for n in cited_nums:
                if cmap:
                    cid = cmap.get(str(n))
                    if not cid or cid not in card_by_cid:
                        unmapped_nums.append(n)
                        continue
                else:
                    cid = str(cards[n - 1].get("cite_id") or f"R{n:02d}") if 1 <= n <= len(cards) else None
                if cid and cid in card_by_cid:
                    resolved_cids.append(cid)
                    allowed_numbers.extend(_extract_card_numbers(card_by_cid[cid]))
                    allowed_pvals.extend(_extract_card_p_values(card_by_cid[cid]))

            if unmapped_nums:
                defects.append({
                    "sec": int(sid),
                    "sev": "Blocker",
                    "code": "UNMAPPED_CITATION_IN_MAP",
                    "quote": sent_ascii[:140],
                    "issue": f"Citation(s) {unmapped_nums} in cited sentence could not be resolved in CITATION_MAP.json.",
                    "fix": "Ensure every in-text citation number maps to a valid card in CITATION_MAP.json.",
                })
            if not resolved_cids:
                continue

            for num_str, tok_s, tok_e in sent_numbers:
                try:
                    target_val = float(num_str)
                except ValueError:
                    continue
                if (tok_s, tok_e) in pval_thresh_spans:
                    p_op, thresh = pval_thresh_spans[(tok_s, tok_e)]
                    if p_op == "<":
                        p_ok = any(
                            (c_op == "<" and 0 < c_val <= thresh)
                            or (c_op in ("≤", "<=", "=") and 0 < c_val < thresh)
                            for c_op, c_val in allowed_pvals
                        )
                    else:
                        p_ok = any(
                            (c_op in ("<", "≤", "<=", "=") and 0 < c_val <= thresh)
                            for c_op, c_val in allowed_pvals
                        )
                    if p_ok:
                        continue
                    defects.append({
                        "sec": int(sid),
                        "sev": "Blocker",
                        "code": "UNVERIFIED_QUANTITATIVE_CLAIM",
                        "quote": sent_ascii[:140],
                        "issue": f"Significance threshold 'p {p_op} {num_str}' in cited sentence ({','.join(resolved_cids)}) is not supported by p-values in EVIDENCE_CARDS.json.",
                        "fix": f"Replace 'p {p_op} {num_str}' with exact verified p-value from {','.join(resolved_cids)} or remove unsupported significance claim.",
                    })
                    continue
                if num_str == "95" and (tok_s, tok_e) in ci_95_spans:
                    continue
                dec_places = len(num_str.split(".")[1]) if "." in num_str else 0
                tol = (0.5 * (10 ** -dec_places) + 1e-9) if dec_places >= 1 else 1e-4
                matched = any(abs(target_val - av) <= tol for av in allowed_numbers)
                if not matched:
                    defects.append({
                        "sec": int(sid),
                        "sev": "Blocker",
                        "code": "UNVERIFIED_QUANTITATIVE_CLAIM",
                        "quote": sent_ascii[:140],
                        "issue": f"Numeric value '{num_str}' in cited sentence ({','.join(resolved_cids)}) not found in referenced EVIDENCE_CARDS.json.",
                        "fix": f"Replace '{num_str}' with exact verified figure from {','.join(resolved_cids)} or remove unsupported numeric claim.",
                    })

    blocker_count = sum(1 for d in defects if d["sev"] == "Blocker")
    return {
        "passed": blocker_count == 0,
        "blocker_count": blocker_count,
        "defects": defects,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Layer 1.5 Zero-Token Numeric Entailment Gate.")
    parser.add_argument("--sections-json", required=True)
    parser.add_argument("--evidence-cards", required=True)
    parser.add_argument("--citation-map", default="")
    parser.add_argument("--output", default="")
    args = parser.parse_args(argv)

    with open(args.sections_json, "r", encoding="utf-8") as f:
        sec_data = json.load(f)
    if "sections" in sec_data and isinstance(sec_data["sections"], dict):
        sec_data = sec_data["sections"]
    with open(args.evidence_cards, "r", encoding="utf-8") as f:
        cards = json.load(f)
    cmap = {}
    if args.citation_map and os.path.exists(args.citation_map):
        with open(args.citation_map, "r", encoding="utf-8") as f:
            cmap = json.load(f)

    res = run_numeric_entailment_gate(sec_data, cards, cmap)
    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "passed": res["passed"],
        "blocker_count": res["blocker_count"],
        "top_3_codes": [d["code"] for d in res["defects"][:3]],
    }, ensure_ascii=False))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
