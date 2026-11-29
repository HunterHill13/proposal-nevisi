#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
context_slicer.py - Zero-Token Context Slicing Engine (v15.0)

Produces lean, isolated JSON slices for the 2 Layer-2 parallel critics and
for Round 1/2 surgical patching, enforcing assert_llm_input_safe() on all inputs.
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

from build_evidence_cards import assert_llm_input_safe, estimate_tokens

METHODOLOGY_SECTIONS = [
    "1", "2", "4", "5", "6", "7", "8", "9",
    "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "25", "26", "27",
]
EVIDENCE_SECTIONS = ["2", "3", "4", "28"]
COMPACT_SPEC_KEYS = (
    "topic",
    "title_fa",
    "title_en",
    "study_family",
    "framework",
    "target_condition",
    "population_or_model",
    "interventions_or_exposures",
    "primary_outcomes",
    "statistical_parameters",
)


def _load_safe_json(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    assert_llm_input_safe(path)
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def build_critic_slices(
    sections: Dict[str, str],
    spec: Optional[Dict[str, Any]] = None,
    biostats: Optional[Dict[str, Any]] = None,
    evidence_cards: Optional[Dict[str, Any]] = None,
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Builds CRITIC_SLICE_METHODOLOGY.json and CRITIC_SLICE_EVIDENCE.json."""
    norm_sections = {str(k): v for k, v in (sections or {}).items()}
    spec = spec or {}
    biostats = biostats or {}
    evidence_cards = evidence_cards or {}

    compact_spec = {k: spec[k] for k in COMPACT_SPEC_KEYS if k in spec}

    meth_sections = {k: norm_sections[k] for k in METHODOLOGY_SECTIONS if k in norm_sections}
    meth_payload: Dict[str, Any] = {
        "sections": meth_sections,
        "biostats_report": biostats,
        "compact_spec": compact_spec,
    }
    meth_payload["token_estimate"] = estimate_tokens(json.dumps(meth_payload, ensure_ascii=False))

    ev_sections = {k: norm_sections[k] for k in EVIDENCE_SECTIONS if k in norm_sections}
    ev_payload: Dict[str, Any] = {
        "sections": ev_sections,
        "evidence_cards": evidence_cards,
    }
    ev_payload["token_estimate"] = estimate_tokens(json.dumps(ev_payload, ensure_ascii=False))

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        with open(os.path.join(output_dir, "CRITIC_SLICE_METHODOLOGY.json"), "w", encoding="utf-8") as f:
            json.dump(meth_payload, f, ensure_ascii=False, indent=2)
        with open(os.path.join(output_dir, "CRITIC_SLICE_EVIDENCE.json"), "w", encoding="utf-8") as f:
            json.dump(ev_payload, f, ensure_ascii=False, indent=2)

    return {
        "methodology_slice": meth_payload,
        "evidence_slice": ev_payload,
    }


def build_patch_slice(
    sections: Dict[str, str],
    patch_plan: Dict[str, Any],
    evidence_cards: Optional[Dict[str, Any]] = None,
    output_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Builds SURGICAL_PATCH_CONTEXT.json for Round 1/2 surgical rewrites."""
    norm_sections = {str(k): v for k, v in (sections or {}).items()}
    target_ids = [str(s) for s in (patch_plan.get("sections_to_patch") or [])]
    target_set = set(target_ids)

    sliced_sections = {k: norm_sections[k] for k in target_ids if k in norm_sections}
    all_defects = patch_plan.get("defects") or patch_plan.get("prioritized_defects") or []
    filtered_defects = [
        d for d in all_defects
        if str(d.get("sec", "")) in target_set
    ]

    # Extract only R## or [n] cards referenced in defective sections
    combined_text = "\n".join(sliced_sections.values())
    r_keys = set(re.findall(r"\b(R\d{2})\b", combined_text))
    n_keys = {int(n) for n in re.findall(r"\[(\d+)\]", combined_text)}
    cards = (evidence_cards or {}).get("cards") or []
    relevant_cards = []
    for idx, c in enumerate(cards, 1):
        cid = str(c.get("cite_id") or c.get("id") or f"R{idx:02d}")
        if cid in r_keys or idx in n_keys:
            relevant_cards.append(c)

    payload: Dict[str, Any] = {
        "sections_to_patch": target_ids,
        "sections": sliced_sections,
        "defects": filtered_defects,
        "relevant_evidence_cards": relevant_cards,
    }
    payload["token_estimate"] = estimate_tokens(json.dumps(payload, ensure_ascii=False))

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        with open(os.path.join(output_dir, "SURGICAL_PATCH_CONTEXT.json"), "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    return payload


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-Token Context Slicer for Proposal-Nevisi Critics & Patching.")
    parser.add_argument("--sections-json", required=True, help="Path to proposal_sections.json")
    parser.add_argument("--spec-file", default="", help="Path to PROPOSAL_SPEC.json")
    parser.add_argument("--biostats", default="", help="Path to BIOSTATS_REPORT.json")
    parser.add_argument("--evidence-cards", default="", help="Path to EVIDENCE_CARDS.json")
    parser.add_argument("--patch-slice", default="", help="Optional path to REVISION_PATCH_PLAN.json for surgical patch slicing")
    parser.add_argument("--output-dir", required=True, help="Output directory for sliced JSON files")
    args = parser.parse_args(argv)

    sections_data = _load_safe_json(args.sections_json)
    if "sections" in sections_data and isinstance(sections_data["sections"], dict):
        sections_data = sections_data["sections"]
    evidence_cards = _load_safe_json(args.evidence_cards)

    if args.patch_slice:
        patch_plan = _load_safe_json(args.patch_slice)
        res = build_patch_slice(sections_data, patch_plan, evidence_cards=evidence_cards, output_dir=args.output_dir)
        print(json.dumps({
            "status": "OK",
            "mode": "patch_slice",
            "sections_to_patch": res["sections_to_patch"],
            "token_estimate": res["token_estimate"],
        }, ensure_ascii=False))
        return 0

    spec = _load_safe_json(args.spec_file)
    biostats = _load_safe_json(args.biostats)
    res = build_critic_slices(
        sections=sections_data,
        spec=spec,
        biostats=biostats,
        evidence_cards=evidence_cards,
        output_dir=args.output_dir,
    )
    print(json.dumps({
        "status": "OK",
        "mode": "critic_slices",
        "methodology_tokens": res["methodology_slice"]["token_estimate"],
        "evidence_tokens": res["evidence_slice"]["token_estimate"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
