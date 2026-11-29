#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
relevance_screener.py - Concept-Intersection Tier-A Gate & Section-Scoped Quantitative Extractor
Proposal-Nevisi Engine (Phase 4 Remediation)

Prevents off-topic papers (e.g., breastfeeding/multivitamin/aspirin) from entering Tier A
and prevents Materials & Methods reagent concentrations (streptomycin, qPCR primers,
MitoTracker, MTT) from being extracted as therapeutic doses or IC50 values.
"""

import re
from typing import Any, Dict, List, Optional, Sequence, Set


REAGENT_STOPLIST: Set[str] = {
    "streptomycin", "penicillin", "amphotericin", "gentamicin", "fbs",
    "fetal bovine serum", "pbs", "dmso", "mtt", "mts", "wst-1", "cck-8",
    "dapi", "hoechst", "mitotracker", "propidium iodide", "annexin",
    "primer", "primers", "probe", "antibody", "antibodies", "trizol",
    "ripa", "tween", "triton", "bsa", "agarose", "edta", "trypsin",
    "paraformaldehyde", "pfa", "hepes", "glutamine", "pyruvate",
    "sirna", "shrna", "sgrna", "cdna", "mrna", "membrane", "filter",
    "buffer", "saline", "collagenase", "hyaluronidase", "dnase",
    "rnase", "dextran", "matrigel", "poly-hema", "lipofectamine",
    "coating", "blocking", "skim milk", "crystal violet", "edu",
    "staining", "wash", "diluted", "stock solution",
}

_METHODS_SECTION_RE = re.compile(
    r"^\s*(?:#{1,4}\s*)?(?:materials?\s+and\s+methods?|material\s+and\s+method|methods?|methodology|"
    r"experimental\s+procedures?|experimental\s+section|star\s+methods|"
    r"cell\s+culture|reagents?|qpcr\s+protocol|western\s+blot\s+protocol)\b",
    re.IGNORECASE,
)
_STOP_SECTION_RE = re.compile(
    r"^\s*(?:#{1,4}\s*)?(?:introduction|background|references?|bibliography|"
    r"acknowledgments?|acknowledgements?|funding|conflicts?\s+of\s+interest|supplementary)\b",
    re.IGNORECASE,
)
_RESULTS_SECTION_RE = re.compile(
    r"^\s*(?:#{1,4}\s*)?(?:abstract|results?|findings?|discussion|conclusions?|table\s+\d+)\b",
    re.IGNORECASE,
)

_QUANT_METRIC_RE = re.compile(
    r"(?:\b(?:IC50|EC50|GI50|LC50)\s*(?:[:=≈~]|\bof\b|\bwas\b)?\s*\d+(?:\.\d+)?(?:\s*(?:uM|µM|μM|mM|nM|mg/ml|ug/ml|µg/ml|μg/ml|mg/kg|%))?|"
    r"\bp\s*[<≤=]\s*0\.\d+|"
    r"\b(?:AOR|OR|HR|AUC|CI)\s*[:=]\s*\d+(?:\.\d+)?|"
    r"\b\d+(?:\.\d+)?\s*(?:uM|µM|μM|mM|nM|mg/ml|ug/ml|µg/ml|μg/ml|mg/kg|%))",
    re.IGNORECASE,
)


def screen_paper_relevance(
    paper: Dict[str, Any],
    intervention_terms: Sequence[str],
    disease_or_model_terms: Sequence[str],
    mechanistic_bridge_terms: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Concept-Intersection Gate:
    - Tier A requires matching BOTH intervention/exposure axis AND disease/model/population axis
      (or intervention + verified mechanistic bridge).
    - Tier B requires matching at least one core axis with no off-topic mismatch.
    - Papers matching zero axes receive relevant=False, tier='EXCLUDE'.
    """
    pmid = str(paper.get("pmid") or paper.get("id") or "")
    raw_title = str(paper.get("title") or "").strip()
    pub_types = str(paper.get("publication_type") or paper.get("pub_type") or "").lower()
    if (
        raw_title.lower().startswith("retracted:")
        or paper.get("is_retracted") is True
        or "retracted publication" in pub_types
    ):
        return {
            "pmid": pmid,
            "relevant": False,
            "tier": "EXCLUDE",
            "matched_axes": [],
            "reason": "Retracted publication excluded.",
        }
    text = (raw_title + " " + str(paper.get("abstract") or "")).lower()

    def _matches(terms: Sequence[str]) -> List[str]:
        hits: List[str] = []
        for t in terms:
            t_clean = str(t).strip().lower()
            if len(t_clean) < 2:
                continue
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(t_clean)}(?![A-Za-z0-9])", text):
                hits.append(t_clean)
        return hits

    int_hits = _matches(intervention_terms)
    dis_hits = _matches(disease_or_model_terms)
    bridge_hits = _matches(mechanistic_bridge_terms or [])

    matched_axes: List[str] = []
    if int_hits:
        matched_axes.append("intervention")
    if dis_hits:
        matched_axes.append("disease_or_model")
    if bridge_hits:
        matched_axes.append("mechanistic_bridge")

    if int_hits and (dis_hits or bridge_hits):
        return {
            "pmid": pmid,
            "relevant": True,
            "tier": "A",
            "matched_axes": matched_axes,
            "reason": f"Concept intersection satisfied ({', '.join(matched_axes)}).",
        }
    if not [t for t in intervention_terms if str(t).strip()] and dis_hits and (bridge_hits or len(dis_hits) >= 2):
        return {
            "pmid": pmid,
            "relevant": True,
            "tier": "A",
            "matched_axes": matched_axes,
            "reason": f"Descriptive/diagnostic multi-concept match ({', '.join(matched_axes)}).",
        }
    if int_hits or dis_hits:
        return {
            "pmid": pmid,
            "relevant": True,
            "tier": "B",
            "matched_axes": matched_axes,
            "reason": f"Partial single-axis match ({', '.join(matched_axes)}); downgraded to Tier B.",
        }
    return {
        "pmid": pmid,
        "relevant": False,
        "tier": "EXCLUDE",
        "matched_axes": [],
        "reason": "Unrelated topic (failed concept-intersection gate).",
    }


def filter_relevant_papers(
    papers: Sequence[Dict[str, Any]],
    intervention_terms: Sequence[str],
    disease_or_model_terms: Sequence[str],
    mechanistic_bridge_terms: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    """Filters out EXCLUDE papers and annotates surviving papers with tier and screening metadata."""
    kept: List[Dict[str, Any]] = []
    for p in papers:
        res = screen_paper_relevance(p, intervention_terms, disease_or_model_terms, mechanistic_bridge_terms)
        if res["relevant"] and res["tier"] != "EXCLUDE":
            item = dict(p)
            item["tier"] = res["tier"]
            item["relevance_screening"] = res
            kept.append(item)
    return kept


def _near_reagent_stoplist(tokens: List[str], idx: int, window: int = 8) -> bool:
    lo = max(0, idx - window)
    hi = min(len(tokens), idx + window + 1)
    span_words = [w.rstrip(".,;:)]") for w in tokens[lo:hi]]
    span_text = " ".join(span_words)
    for stop in REAGENT_STOPLIST:
        if " " in stop:
            if stop in span_text:
                return True
        elif stop in span_words:
            return True
    return False


def extract_scoped_quantitative_findings(
    sections_or_text: Any,
    default_section: str = "Abstract",
) -> List[Dict[str, str]]:
    """
    Extracts quantitative findings ONLY from Abstract, Results, and Results tables.
    Strictly skips Materials and Methods / Methods / Cell Culture / Reagents / Protocol blocks,
    and rejects any number within a +/- 8 word window of REAGENT_STOPLIST terms.
    """
    findings: List[Dict[str, str]] = []
    if isinstance(sections_or_text, dict):
        blocks: List[tuple[str, str]] = []
        for sec_name, sec_body in sections_or_text.items():
            name_s = str(sec_name)
            if _METHODS_SECTION_RE.match(name_s):
                continue
            if _RESULTS_SECTION_RE.match(name_s) or name_s.lower() in ("abstract", "results", "tables"):
                blocks.append((name_s, str(sec_body or "")))
    else:
        raw_text = str(sections_or_text or "")
        blocks = []
        current_name = default_section
        buf: List[str] = []
        in_methods = False
        for line in raw_text.splitlines():
            stripped = line.strip()
            if _METHODS_SECTION_RE.match(stripped) or _STOP_SECTION_RE.match(stripped):
                if buf and not in_methods:
                    blocks.append((current_name, "\n".join(buf)))
                buf = []
                in_methods = True
                current_name = stripped
                continue
            if _RESULTS_SECTION_RE.match(stripped):
                if buf and not in_methods:
                    blocks.append((current_name, "\n".join(buf)))
                buf = []
                in_methods = False
                current_name = stripped
                continue
            if not in_methods:
                buf.append(line)
        if buf and not in_methods:
            blocks.append((current_name, "\n".join(buf)))

    for sec_label, body in blocks:
        for sent in re.split(r"(?<=[.!?])\s+|\n+", body):
            sent_clean = sent.strip()
            if not sent_clean:
                continue
            tokens = [t.rstrip(".,;:)]") for t in re.findall(r"[a-zA-Z0-9\.\-/µμ.,;:)\]]+", sent_clean.lower())]
            for m in _QUANT_METRIC_RE.finditer(sent_clean):
                val_str = m.group(0).strip()
                # Find approximate token index of match
                prefix_tokens = re.findall(r"[a-zA-Z0-9\.\-/µμ.,;:)\]]+", sent_clean[: m.start()].lower())
                tok_idx = len(prefix_tokens)
                if _near_reagent_stoplist(tokens, tok_idx, window=8):
                    continue
                val_low = val_str.lower()
                if val_low.startswith(("ic50", "ec50", "gi50", "lc50")):
                    metric_name = val_str[:4].upper()
                    num_m = re.match(
                        r"^(?:IC50|EC50|GI50|LC50)\s*(?:[:=≈~]|\bof\b|\bwas\b)?\s*(\d+(?:\.\d+)?(?:\s*(?:uM|µM|μM|mM|nM|mg/ml|ug/ml|µg/ml|μg/ml|mg/kg|%))?)",
                        val_str,
                        re.IGNORECASE,
                    )
                    if num_m:
                        val_str = num_m.group(1).strip()
                elif val_low.startswith("p"):
                    metric_name = "p_value"
                elif val_low.startswith("aor"):
                    metric_name = "AOR"
                elif val_low.startswith("or"):
                    metric_name = "OR"
                elif val_low.startswith("hr"):
                    metric_name = "HR"
                elif val_low.startswith("auc"):
                    metric_name = "AUC"
                elif val_low.startswith("ci"):
                    metric_name = "CI"
                else:
                    # Standalone concentration/percentage must have an outcome/effect anchor verb
                    anchor_verbs = (
                        "inhibited", "reduced", "increased", "ic50", "ec50", "gi50", "lc50",
                        "viability", "survival", "mortality", "sensitivity", "specificity",
                        "prevalence", "che", "oop", "apoptosis", "proliferation", "efficacy",
                    )
                    if not any(v in sent_clean.lower() for v in anchor_verbs):
                        continue
                    metric_name = "concentration_or_rate"
                findings.append({
                    "metric": metric_name,
                    "value": val_str,
                    "source_section": sec_label,
                    "verbatim_quote": sent_clean[:280],
                })
    return findings


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    import json
    import os
    parser = argparse.ArgumentParser(description="Zero-Token Concept-Intersection Relevance Screener CLI")
    parser.add_argument("--input", required=True, help="Path to raw papers JSON")
    parser.add_argument("--interventions", default="", help="Comma-separated intervention terms")
    parser.add_argument("--diseases", default="", help="Comma-separated disease/model terms")
    parser.add_argument("--output", required=True, help="Output path for screened JSON")
    args = parser.parse_args(argv)

    with open(args.input, "r", encoding="utf-8") as f:
        raw = json.load(f)
    papers = raw.get("records", raw) if isinstance(raw, dict) else raw
    if not isinstance(papers, list):
        papers = []
    int_terms = [t.strip() for t in args.interventions.split(",") if t.strip()]
    dis_terms = [t.strip() for t in args.diseases.split(",") if t.strip()]
    screened = filter_relevant_papers(papers, int_terms, dis_terms)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump({"count": len(screened), "records": screened}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"input_count": len(papers), "screened_count": len(screened)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
