#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_blueprint.py - English-First Claim & Design Blueprint Gate (v15.1)

Validates CLAIM_AND_DESIGN_BLUEPRINT.json (~1,500 tokens max) BEFORE Persian drafting:
1. Aim <-> Variable <-> Instrument <-> StatTest 1-to-1 integrity.
2. Claim <-> Cite_ID (Rxx) <-> Exact_Number consistency against EVIDENCE_CARDS.json.
Zero LLM tokens.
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

from build_evidence_cards import estimate_tokens
from core_policies import normalize_digits_to_ascii

MAX_BLUEPRINT_TOKENS = 1800
_BP_NUM_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+(?:,\d{3})*(?:\.\d+)?)(?![A-Za-z0-9_])")


def _extract_bp_numbers(text: str) -> List[float]:
    norm = normalize_digits_to_ascii(text or "").replace("\u066A", "%").replace("\u066B", ".")
    vals: List[float] = []
    for m in _BP_NUM_RE.finditer(norm):
        raw = m.group(1)
        if raw.startswith("-") and m.start() > 0:
            prev_ch = norm[m.start() - 1]
            if prev_ch.isalpha():
                # Hyphenated token like COVID-19 or IL-6
                continue
            if prev_ch.isdigit() or prev_ch == "%":
                # Range separator like 1.15-3.85 or 10%-20% -> upper bound is positive
                raw = raw[1:]
        try:
            vals.append(float(raw.replace(",", "")))
        except ValueError:
            pass
    return vals


def validate_blueprint(
    blueprint: Dict[str, Any],
    evidence_cards: Optional[Dict[str, Any]] = None,
    max_tokens: int = MAX_BLUEPRINT_TOKENS,
) -> Dict[str, Any]:
    """Deterministically validates CLAIM_AND_DESIGN_BLUEPRINT.json."""
    errors: List[str] = []
    if not isinstance(blueprint, dict):
        return {"passed": False, "errors": ["Blueprint must be a JSON object."], "token_estimate": 0}

    tok_est = estimate_tokens(json.dumps(blueprint, ensure_ascii=False))
    if tok_est > max_tokens:
        errors.append(f"BLUEPRINT_TOO_LARGE: {tok_est} > {max_tokens} tokens.")

    aim_matrix = blueprint.get("aim_variable_matrix")
    if not isinstance(aim_matrix, list) or not aim_matrix:
        errors.append("MISSING_AIM_VARIABLE_MATRIX: aim_variable_matrix must be a non-empty list.")
    else:
        for idx, row in enumerate(aim_matrix, 1):
            if not isinstance(row, dict):
                errors.append(f"AIM_ROW_{idx}_INVALID")
                continue
            for req in ("aim", "variable", "instrument", "stat_test"):
                if not str(row.get(req) or "").strip():
                    errors.append(f"AIM_ROW_{idx}_MISSING_{req.upper()}")

    cards = (evidence_cards or {}).get("cards") or []
    card_by_cid = {
        str(c.get("cite_id") or c.get("id") or f"R{i:02d}"): c
        for i, c in enumerate(cards, 1)
    }

    claim_matrix = blueprint.get("claim_evidence_matrix")
    if not isinstance(claim_matrix, list) or not claim_matrix:
        errors.append("MISSING_CLAIM_EVIDENCE_MATRIX: claim_evidence_matrix must be a non-empty list.")
    else:
        if not card_by_cid and any(str(r.get("cite_id") or "").strip() or r.get("exact_number") is not None for r in claim_matrix if isinstance(r, dict)):
            errors.append("MISSING_EVIDENCE_CARDS: claim_evidence_matrix cites references/numbers but evidence_cards is empty.")
        for idx, row in enumerate(claim_matrix, 1):
            if not isinstance(row, dict):
                errors.append(f"CLAIM_ROW_{idx}_INVALID")
                continue
            if not str(row.get("claim") or "").strip():
                errors.append(f"CLAIM_ROW_{idx}_MISSING_CLAIM")
            cid = str(row.get("cite_id") or "").strip()
            if not cid:
                errors.append(f"CLAIM_ROW_{idx}_MISSING_CITE_ID")
                continue
            if card_by_cid and cid not in card_by_cid:
                errors.append(f"CLAIM_ROW_{idx}_UNKNOWN_CITE_ID:{cid}")
                continue
            exact_num = row.get("exact_number")
            if exact_num is not None and str(exact_num).strip() and cid in card_by_cid:
                card = card_by_cid[cid]
                card_texts = [
                    str(card.get("title") or ""),
                    str(card.get("model_or_population") or ""),
                    str(card.get("intervention") or ""),
                    str(card.get("sample_size") or ""),
                    json.dumps(card.get("verified_quantitative_findings") or [], ensure_ascii=False),
                    json.dumps(card.get("key_mechanistic_claims") or [], ensure_ascii=False),
                ]
                card_joined = " ".join(card_texts)
                card_nums = _extract_bp_numbers(card_joined)
                card_pvals = [
                    (pm_c.group(1), float(pm_c.group(2)))
                    for pm_c in re.finditer(r'\bp\s*(<=|<|≤|=)\s*(0?\.\d+)\b', card_joined, re.IGNORECASE)
                ]
                target_nums = _extract_bp_numbers(str(exact_num))
                m_exact_p = re.match(r'^\s*p\s*(?:<|≤|<=)\s*(0\.05|0\.01|0\.001)\s*$', str(exact_num), re.IGNORECASE)
                for t_val in target_nums:
                    if m_exact_p and abs(t_val - float(m_exact_p.group(1))) <= 1e-6:
                        thresh = float(m_exact_p.group(1))
                        if any(
                            (c_op in ("<", "≤", "<=") and 0 < c_val <= thresh)
                            or (c_op == "=" and 0 < c_val < thresh)
                            for c_op, c_val in card_pvals
                        ):
                            continue
                        errors.append(f"CLAIM_ROW_{idx}_NUMBER_NOT_IN_CARD:{cid}:{t_val}")
                        continue
                    matched = any(
                        abs(t_val - c_val) <= max(1e-4, 0.005 * abs(c_val))
                        or abs(t_val - c_val * 100.0) <= 0.05
                        or abs(t_val - c_val / 100.0) <= 1e-4
                        for c_val in card_nums
                    )
                    if not matched:
                        errors.append(f"CLAIM_ROW_{idx}_NUMBER_NOT_IN_CARD:{cid}:{t_val}")

    return {
        "passed": len(errors) == 0,
        "error_count": len(errors),
        "errors": errors,
        "token_estimate": tok_est,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-Token English-First Blueprint Validator.")
    parser.add_argument("--blueprint", required=True)
    parser.add_argument("--evidence-cards", default="")
    args = parser.parse_args(argv)

    with open(args.blueprint, "r", encoding="utf-8") as f:
        bp = json.load(f)
    cards = {}
    if args.evidence_cards and os.path.exists(args.evidence_cards):
        with open(args.evidence_cards, "r", encoding="utf-8") as f:
            cards = json.load(f)

    res = validate_blueprint(bp, cards)
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
