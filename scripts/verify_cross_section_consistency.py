#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_cross_section_consistency.py - Deterministic Cross-Section Terminology & Glossary Diff
Proposal-Nevisi Engine v14.3.6 (Universal Biomedical Architecture)

100% General-Purpose: Zero hardcoded project subjects.
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, List

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if _CURRENT_DIR not in sys.path:
    sys.path.insert(0, _CURRENT_DIR)

from core_policies import parse_proposal_sections
from proposal_structure_validator import ProposalStructureValidator


def verify_cross_section_glossary_and_terms(proposal_text: str) -> Dict[str, Any]:
    """
    Runs deterministic cross-section terminology consistency + Section 5 glossary
    term propagation checks across Sections 2, 4, 5, 6, 13, 14, 22, 23, 26, and 27.
    """
    term_res = ProposalStructureValidator.check_cross_section_terminology_consistency(proposal_text)
    sections = parse_proposal_sections(proposal_text or "")

    sec5 = sections.get(5, "")
    defined_acronyms: List[str] = []
    if sec5:
        for m in re.finditer(r'\((?:[^()]{0,60};\s*)?([A-Za-z][A-Za-z0-9\-]{1,12})\)', sec5):
            acr = m.group(1)
            if acr not in defined_acronyms:
                defined_acronyms.append(acr)

    downstream_text = " ".join(sections.get(s, "") for s in (2, 3, 4, 6, 9, 11, 13, 14, 22, 23, 26, 27))
    unused_defined_acronyms = [
        acr for acr in defined_acronyms
        if downstream_text.strip() and not re.search(rf'\b{re.escape(acr)}\b', downstream_text)
    ]

    is_consistent = bool(term_res.get("is_consistent", True))
    return {
        "is_consistent": is_consistent,
        "terminology_drifts_count": term_res.get("drifts_count", 0),
        "terminology_drifts": term_res.get("drifts", []),
        "sec5_defined_acronyms": defined_acronyms,
        "unused_sec5_acronyms_in_downstream": unused_defined_acronyms,
    }


def main():
    parser = argparse.ArgumentParser(description="Deterministic Cross-Section Terminology & Glossary Diff")
    parser.add_argument("proposal_md", help="Path to proposal.md")
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    with open(args.proposal_md, "r", encoding="utf-8") as f:
        text = f.read()
    res = verify_cross_section_glossary_and_terms(text)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print("Cross-Section Consistent:", res["is_consistent"])
        if res["terminology_drifts"]:
            print("Drifts:", res["terminology_drifts"])
    sys.exit(0 if res["is_consistent"] else 1)


if __name__ == "__main__":
    main()
