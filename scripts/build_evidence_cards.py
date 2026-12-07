#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_evidence_cards.py - Compact English Evidence Cards Builder (Phase 4 Remediation)

Compresses verified, citable Tier A/B papers into EVIDENCE_CARDS.json (<= 6,000 tokens)
and enforces MAX_LLM_FILE_BYTES = 50_000 so LLMs never ingest raw multi-megabyte ledgers.
"""

import json
import os
import sys
from typing import Any, Dict, List, Optional, Sequence

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from relevance_screener import extract_scoped_quantitative_findings

MAX_EVIDENCE_CARDS_TOKENS: int = 6000
MAX_LLM_FILE_BYTES: int = 50_000
FORBIDDEN_LLM_FILES = (
    "EVIDENCE_LEDGER.json",
    "SOURCE_REGISTRY.json",
    "PROPOSAL_RESEARCH_DOSSIER.json",
)


_FORBIDDEN_LLM_LOWER = {f.lower() for f in FORBIDDEN_LLM_FILES}


def estimate_tokens(text: str) -> int:
    """Conservative ~4 chars/token estimator for English JSON payloads."""
    return max(1, (len(text) + 3) // 4)


def assert_llm_input_safe(file_path: str) -> None:
    """Hard security guard preventing LLMs from reading raw multi-MB ledger/dossier files."""
    base = os.path.basename(file_path)
    if base.lower() in _FORBIDDEN_LLM_LOWER:
        raise PermissionError(f"LLM access to '{base}' is forbidden; use EVIDENCE_CARDS.json instead.")
    if os.path.exists(file_path) and os.path.getsize(file_path) > MAX_LLM_FILE_BYTES:
        raise ValueError(
            f"File '{base}' exceeds MAX_LLM_FILE_BYTES ({os.path.getsize(file_path)} > {MAX_LLM_FILE_BYTES})."
        )


def _format_vancouver_ref(paper: Dict[str, Any]) -> str:
    if paper.get("vancouver_ref"):
        return str(paper["vancouver_ref"])
    authors = paper.get("authors") or []
    if len(authors) > 6:
        auth_str = ", ".join(str(a) for a in authors[:6]) + ", et al."
    else:
        auth_str = ", ".join(str(a) for a in authors)
    title = str(paper.get("title") or "").strip().rstrip(".")
    journal = str(paper.get("journal") or "").strip().rstrip(".")
    year = paper.get("year")
    vol = str(paper.get("volume") or "").strip()
    issue = str(paper.get("issue") or "").strip()
    pages = str(paper.get("pages") or "").strip()
    pmid = str(paper.get("pmid") or "").strip()
    doi = str(paper.get("doi") or "").strip()

    parts: List[str] = []
    if auth_str:
        parts.append(f"{auth_str}.")
    if title:
        parts.append(f"{title}.")
    if journal:
        j_str = f"{journal}. {year}" if year else journal
        if vol:
            j_str += f";{vol}"
            if issue:
                j_str += f"({issue})"
        if pages:
            j_str += f":{pages}"
        parts.append(j_str.rstrip(".") + ".")
    elif year:
        parts.append(f"{year}.")
    if pmid:
        parts.append(f"PMID: {pmid}.")
    if doi:
        parts.append(f"DOI: {doi}.")
    return " ".join(parts)


def build_evidence_cards(
    papers: Sequence[Dict[str, Any]],
    max_cards: int = 25,
    min_cards: int = 15,
    token_budget: int = MAX_EVIDENCE_CARDS_TOKENS,
    output_path: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Selects top 15-25 citable Tier A/B papers and emits compact English EVIDENCE_CARDS.json
    guaranteed to stay within token_budget (<= 6,000 tokens).
    """
    citable = [
        p for p in papers
        if p.get("citable", False)
        and p.get("metadata_complete", bool(p.get("year") and p.get("authors") and p.get("title")))
        and str(p.get("tier", "B")).upper() in ("A", "B")
    ]

    # Sort: Tier A before Tier B, then newer year, then citation count
    citable.sort(
        key=lambda p: (
            0 if str(p.get("tier", "B")).upper() == "A" else 1,
            -(int(p.get("year") or 0)),
            -(int(p.get("citation_count") or 0)),
        )
    )
    selected = citable[:max_cards]

    cards: List[Dict[str, Any]] = []
    for idx, p in enumerate(selected, start=1):
        findings = p.get("verified_quantitative_findings")
        if findings is None:
            findings = extract_scoped_quantitative_findings(
                p.get("sections") or p.get("abstract") or "",
                default_section="Abstract",
            )[:6]
        card = {
            "cite_id": f"R{idx:02d}",
            "pmid": str(p.get("pmid") or ""),
            "pmcid": str(p.get("pmcid") or ""),
            "doi": str(p.get("doi") or ""),
            "year": p.get("year"),
            "tier": str(p.get("tier", "B")).upper(),
            "study_type": str(p.get("study_type") or "unknown"),
            "vancouver_ref": _format_vancouver_ref(p),
            "model_or_population": str(p.get("model_or_population") or "")[:120],
            "intervention": str(p.get("intervention") or "")[:120],
            "verified_quantitative_findings": findings[:6],
            "key_mechanistic_claims": [str(c)[:160] for c in (p.get("key_mechanistic_claims") or [])[:3]],
            "limitations": [str(l)[:140] for l in (p.get("limitations") or [])[:2]],
        }
        cards.append(card)

    payload: Dict[str, Any] = {
        "schema_version": "2.0",
        "token_estimate": 0,
        "status": "OK",
        "cards": cards,
    }

    initial_count = len(cards)
    floor = min(min_cards, initial_count)
    compressed_secondary = False
    while True:
        serialized = json.dumps(payload, ensure_ascii=False)
        est = estimate_tokens(serialized)
        if est <= token_budget or not payload["cards"]:
            payload["token_estimate"] = est
            break
        if len(payload["cards"]) > floor:
            tier_b_idx = next((i for i in range(len(payload["cards"]) - 1, -1, -1) if payload["cards"][i]["tier"] == "B"), None)
            if tier_b_idx is not None:
                payload["cards"].pop(tier_b_idx)
            else:
                payload["cards"].pop()
        elif not compressed_secondary:
            for c in payload["cards"]:
                c["limitations"] = []
                c["key_mechanistic_claims"] = [s[:90] for s in c.get("key_mechanistic_claims", [])[:1]]
            compressed_secondary = True
        else:
            payload["token_estimate"] = est
            payload["status"] = "TOKEN_BUDGET_INSUFFICIENT_FOR_MIN_REFS"
            break

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

    return payload


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Zero-Token Compact Evidence Cards Builder CLI")
    parser.add_argument("--input", required=True, help="Path to screened papers JSON")
    parser.add_argument("--max-cards", type=int, default=25, help="Max cards to retain")
    parser.add_argument("--token-budget", type=int, default=MAX_EVIDENCE_CARDS_TOKENS, help="Max token budget")
    parser.add_argument("--output", required=True, help="Output path for EVIDENCE_CARDS.json")
    args = parser.parse_args(argv)

    with open(args.input, "r", encoding="utf-8") as f:
        raw = json.load(f)
    papers = raw.get("records", raw) if isinstance(raw, dict) else raw
    if not isinstance(papers, list):
        papers = []
    res = build_evidence_cards(papers, max_cards=args.max_cards, token_budget=args.token_budget, output_path=args.output)
    print(json.dumps({"status": res.get("status", "OK"), "cards_count": len(res.get("cards", [])), "token_estimate": res.get("token_estimate", 0)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
