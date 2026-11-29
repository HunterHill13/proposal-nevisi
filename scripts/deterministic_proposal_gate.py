#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
deterministic_proposal_gate.py - Layer 1 Zero-Token Python Gate (Phase 5 Remediation)

Runs all mechanical checks in pure Python (0 LLM tokens) before any LLM critic is invoked:
1. Exact 28-section alignment with SECTION_SPECS in core_policies.py.
2. Vancouver bibliography & monotonic in-text citation [1], [2], [1-3], [1, 3-5] binding + EVIDENCE_CARDS.json match.
3. 6-author Vancouver rule (both >6 without et al. and premature et al. with <6 authors).
4. Persian typography (ZWNJ), Section 11 variable table linting, banned AI clichés, and unresolved placeholders.
5. Section 22 numeric alignment & sha256_hash integrity with BIOSTATS_REPORT.json.
6. Balanced $$ and single-$ LaTeX / OMML math validation + raw LaTeX leak check (HARD-05).
7. Cross-domain contamination check (HARD-04) and cross-section terminology consistency.
"""

import hashlib
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from core_policies import (
    SECTION_SPECS,
    classify_study_archetype,
    normalize_digits_to_ascii,
    parse_proposal_sections,
)
from persian_medical_typography_linter import (
    PersianMedicalTypographyLinter,
    detect_intra_sentence_phrase_echo,
    lint_section11_variable_table,
)
from citation_tracker import (
    audit_vancouver_range_and_sentence_case,
    detect_uncited_factual_claims,
)
from scientific_academic_humanizer import PersianAIClicheEngine
from verify_biostatistics import BiostatisticalValidator
from verify_cross_section_consistency import verify_cross_section_glossary_and_terms

BANNED_PLACEHOLDERS = (
    "TODO",
    "TBD",
    "SAMPLE_SIZE_REQUIRES_INPUT",
    "REQUIRES_VERIFIED_CULTURE_MEDIUM",
    "MISSING_ANIMAL_MODEL_SPEC",
    "RPMI-1640 یا Ham's F-12K",
    "موش Balb/c یا رت ویستار",
)

_NON_CITATION_PREFIX_RE = re.compile(
    r"(?:بازه|در\s+بازه|∈|\bin\b|\bE\s*=|\bE\s*∈|interval|range|[∈=])\s*$",
    re.IGNORECASE,
)
_CIT_INNER_RE = re.compile(r"^\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*$")

_CELLULAR_LEAK_BASE_TERMS = [
    r"MTT", r"IC50", r"Annexin\s*V", r"Chou-Talalay", r"DMEM", r"RPMI-1640", r"FBS",
]


def _build_cellular_leak_regex() -> re.Pattern:
    terms = list(_CELLULAR_LEAK_BASE_TERMS)
    reg_path = os.path.join(os.path.dirname(__file__), "..", "resources", "cell_line_media_registry.json")
    if os.path.exists(reg_path):
        try:
            with open(reg_path, "r", encoding="utf-8") as f:
                reg = json.load(f)
            for k in reg.keys():
                if not str(k).startswith("_") and len(str(k).strip()) >= 3:
                    terms.append(re.escape(str(k).strip()))
        except Exception:
            pass
    return re.compile(r"\b(?:" + "|".join(terms) + r")\b", re.IGNORECASE)


_CELLULAR_LEAK_RE = _build_cellular_leak_regex()
_NON_CELLULAR_ARCHETYPES = {
    "clinical_rct",
    "health_systems",
    "epidemiological",
    "diagnostic",
    "scoping_review",
    "narrative_review",
    "usability",
}


def _defect(sec: int, sev: str, code: str, issue: str, fix: str, quote: str = "") -> Dict[str, Any]:
    return {
        "sec": sec,
        "sev": sev,
        "code": code,
        "quote": quote[:160],
        "issue": issue,
        "fix": fix,
    }


def _expand_citation_brackets(body: str) -> List[int]:
    """Extracts and expands [1], [1, 2, 5], [1-3], [1-3, 5] while ignoring math intervals and tags."""
    nums: List[int] = []
    for m in re.finditer(r"\[([^\[\]\n]+)\]", body):
        inner = m.group(1).strip()
        if not _CIT_INNER_RE.match(inner):
            continue
        prefix = body[max(0, m.start() - 24):m.start()]
        if _NON_CITATION_PREFIX_RE.search(prefix):
            continue
        for part in inner.split(","):
            part = part.strip()
            range_m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", part)
            if range_m:
                start_n = int(range_m.group(1))
                end_n = int(range_m.group(2))
                if start_n <= end_n and (end_n - start_n) <= 50:
                    nums.extend(range(start_n, end_n + 1))
                else:
                    nums.extend([start_n, end_n])
            else:
                nums.append(int(part))
    return nums


def _parse_sec28_references(sec28_text: str) -> List[Tuple[int, str, str]]:
    """Parses both '[N] ...' and 'N. ...' Vancouver reference lines."""
    refs: List[Tuple[int, str, str]] = []
    for raw_ln in sec28_text.splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        m = re.match(r"^(?:\[(\d+)\]|(\d+)\.)\s*(.+)$", ln)
        if m:
            num = int(m.group(1) or m.group(2))
            refs.append((num, ln, m.group(3).strip()))
    return refs


def _extract_authors_and_et_al(ref_body: str) -> Tuple[List[str], bool]:
    """Extracts author list before title boundary without breaking on initials like 'Smith J.A.,'."""
    et_al_m = re.search(r"\bet\s+al\.?", ref_body, re.IGNORECASE)
    has_et_al = bool(et_al_m)
    if et_al_m:
        author_part = ref_body[:et_al_m.start()].strip().rstrip(",")
    else:
        title_boundary = re.search(r"\.\s+(?=[A-Z][a-z]{1,}|[\u0600-\u06FF]{2,})", ref_body)
        # Ensure we don't split inside single-letter initials like 'Smith J. A.'
        if title_boundary:
            pos = title_boundary.start()
            # Walk past short initial dots like 'J. A.' if followed by another comma+author
            author_part = ref_body[:pos].strip()
        else:
            author_part = ref_body
    authors = [a.strip() for a in author_part.split(",") if a.strip()]
    return authors, has_et_al


def _check_citations(sections: Dict[int, str], evidence_cards: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    defects: List[Dict[str, Any]] = []
    in_text_nums: List[int] = []
    for sid in range(2, 28):
        body = normalize_digits_to_ascii(sections.get(sid, ""))
        in_text_nums.extend(_expand_citation_brackets(body))

    seen_order: List[int] = []
    for n in in_text_nums:
        if n not in seen_order:
            seen_order.append(n)
    expected_seq = list(range(1, len(seen_order) + 1))
    if seen_order and seen_order != expected_seq:
        defects.append(_defect(
            2, "Blocker", "NON_MONOTONIC_CITATIONS",
            f"In-text citations first appear in non-monotonic order: {seen_order[:10]}.",
            "Renumber citations sequentially [1], [2], ... by first appearance.",
        ))

    sec28 = normalize_digits_to_ascii(sections.get(28, ""))
    parsed_refs = _parse_sec28_references(sec28)
    ref_nums = {num for num, _, _ in parsed_refs}

    missing_in_sec28 = sorted(set(in_text_nums) - ref_nums)
    if missing_in_sec28:
        defects.append(_defect(
            28, "Blocker", "ORPHAN_IN_TEXT_CITATION",
            f"In-text citations {missing_in_sec28} have no entry in Section 28.",
            "Ensure every in-text [n] matches a verified reference in Section 28.",
        ))

    unused_in_sec28 = sorted(ref_nums - set(in_text_nums))
    if unused_in_sec28:
        defects.append(_defect(
            28, "Major", "UNUSED_SECTION28_REFERENCES",
            f"Section 28 contains {len(unused_in_sec28)} unused reference(s) not cited in Sections 2-27: {unused_in_sec28[:10]}.",
            "Cite every Section 28 reference in text or remove unused entries.",
        ))

    # 6-author Vancouver rule (both >6 without et al. and premature et al. <6)
    for _, full_ln, ref_body in parsed_refs:
        authors, has_et_al = _extract_authors_and_et_al(ref_body)
        if len(authors) > 6 and not has_et_al:
            defects.append(_defect(
                28, "Major", "VANCOUVER_SIX_AUTHOR_RULE",
                f"Reference exceeds 6 authors ({len(authors)}) without 'et al.': {full_ln[:80]}",
                "List first 6 authors followed by 'et al.'.",
                quote=full_ln,
            ))
        elif has_et_al and len(authors) < 6:
            defects.append(_defect(
                28, "Major", "VANCOUVER_PREMATURE_ET_AL",
                f"Reference uses 'et al.' with only {len(authors)} (<6) authors listed: {full_ln[:80]}",
                "List at least 6 authors before 'et al.' per Vancouver style.",
                quote=full_ln,
            ))

    if evidence_cards and isinstance(evidence_cards.get("cards"), list):
        allowed_pmids = {str(c.get("pmid")) for c in evidence_cards["cards"] if c.get("pmid")}
        allowed_dois = {str(c.get("doi")).lower() for c in evidence_cards["cards"] if c.get("doi")}
        for _, full_ln, _ in parsed_refs:
            pm = re.search(r"PMID:\s*(\d+)", full_ln, re.IGNORECASE)
            dm = re.search(r"10\.\d{4,9}/[-._;()/:A-Za-z0-9]+", full_ln)
            if pm and allowed_pmids and pm.group(1) not in allowed_pmids:
                defects.append(_defect(
                    28, "Blocker", "UNREGISTERED_REFERENCE_PMID",
                    f"PMID {pm.group(1)} in Section 28 is not in EVIDENCE_CARDS.json.",
                    "Use only verified references from EVIDENCE_CARDS.json.",
                    quote=full_ln,
                ))
            elif dm and allowed_dois and dm.group(0).lower().rstrip(".") not in allowed_dois and not pm:
                defects.append(_defect(
                    28, "Blocker", "UNREGISTERED_REFERENCE_DOI",
                    f"DOI {dm.group(0)} in Section 28 is not in EVIDENCE_CARDS.json.",
                    "Use only verified references from EVIDENCE_CARDS.json.",
                    quote=full_ln,
                ))

    return defects


def _check_biostats_parity(sections: Dict[int, str], biostats_report: Dict[str, Any]) -> List[Dict[str, Any]]:
    defects: List[Dict[str, Any]] = []
    if "sha256_hash" in biostats_report:
        canonical = {k: v for k, v in biostats_report.items() if k != "sha256_hash"}
        expected_hash = hashlib.sha256(
            json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        if biostats_report.get("sha256_hash") != expected_hash:
            defects.append(_defect(
                22, "Blocker", "BIOSTATS_HASH_TAMPERED",
                "BIOSTATS_REPORT.json sha256_hash integrity verification failed.",
                "Regenerate BIOSTATS_REPORT.json via verify_biostatistics.generate_biostats_report().",
            ))

    sec22_norm = normalize_digits_to_ascii(sections.get(22, ""))
    sec27_norm = normalize_digits_to_ascii(sections.get(27, ""))
    comp = biostats_report.get("computed_values") or {}
    expected_n = comp.get("n_final") or comp.get("final_n") or comp.get("required_n_total") or comp.get("total_n")
    if expected_n is not None:
        claimed_n = BiostatisticalValidator.extract_claimed_n(sec22_norm)
        if claimed_n is None or claimed_n != int(expected_n):
            defects.append(_defect(
                22, "Blocker", "BIOSTATS_N_MISMATCH",
                f"Section 22 claimed N={claimed_n} does not match computed N={expected_n} in BIOSTATS_REPORT.json.",
                f"Update Section 22 sample size to N={expected_n} per BIOSTATS_REPORT.json.",
            ))
        sec27_n = BiostatisticalValidator.extract_claimed_n(sec27_norm)
        if sec27_n is not None and sec27_n != int(expected_n):
            defects.append(_defect(
                27, "Blocker", "BIOSTATS_SEC27_DRIFT",
                f"Section 27 claimed N={sec27_n} drifts from computed N={expected_n} in BIOSTATS_REPORT.json.",
                f"Synchronize Section 27 sample size to N={expected_n} per BIOSTATS_REPORT.json.",
            ))
    return defects


def run_deterministic_gate(
    proposal_input: Any,
    evidence_cards: Optional[Dict[str, Any]] = None,
    biostats_report: Optional[Dict[str, Any]] = None,
    output_path: Optional[str] = None,
    proposal_spec: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Executes Layer 1 zero-token deterministic checks and emits DETERMINISTIC_GATE_REPORT.json."""
    sections = parse_proposal_sections(proposal_input)
    defects: List[Dict[str, Any]] = []

    # 1. Check all 28 canonical sections exist
    missing_secs = [sid for sid in sorted(SECTION_SPECS.keys()) if not sections.get(sid, "").strip()]
    if missing_secs:
        defects.append(_defect(
            missing_secs[0], "Blocker", "MISSING_CANONICAL_SECTIONS",
            f"Missing or empty canonical sections: {missing_secs}",
            "Populate all 28 Pajooheshyar sections per SECTION_SPECS.",
        ))

    # 2. Placeholders, LaTeX balance ($$ and single $), raw LaTeX leak, ZWNJ, and AI cliches
    typo_linter = PersianMedicalTypographyLinter()
    cliche_engine = PersianAIClicheEngine()

    for sid, body in sorted(sections.items()):
        for ph in BANNED_PLACEHOLDERS:
            if ph in body:
                defects.append(_defect(
                    sid, "Blocker", "UNRESOLVED_PLACEHOLDER",
                    f"Forbidden/unresolved placeholder '{ph}' found in Section {sid}.",
                    f"Replace '{ph}' with verified project parameter.",
                    quote=ph,
                ))

        if body.count("$$") % 2 != 0:
            defects.append(_defect(
                sid, "Major", "UNBALANCED_DISPLAY_MATH",
                f"Odd number of '$$' display math delimiters in Section {sid}.",
                "Close all '$$' LaTeX math delimiters for OMML conversion.",
            ))
        else:
            without_display = re.sub(r"\$\$.*?\$\$", " ", body, flags=re.DOTALL)
            without_escaped = without_display.replace(r"\$", "")
            if without_escaped.count("$") % 2 != 0:
                defects.append(_defect(
                    sid, "Major", "UNBALANCED_INLINE_MATH",
                    f"Unbalanced single '$' inline math delimiter in Section {sid}.",
                    "Ensure every inline '$' delimiter is properly paired.",
                ))
            without_all_math = re.sub(r"\$[^$]+\$", " ", without_escaped)
            raw_latex = re.search(r"\\(?:frac|sqrt|begin|end)\b", without_all_math)
            if raw_latex:
                defects.append(_defect(
                    sid, "Blocker", "RAW_LATEX_LEAK",
                    f"Raw LaTeX command '{raw_latex.group(0)}' outside math delimiters in Section {sid} (HARD-05).",
                    "Wrap mathematical expressions in '$...$' or '$$...$$' for OMML compilation.",
                    quote=raw_latex.group(0),
                ))

        if 2 <= sid <= 27 and body.strip():
            # ZWNJ / Persian typography check
            if re.search(r"(?:^|\s)می\s+(?:شود|شوند|گردد|گردند|توان|تواند|توانند|باشد|باشند|دهد|دهند|کند|کنند)", body):
                defects.append(_defect(
                    sid, "Minor", "PERSIAN_ZWNJ_MISSING",
                    f"Missing ZWNJ in 'می‌...' verb prefix in Section {sid}.",
                    "Run PersianMedicalTypographyLinter to insert ZWNJ.",
                ))
            # AI cliche check
            _, replaced = cliche_engine.replace_cliches(body)
            if replaced:
                sample_phrase = replaced[0].get("matched_phrase", "")
                defects.append(_defect(
                    sid, "Major", "AI_CLICHE_DETECTED",
                    f"Detected {len(replaced)} AI cliché(s) in Section {sid} (e.g. '{sample_phrase}').",
                    "Replace stock AI clichés with direct academic Persian phrasing.",
                    quote=sample_phrase,
                ))

    # 3. Citations + Uncited Factual Claims + Vancouver Range/Sentence-Case + Phrase Echo
    defects.extend(_check_citations(sections, evidence_cards))

    # 4. Section 11 variable table lint
    full_md = "\n\n".join(f"## {sid}. {SECTION_SPECS[sid].fa_title}\n{sections[sid]}" for sid in sorted(sections.keys()) if sid in SECTION_SPECS)

    uncited_res = detect_uncited_factual_claims(full_md)
    if uncited_res.get("has_uncited_claims"):
        for uc in uncited_res.get("uncited_claims", [])[:5]:
            defects.append(_defect(
                int(uc.get("section", 2)), "Major", "UNCITED_FACTUAL_CLAIM",
                f"Empirical/quantitative sentence in Section {uc.get('section')} lacks a [n] citation.",
                "Attach a verified [n] citation from EVIDENCE_CARDS.json or qualify as study hypothesis.",
                quote=str(uc.get("sentence_excerpt", "")),
            ))

    vanc_res = audit_vancouver_range_and_sentence_case(full_md)
    for ur in vanc_res.get("uncompressed_ranges", [])[:3]:
        defects.append(_defect(
            2, "Minor", "VANCOUVER_RANGE_UNCOMPRESSED",
            f"Consecutive citation list {ur.get('marker')} should be compressed to {ur.get('suggested')}.",
            f"Replace {ur.get('marker')} with {ur.get('suggested')}.",
            quote=str(ur.get("marker", "")),
        ))
    for tc in vanc_res.get("title_case_drifts", [])[:3]:
        defects.append(_defect(
            28, "Minor", "VANCOUVER_TITLE_CASE_DRIFT",
            "Section 28 English article title uses Title Case instead of Vancouver Sentence case.",
            "Convert article title in Section 28 to Sentence case.",
            quote=str(tc.get("title_excerpt", tc.get("entry_excerpt", ""))),
        ))

    echo_res = detect_intra_sentence_phrase_echo(full_md)
    if echo_res.get("has_echo"):
        for ec in echo_res.get("echoes", [])[:3]:
            defects.append(_defect(
                2, "Minor", "INTRA_SENTENCE_PHRASE_ECHO",
                f"Repeated phrase echo detected: '{ec.get('phrase', '')}'.",
                "Eliminate duplicated n-gram echo within the sentence.",
                quote=str(ec.get("phrase", "")),
            ))
    sec11_lint = lint_section11_variable_table(full_md)
    if not sec11_lint.get("is_consistent", True):
        for v in sec11_lint.get("violations", [])[:5]:
            defects.append(_defect(
                11, "Major", f"SEC11_{v.get('issue_type', 'LINT_ERROR')}",
                f"Section 11 variable '{v.get('variable', '')}': {v.get('issue_type', '')}.",
                "Ensure quantitative rows declare 'کمی' with valid units and expanded acronyms.",
                quote=str(v.get("variable", "")),
            ))

    # 5. Cross-domain contamination (HARD-04)
    archetype = classify_study_archetype(proposal_spec or {}, sections)
    if archetype in _NON_CELLULAR_ARCHETYPES:
        for sid in (6, 11, 13, 14, 15, 19, 22, 23, 27):
            sec_text = sections.get(sid, "")
            m = _CELLULAR_LEAK_RE.search(sec_text)
            if m:
                defects.append(_defect(
                    sid, "Blocker", "HARD_04_DOMAIN_CONTAMINATION",
                    f"In-vitro/cellular token '{m.group(0)}' leaked into {archetype} Section {sid} (HARD-04).",
                    f"Remove cellular/in-vitro entity '{m.group(0)}' from non-cellular {archetype} proposal.",
                    quote=m.group(0),
                ))

    # 6. Cross-section terminology consistency
    if len(sections) >= 5:
        cons = verify_cross_section_glossary_and_terms(full_md)
        if not cons.get("is_consistent", True):
            for drift in cons.get("terminology_drifts", [])[:3]:
                defects.append(_defect(
                    5, "Major", "CROSS_SECTION_TERM_DRIFT",
                    f"Cross-section terminology drift: {drift}",
                    "Harmonize terminology across Sections 2, 4, 5, 6, 13, 14, 22, 23, and 27.",
                ))

    # 7. Section 22 vs BIOSTATS_REPORT.json
    if biostats_report and isinstance(biostats_report, dict):
        defects.extend(_check_biostats_parity(sections, biostats_report))

    blocker_count = sum(1 for d in defects if d["sev"] == "Blocker")
    report = {
        "schema_version": "2.0",
        "llm_tokens_used": 0,
        "blocker_count": blocker_count,
        "total_defects": len(defects),
        "passed": blocker_count == 0,
        "weighted_score": None,
        "approved": False,
        "stop_reason": (
            "DETERMINISTIC_GATE_PASSED_PENDING_CRITICS"
            if blocker_count == 0
            else "DETERMINISTIC_GATE_FAILED"
        ),
        "sections_to_patch": sorted({d["sec"] for d in defects if d["sec"] > 0}),
        "defects": defects,
    }
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    return report


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Zero-Token Deterministic Proposal Gate CLI")
    parser.add_argument("--proposal", required=True, help="Path to proposal.md or proposal_sections.json")
    parser.add_argument("--evidence-cards", default="", help="Path to EVIDENCE_CARDS.json")
    parser.add_argument("--biostats", default="", help="Path to BIOSTATS_REPORT.json")
    parser.add_argument("--spec", default="", help="Path to PROPOSAL_SPEC.json")
    parser.add_argument("--output", required=True, help="Output path for DETERMINISTIC_GATE_REPORT.json")
    args = parser.parse_args(argv)

    with open(args.proposal, "r", encoding="utf-8") as f:
        prop_raw = f.read()
    if args.proposal.lower().endswith(".json"):
        prop_input = json.loads(prop_raw)
    else:
        prop_input = prop_raw

    def _opt_json(p: str) -> Optional[Dict[str, Any]]:
        if p and os.path.exists(p):
            with open(p, "r", encoding="utf-8") as fp:
                return json.load(fp)
        return None

    rep = run_deterministic_gate(
        prop_input,
        evidence_cards=_opt_json(args.evidence_cards),
        biostats_report=_opt_json(args.biostats),
        output_path=args.output,
        proposal_spec=_opt_json(args.spec),
    )
    print(json.dumps({
        "passed": rep["passed"],
        "blocker_count": rep["blocker_count"],
        "total_defects": rep["total_defects"],
    }, ensure_ascii=False))
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
