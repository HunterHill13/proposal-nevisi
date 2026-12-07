#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
context_slicer.py - Zero-Token Context Slicing Engine (v15.0)

Produces lean, isolated JSON slices for the 2 Layer-2 parallel critics and
for Round 1/2 surgical patching, enforcing FORBIDDEN_LLM_FILES access control.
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

from build_evidence_cards import FORBIDDEN_LLM_FILES, estimate_tokens
from deterministic_proposal_gate import _expand_citation_brackets

MAX_METHODOLOGY_SLICE_TOKENS = 20000
MAX_DELTA_SLICE_TOKENS = 9000
MAX_EVIDENCE_SLICE_TOKENS = 16000


def estimate_multilingual_tokens(text: str) -> int:
    """Script-aware token estimator: ~1.8 chars/token for Persian/Arabic, ~4 chars/token for ASCII/JSON."""
    if not text:
        return 0
    persian_chars = sum(1 for ch in text if "\u0600" <= ch <= "\u06FF")
    other_chars = len(text) - persian_chars
    return int(round((persian_chars / 1.8) + (other_chars / 4.0)))

METHODOLOGY_SECTIONS = [
    "1", "2", "4", "5", "6", "7", "8", "9", "10",
    "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
    "21", "22", "23", "24", "25", "26", "27",
]
EVIDENCE_SECTIONS = ["2", "3", "4", "28"]
_DELTA_DEPENDENCY_MAP: Dict[str, List[str]] = {
    "6": ["6", "11", "22", "23", "27"],
    "11": ["6", "11", "22", "23", "27"],
    "22": ["11", "22", "23", "27"],
    "23": ["6", "11", "22", "23"],
    "27": ["11", "22", "27"],
}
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


def _trim_cards_for_budget(evidence_cards: Dict[str, Any]) -> Dict[str, Any]:
    """Trims non-essential bibliographic metadata from evidence cards while preserving all quantitative/factual fields."""
    if not isinstance(evidence_cards, dict):
        return evidence_cards
    keep_keys = {
        "cite_id", "id", "pmid", "doi", "title", "year", "sample_size",
        "model_or_population", "intervention", "verified_quantitative_findings",
        "key_mechanistic_claims", "abstract",
    }
    trimmed_cards = [
        {k: v for k, v in c.items() if k in keep_keys} if isinstance(c, dict) else c
        for c in (evidence_cards.get("cards") or [])
    ]
    return {**evidence_cards, "cards": trimmed_cards}


def _chunk_sections_for_budget(
    base_prefix: Dict[str, Any],
    sections_dict: Dict[str, str],
    token_budget: int,
) -> List[Dict[str, Any]]:
    """Splits sections deterministically into ordered chunks without truncating any section text."""
    chunks: List[Dict[str, Any]] = []
    cur_secs: Dict[str, str] = {}
    for sid, txt in sections_dict.items():
        candidate = {**base_prefix, "sections": {**cur_secs, sid: txt}}
        if cur_secs and estimate_multilingual_tokens(json.dumps(candidate, ensure_ascii=False)) > token_budget:
            chunks.append({
                "chunk_index": len(chunks) + 1,
                "sections": cur_secs,
                "token_estimate": estimate_multilingual_tokens(json.dumps({**base_prefix, "sections": cur_secs}, ensure_ascii=False)),
            })
            cur_secs = {sid: txt}
        else:
            cur_secs[sid] = txt
    if cur_secs or not chunks:
        chunks.append({
            "chunk_index": len(chunks) + 1,
            "sections": cur_secs,
            "token_estimate": estimate_multilingual_tokens(json.dumps({**base_prefix, "sections": cur_secs}, ensure_ascii=False)),
        })
    return chunks


def _load_safe_json(path: Optional[str]) -> Dict[str, Any]:
    if not path:
        return {}
    base = os.path.basename(path)
    if base.lower() in {f.lower() for f in FORBIDDEN_LLM_FILES}:
        raise PermissionError(f"LLM access to '{base}' is forbidden; use EVIDENCE_CARDS.json instead.")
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
    citation_map: Optional[Dict[str, str]] = None,
    delta_sections: Optional[List[str]] = None,
    max_methodology_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    """Builds CRITIC_SLICE_METHODOLOGY.json and CRITIC_SLICE_EVIDENCE.json with cache-friendly prefix ordering."""
    if max_methodology_tokens is None:
        max_methodology_tokens = MAX_DELTA_SLICE_TOKENS if delta_sections else MAX_METHODOLOGY_SLICE_TOKENS
    norm_sections = {str(k): v for k, v in (sections or {}).items()}
    spec = spec or {}
    biostats = biostats or {}
    evidence_cards = evidence_cards or {}

    compact_spec = {k: spec[k] for k in COMPACT_SPEC_KEYS if k in spec}

    # Delta Re-Critique: expand delta_sections with direct dependencies, summarize untouched sections
    if delta_sections:
        active_set = set()
        for ds in delta_sections:
            ds_str = str(ds)
            active_set.add(ds_str)
            active_set.update(_DELTA_DEPENDENCY_MAP.get(ds_str, []))
        meth_sections = {
            k: (norm_sections[k] if k in active_set else norm_sections[k].splitlines()[0][:140] + " [UNCHANGED_SUMMARY]")
            for k in METHODOLOGY_SECTIONS if k in norm_sections
        }
    else:
        meth_sections = {k: norm_sections[k] for k in METHODOLOGY_SECTIONS if k in norm_sections}

    # Immutable prefix keys FIRST for 100% Prompt Caching, mutable "sections" LAST
    meth_prefix = {"compact_spec": compact_spec, "biostats_report": biostats}
    meth_payload: Dict[str, Any] = {**meth_prefix, "sections": meth_sections}
    est_meth = estimate_multilingual_tokens(json.dumps(meth_payload, ensure_ascii=False))
    if est_meth > max_methodology_tokens:
        chunks = _chunk_sections_for_budget(meth_prefix, meth_sections, max_methodology_tokens)
        meth_payload["budget_overflow"] = True
        meth_payload["chunks"] = chunks
        meth_payload["token_estimate"] = max(c["token_estimate"] for c in chunks)
    else:
        meth_payload["budget_overflow"] = False
        meth_payload["token_estimate"] = est_meth

    ev_sections = {k: norm_sections[k] for k in EVIDENCE_SECTIONS if k in norm_sections}
    ev_prefix = {"evidence_cards": evidence_cards, "citation_map": citation_map or {}}
    ev_payload: Dict[str, Any] = {**ev_prefix, "sections": ev_sections}
    est_ev = estimate_multilingual_tokens(json.dumps(ev_payload, ensure_ascii=False))
    if est_ev > MAX_EVIDENCE_SLICE_TOKENS:
        trimmed_cards = _trim_cards_for_budget(evidence_cards)
        ev_prefix = {"evidence_cards": trimmed_cards, "citation_map": citation_map or {}}
        ev_payload = {**ev_prefix, "sections": ev_sections}
        est_ev = estimate_multilingual_tokens(json.dumps(ev_payload, ensure_ascii=False))
    if est_ev > MAX_EVIDENCE_SLICE_TOKENS:
        ev_chunks = _chunk_sections_for_budget(ev_prefix, ev_sections, MAX_EVIDENCE_SLICE_TOKENS)
        ev_payload["budget_overflow"] = True
        ev_payload["chunks"] = ev_chunks
        ev_payload["token_estimate"] = max(c["token_estimate"] for c in ev_chunks)
    else:
        ev_payload["budget_overflow"] = False
        ev_payload["token_estimate"] = est_ev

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
    citation_map: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Builds SURGICAL_PATCH_CONTEXT.json for Round 1/2 surgical rewrites using CITATION_MAP.json."""
    norm_sections = {str(k): v for k, v in (sections or {}).items()}
    target_ids = [str(s) for s in (patch_plan.get("sections_to_patch") or [])]
    target_set = set(target_ids)

    sliced_sections = {k: norm_sections[k] for k in target_ids if k in norm_sections}
    all_defects = patch_plan.get("defects") or patch_plan.get("prioritized_defects") or []
    filtered_defects = [
        d for d in all_defects
        if str(d.get("sec", "")) in target_set
    ]

    # Expand [1-3], [1, 2, 5] and resolve via CITATION_MAP.json -> cite_id (Rxx)
    combined_text = "\n".join(sliced_sections.values())
    r_keys = set(re.findall(r"\b(R\d{2})\b", combined_text))
    n_nums = _expand_citation_brackets(combined_text)
    cmap = citation_map or {}
    cards = (evidence_cards or {}).get("cards") or []
    card_by_cid = {
        str(c.get("cite_id") or c.get("id") or f"R{idx:02d}"): c
        for idx, c in enumerate(cards, 1)
    }

    ordered_cids: List[str] = []
    if cmap:
        for n in n_nums:
            mapped_cid = cmap.get(str(n))
            if mapped_cid and mapped_cid in card_by_cid and mapped_cid not in ordered_cids:
                ordered_cids.append(mapped_cid)
    else:
        # Fallback: match PMID/DOI from Section 28 line [n] if present, else 1-based index
        sec28 = norm_sections.get("28", "")
        sec28_lines = {}
        for ln in sec28.splitlines():
            m = re.match(r"^\s*(?:\[(\d+)\]|(\d+)\.)\s*(.+)$", ln.strip())
            if m:
                idx_num = int(m.group(1) or m.group(2))
                sec28_lines[idx_num] = m.group(3)
        def _norm_doi_str(raw_d: Any) -> str:
            d = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", str(raw_d or "").strip(), flags=re.IGNORECASE).lower().rstrip(".,;")
            while d.endswith(")") and d.count(")") > d.count("("):
                d = d[:-1].rstrip(".,;")
            return d

        for n in n_nums:
            line = sec28_lines.get(n, "")
            pm = re.search(r"PMID:\s*(\d+)", line, re.IGNORECASE)
            dm = re.search(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", line)
            matched_cid = None
            if pm:
                for cid, c in card_by_cid.items():
                    if str(c.get("pmid", "")) == pm.group(1):
                        matched_cid = cid
                        break
            if not matched_cid and dm:
                target_doi = _norm_doi_str(dm.group(0))
                for cid, c in card_by_cid.items():
                    if target_doi and _norm_doi_str(c.get("doi")) == target_doi:
                        matched_cid = cid
                        break
            if not matched_cid and 1 <= n <= len(cards):
                matched_cid = str(cards[n - 1].get("cite_id") or cards[n - 1].get("id") or f"R{n:02d}")
            if matched_cid and matched_cid not in ordered_cids:
                ordered_cids.append(matched_cid)

    for rk in sorted(r_keys):
        if rk in card_by_cid and rk not in ordered_cids:
            ordered_cids.append(rk)

    relevant_cards = [card_by_cid[cid] for cid in ordered_cids if cid in card_by_cid]

    payload: Dict[str, Any] = {
        "sections_to_patch": target_ids,
        "relevant_evidence_cards": relevant_cards,
        "defects": filtered_defects,
        "sections": sliced_sections,
    }
    payload["token_estimate"] = estimate_multilingual_tokens(json.dumps(payload, ensure_ascii=False))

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
    parser.add_argument("--citation-map", default="", help="Path to CITATION_MAP.json")
    parser.add_argument("--delta-sections", default="", help="Comma-separated section IDs for delta re-critique")
    parser.add_argument("--patch-slice", default="", help="Optional path to REVISION_PATCH_PLAN.json for surgical patch slicing")
    parser.add_argument("--output-dir", required=True, help="Output directory for sliced JSON files")
    args = parser.parse_args(argv)

    sections_data = _load_safe_json(args.sections_json)
    if "sections" in sections_data and isinstance(sections_data["sections"], dict):
        sections_data = sections_data["sections"]
    evidence_cards = _load_safe_json(args.evidence_cards)
    citation_map = _load_safe_json(args.citation_map)

    if args.patch_slice:
        patch_plan = _load_safe_json(args.patch_slice)
        res = build_patch_slice(
            sections_data,
            patch_plan,
            evidence_cards=evidence_cards,
            output_dir=args.output_dir,
            citation_map=citation_map,
        )
        print(json.dumps({
            "status": "OK",
            "mode": "patch_slice",
            "sections_to_patch": res["sections_to_patch"],
            "token_estimate": res["token_estimate"],
        }, ensure_ascii=False))
        return 0

    spec = _load_safe_json(args.spec_file)
    biostats = _load_safe_json(args.biostats)
    delta_list = [s.strip() for s in args.delta_sections.split(",") if s.strip()] if args.delta_sections else None
    res = build_critic_slices(
        sections_data,
        spec=spec,
        biostats=biostats,
        evidence_cards=evidence_cards,
        output_dir=args.output_dir,
        citation_map=citation_map,
        delta_sections=delta_list,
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
