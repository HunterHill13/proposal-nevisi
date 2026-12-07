#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
citation_tracker.py - Universal Document-Level Citation Re-indexer & Claim-Binding Auditor
Proposal-Nevisi Engine v14.0 (Layer 3: Citation Integrity)

Features:
1. Full Document-Level Re-indexing:
   - Scans full proposal text, extracts all in-text citation markers [X].
   - Dynamically re-indexes citations strictly by first appearance (Vancouver Order of Appearance).
   - Rewrites in-text citations and synchronizes the bibliography.
2. Zero-Tolerance Integrity Checks (Fail-Closed):
   - orphan_citations == 0 (all in-text citations must resolve to registered references)
   - unused_references == 0 (references in bibliography NEVER cited -> STRIKE/FAIL, never silently preserved)
   - duplicate_references == 0 (identifies identical DOIs/PMIDs under different keys)
   - citation_sequence_violations == 0 (appearance sequence 1, 2, 3... must be strictly monotonic)
3. Semantic Claim-to-Citation Binding:
   - Verifies compound, cell line/model, and endpoint alignment.
   - Detects contextual boundary leaps (e.g. claiming effect in CellLine_A while source studied CellLine_B)
     and down-ranks to INDIRECT / ANALOGOUS evidence.

100% General-Purpose: Zero hardcoded topics.
"""

import os
import sys
import re
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field

try:
    from core_policies import ROLE_SECTION_PERMISSIONS, normalize_digits_to_ascii
except ImportError:
    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from core_policies import ROLE_SECTION_PERMISSIONS, normalize_digits_to_ascii

@dataclass
class RoleSectionViolation:
    citation_key: str
    evidence_role: str
    section_num: int
    permitted_sections: List[int]
    violation_type: str = "ROLE_SECTION_MISMATCH"
    message_fa: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "citation_key": self.citation_key,
            "evidence_role": self.evidence_role,
            "section_num": self.section_num,
            "permitted_sections": self.permitted_sections,
            "violation_type": self.violation_type,
            "message_fa": self.message_fa
        }

@dataclass
class ClaimBindingAudit:
    claim_text: str
    citation_id: str
    is_direct_support: bool
    evidence_tier: str  # DIRECT_SUPPORT, INDIRECT_ANALOGOUS, CONFLICTING, UNGROUNDED
    compound_match: bool
    model_match: bool
    endpoint_match: bool
    audit_notes: str
    warnings: List[str] = field(default_factory=list)

@dataclass
class DocumentReindexResult:
    rewritten_text: str
    reordered_bibliography: List[Dict[str, Any]]
    citation_map_old_to_new: Dict[str, int]
    is_valid: bool
    orphan_citations_count: int
    unused_references_count: int
    duplicate_references_count: int
    sequence_violations_count: int
    error_messages: List[str] = field(default_factory=list)
    claim_audits: List[ClaimBindingAudit] = field(default_factory=list)
    role_section_violations_count: int = 0
    role_section_violations: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "orphan_citations_count": self.orphan_citations_count,
            "unused_references_count": self.unused_references_count,
            "duplicate_references_count": self.duplicate_references_count,
            "sequence_violations_count": self.sequence_violations_count,
            "role_section_violations_count": self.role_section_violations_count,
            "citation_map_old_to_new": self.citation_map_old_to_new,
            "error_messages": self.error_messages,
            "reordered_bibliography_count": len(self.reordered_bibliography)
        }

@dataclass
class ValidationResult:
    is_valid: bool
    orphaned_claims_count: int
    unused_references_count: int
    orphaned_claims: List[str] = field(default_factory=list)
    unused_references: List[str] = field(default_factory=list)
    ordered_citation_ids: List[str] = field(default_factory=list)
    citation_mapping: Dict[str, int] = field(default_factory=dict)
    error_messages: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "orphaned_claims_count": self.orphaned_claims_count,
            "unused_references_count": self.unused_references_count,
            "orphaned_claims": self.orphaned_claims,
            "unused_references": self.unused_references,
            "ordered_citation_ids": self.ordered_citation_ids,
            "citation_mapping": self.citation_mapping,
            "error_messages": self.error_messages
        }


class CitationTracker:
    """Universal citation tracker, global Vancouver re-indexer, and claim-binding auditor."""

    def __init__(self):
        self._registered_references: Dict[str, Dict[str, Any]] = {}
        self._claims: List[Dict[str, Any]] = []
        self._appearance_order: List[str] = []

    def register_reference(self, citation_id: str, reference_data: Dict[str, Any]) -> None:
        """Registers a bibliographic reference under a unique identifier."""
        if not citation_id:
            raise ValueError("citation_id cannot be empty or None")
        ref_copy = dict(reference_data) if reference_data else {}
        ref_copy["citation_id"] = str(citation_id)
        self._registered_references[str(citation_id)] = ref_copy

    def register_claim(self, claim_text: str, citation_id: Optional[str], metadata: Optional[Dict[str, Any]] = None) -> None:
        """Registers a scientific claim bound to a citation identifier and context metadata."""
        cid_str = str(citation_id).strip() if citation_id else ""
        self._claims.append({
            "claim_text": claim_text,
            "citation_id": cid_str,
            "metadata": metadata or {}
        })
        if cid_str and cid_str not in self._appearance_order:
            self._appearance_order.append(cid_str)

    def get_orphaned_claims(self) -> List[str]:
        """Returns scientific claims lacking a valid registered citation."""
        orphans = []
        for c in self._claims:
            cid = c["citation_id"]
            if not cid or cid not in self._registered_references:
                orphans.append(c["claim_text"])
        return orphans

    def get_unused_references(self) -> List[str]:
        """Returns citation IDs of registered references that were never cited."""
        cited_cids = {c["citation_id"] for c in self._claims if c["citation_id"]}
        unused = [cid for cid in self._registered_references if cid not in cited_cids]
        return unused

    def get_ordered_references(self) -> List[Dict[str, Any]]:
        """Returns references in order of appearance. Uncited references are NOT padded."""
        ordered = []
        assigned_num = 1
        seen_cids = set()

        for cid in self._appearance_order:
            if cid in self._registered_references and cid not in seen_cids:
                ref = dict(self._registered_references[cid])
                ref["citation_number"] = assigned_num
                ref["is_cited"] = True
                ordered.append(ref)
                seen_cids.add(cid)
                assigned_num += 1

        return ordered

    def get_citation_mapping(self) -> Dict[str, int]:
        """Returns mapping from citation_id to Vancouver integer number."""
        mapping = {}
        registered_order = [cid for cid in self._appearance_order if cid in self._registered_references]
        for idx, cid in enumerate(registered_order, 1):
            mapping[cid] = idx
        return mapping

    def validate(self) -> ValidationResult:
        """
        Validates citation integrity.
        Fails if orphaned claims exist OR unused references exist.
        """
        orphaned = self.get_orphaned_claims()
        unused = self.get_unused_references()
        mapping = self.get_citation_mapping()

        errors = []
        if orphaned:
            errors.append(f"CITATION_INTEGRITY_FAIL: {len(orphaned)} claims lack valid registered citations (Orphaned Claims).")
        if unused:
            errors.append(f"CITATION_INTEGRITY_FAIL: {len(unused)} references registered but never cited (Unused References: {unused}).")

        is_valid = (len(orphaned) == 0 and len(unused) == 0)

        return ValidationResult(
            is_valid=is_valid,
            orphaned_claims_count=len(orphaned),
            unused_references_count=len(unused),
            orphaned_claims=orphaned,
            unused_references=unused,
            ordered_citation_ids=[cid for cid in self._appearance_order if cid in self._registered_references],
            citation_mapping=mapping,
            error_messages=errors
        )

    def audit_claim_binding(
        self,
        claim_text: str,
        citation_id: str,
        target_compound: Optional[str] = None,
        target_model: Optional[str] = None,
        target_endpoint: Optional[str] = None
    ) -> ClaimBindingAudit:
        """
        Audits semantic alignment between a factual claim and its cited source paper.
        Flags context and model mismatches as INDIRECT/ANALOGOUS rather than direct evidence.
        """
        ref_data = self._registered_references.get(citation_id, {})
        ref_text = (
            str(ref_data.get("title", "")) + " " +
            str(ref_data.get("abstract", "")) + " " +
            str(ref_data.get("study_design", "")) + " " +
            str(ref_data.get("model", "")) + " " +
            " ".join(str(x) for x in ref_data.get("cell_lines", [])) + " " +
            " ".join(str(x) for x in ref_data.get("compounds", [])) + " " +
            " ".join(str(x) for x in ref_data.get("interventions", []))
        ).lower()

        warnings = []
        cmp_match = True
        if target_compound:
            cmp_match = target_compound.lower() in ref_text
            if not cmp_match:
                warnings.append(f"COMPOUND_MISMATCH: ماده مورد ادعا ({target_compound}) در عنوان یا چکیده مرجع {citation_id} مشاهده نشد.")

        mod_match = True
        if target_model:
            mod_match = target_model.lower() in ref_text
            if not mod_match:
                warnings.append(f"MODEL_MISMATCH: مدل سلولی/حیوانی مورد ادعا ({target_model}) با مدل بررسی‌شده در منبع {citation_id} مطابقت ندارد.")

        ep_match = True
        mismatch_reason = None
        if target_endpoint:
            ep_pattern = r"\b" + re.escape(target_endpoint.strip().lower()) + r"\b"
            findings_text = " ".join(
                str(f.get("metric", "")) + " " + str(f.get("verbatim_quote", ""))
                for f in (ref_data.get("verified_quantitative_findings") or [])
                if isinstance(f, dict)
            ).lower()
            ep_match = bool(re.search(ep_pattern, ref_text) or re.search(ep_pattern, findings_text))
            if not ep_match:
                mismatch_reason = f"Target endpoint '{target_endpoint}' not found in source evidence"
                warnings.append(f"ENDPOINT_MISMATCH: {mismatch_reason}")

        if cmp_match and mod_match:
            tier = "DIRECT_SUPPORT"
            is_direct = True
            notes = "Claim and source exhibit direct contextual alignment."
        elif cmp_match and not mod_match:
            tier = "INDIRECT_ANALOGOUS"
            is_direct = False
            notes = "Compound matches but model differs; evidence is indirect/analogous."
        else:
            tier = "UNGROUNDED"
            is_direct = False
            notes = "Source does not ground the asserted claim entities."

        return ClaimBindingAudit(
            claim_text=claim_text,
            citation_id=citation_id,
            is_direct_support=is_direct,
            evidence_tier=tier,
            compound_match=cmp_match,
            model_match=mod_match,
            endpoint_match=ep_match,
            audit_notes=notes,
            warnings=warnings
        )

    @classmethod
    def reindex_document(
        cls,
        document_text: str,
        bibliography: Dict[str, Dict[str, Any]],
        validate_role_sections: bool = False
    ) -> DocumentReindexResult:
        """
        Global document-level re-indexing engine:
        1. Extracts all in-text citation markers [X] or [key].
        2. Assigns first-appearance order (1, 2, 3...).
        3. Rewrites citation markers in document text.
        4. Re-orders bibliography.
        5. Validates zero orphans, zero unused references, zero sequence violations.
        """
        raw_text = str(document_text)
        errors = []

        # Find all brackets containing numbers or citation keys
        citation_matches = list(re.finditer(r'\[([A-Za-z0-9_,\s\-–—]+)\]', raw_text))
        _math_prefix_re = re.compile(r'(?:بازه|در\s+بازه|∈|\bin\b|\bE\s*=|\bE\s*∈|interval|range|[∈=])\s*$', re.IGNORECASE)
        _non_cit_tag_re = re.compile(r'^(?:MeSH(?:\s+Terms)?|tiab|pt|tw|Title/Abstract|All\s+Fields|NOTE|TIP|IMPORTANT|WARNING|CAUTION)$', re.IGNORECASE)

        cited_keys_in_order = []
        seen_keys = set()
        orphan_keys = set()

        for m in citation_matches:
            inner = m.group(1).strip()
            if _non_cit_tag_re.match(inner):
                continue
            prefix = raw_text[max(0, m.start() - 24):m.start()]
            if _math_prefix_re.search(prefix) and re.match(r'^[\d,\s\-–]+$', inner):
                continue
            # Split multiple keys [1, 2, 3] or [Smith2020, Jones2021]
            tokens = [t.strip() for t in inner.split(',') if t.strip()]
            for token in tokens:
                # Handle numeric range like 1-3 or 1–3
                if re.match(r'^\d+\s*[-–—]\s*\d+$', token):
                    parts = re.split(r'\s*[-–—]\s*', token)
                    range_tokens = [str(x) for x in range(int(parts[0]), int(parts[1]) + 1)]
                else:
                    range_tokens = [token]

                for tok in range_tokens:
                    if tok not in bibliography:
                        orphan_keys.add(tok)
                    elif tok not in seen_keys:
                        seen_keys.add(tok)
                        cited_keys_in_order.append(tok)

        # Unused references check
        unused_keys = [k for k in bibliography.keys() if k not in seen_keys]

        # Duplicate references check (by DOI and PMID independently)
        seen_dois = {}
        seen_pmids = {}
        duplicate_count = 0
        for k, v in bibliography.items():
            doi = str(v.get("doi") or v.get("canonical_doi") or "").strip().lower()
            pmid = str(v.get("pmid") or v.get("canonical_pmid") or "").strip()
            if doi:
                if doi in seen_dois:
                    duplicate_count += 1
                    errors.append(f"DUPLICATE_REFERENCE: شناسه doi:{doi} هم در {seen_dois[doi]} و هم در {k} تکرار شده است.")
                else:
                    seen_dois[doi] = k
            if pmid:
                if pmid in seen_pmids and seen_pmids[pmid] != k:
                    duplicate_count += 1
                    errors.append(f"DUPLICATE_REFERENCE: شناسه pmid:{pmid} هم در {seen_pmids[pmid]} و هم در {k} تکرار شده است.")
                else:
                    seen_pmids[pmid] = k

        # Build old_to_new mapping
        old_to_new = {}
        reordered_bib = []
        for idx, key in enumerate(cited_keys_in_order, 1):
            old_to_new[key] = idx
            ref_entry = dict(bibliography[key])
            ref_entry["citation_number"] = idx
            ref_entry["citation_key"] = key
            reordered_bib.append(ref_entry)

        # Fail if unused references exist
        if unused_keys:
            errors.append(f"UNUSED_BIBLIOGRAPHY_REFERENCES: {len(unused_keys)} منبع در فهرست مراجع ثبت شده اما در متن ارجاع داده نشده‌اند: {unused_keys}")

        if orphan_keys:
            errors.append(f"ORPHAN_IN_TEXT_CITATIONS: {len(orphan_keys)} ارجاع در متن فاقد منبع ثبت‌شده در کتاب‌شناسی هستند: {list(orphan_keys)}")

        def _compress_citation_runs(nums: List[int]) -> List[str]:
            if not nums:
                return []
            out: List[str] = []
            start = prev = nums[0]
            for n in nums[1:]:
                if n == prev + 1:
                    prev = n
                else:
                    if prev - start >= 2:
                        out.append(f"{start}-{prev}")
                    elif prev == start + 1:
                        out.extend([str(start), str(prev)])
                    else:
                        out.append(str(start))
                    start = prev = n
            if prev - start >= 2:
                out.append(f"{start}-{prev}")
            elif prev == start + 1:
                out.extend([str(start), str(prev)])
            else:
                out.append(str(start))
            return out

        # Rewrite in-text citation markers (only numeric lists/ranges or registered keys)
        def replace_citations(match):
            prefix = raw_text[max(0, match.start() - 24):match.start()]
            if _math_prefix_re.search(prefix) or _non_cit_tag_re.search(match.group(1)):
                return match.group(0)
            inner = match.group(1).strip()
            if not re.match(r'^[0-9,\s\-–—]+$', inner):
                tokens_probe = [t.strip() for t in inner.split(',') if t.strip()]
                if not any(t in old_to_new or t in bibliography for t in tokens_probe):
                    return match.group(0)
            tokens = [t.strip() for t in inner.split(',') if t.strip()]
            new_nums = []
            for t in tokens:
                m_range = re.match(r'^(\d+)\s*[\-–—]\s*(\d+)$', t)
                if m_range:
                    a, b = int(m_range.group(1)), int(m_range.group(2))
                    for num_k in range(a, b + 1):
                        sk = str(num_k)
                        new_nums.append(old_to_new[sk] if sk in old_to_new else num_k)
                elif t in old_to_new:
                    new_nums.append(old_to_new[t])
                elif t.isdigit():
                    new_nums.append(int(t))
                else:
                    new_nums.append(t)

            # Sort and compress runs >= 3 into [start-end] per Vancouver style
            int_nums = sorted({n for n in new_nums if isinstance(n, int)})
            str_nums = [str(n) for n in new_nums if not isinstance(n, int)]
            all_formatted = _compress_citation_runs(int_nums) + str_nums
            return "[" + ", ".join(all_formatted) + "]"

        rewritten = re.sub(r'\[([A-Za-z0-9_,\s\-–—]+)\]', replace_citations, raw_text)

        # Validate sequence monotonicity
        seen_seq_nums = []
        seq_violations = 0
        for sm_m in re.finditer(r'\[([0-9,\s\-–—]+)\]', rewritten):
            prefix = rewritten[max(0, sm_m.start() - 24):sm_m.start()]
            if _math_prefix_re.search(prefix) or _non_cit_tag_re.search(sm_m.group(1)):
                continue
            expanded_vals: List[int] = []
            for part in sm_m.group(1).split(','):
                part = part.strip()
                rm = re.match(r'^(\d+)\s*[\-–—]\s*(\d+)$', part)
                if rm:
                    s_n, e_n = int(rm.group(1)), int(rm.group(2))
                    if s_n <= e_n and (e_n - s_n) <= 50:
                        expanded_vals.extend(range(s_n, e_n + 1))
                elif part.isdigit():
                    expanded_vals.append(int(part))
            for val in expanded_vals:
                if val not in seen_seq_nums:
                    expected = len(seen_seq_nums) + 1
                    if val != expected:
                        seq_violations += 1
                    seen_seq_nums.append(val)

        # Audit role-to-section compliance if requested
        role_violations = []
        if validate_role_sections:
            audit_res = EvidenceRoleClaimBindingGate.audit_document_sections(raw_text, bibliography)
            role_violations = audit_res.get("violations", [])
            for v_msg in audit_res.get("error_messages", []):
                errors.append(f"ROLE_SECTION_MISMATCH: {v_msg}")

        is_valid = (len(orphan_keys) == 0 and len(unused_keys) == 0 and duplicate_count == 0 and len(errors) == 0)

        return DocumentReindexResult(
            rewritten_text=rewritten,
            reordered_bibliography=reordered_bib,
            citation_map_old_to_new=old_to_new,
            is_valid=is_valid,
            orphan_citations_count=len(orphan_keys),
            unused_references_count=len(unused_keys),
            duplicate_references_count=duplicate_count,
            sequence_violations_count=seq_violations,
            error_messages=errors,
            role_section_violations_count=len(role_violations),
            role_section_violations=role_violations
        )


# ==============================================================================
# EVIDENCE ROLE CLAIM BINDING GATE (v9.2 Pillar 2)
# ==============================================================================

class EvidenceRoleClaimBindingGate:
    """Anti-Keyword Proximity Bias: Audits citation permissions per proposal section.
    
    Prevents assigning papers of distinct evidence roles (e.g. Epidemiological Burden)
    to inappropriate sections (e.g. Methodology, Cell line baseline, or In vitro procedures).
    """

    @classmethod
    def audit_section_citations(
        cls,
        section_num: int,
        citation_keys: List[str],
        bibliography: Dict[str, Dict[str, Any]]
    ) -> List[RoleSectionViolation]:
        violations = []
        for key in citation_keys:
            ref = bibliography.get(key, {})
            role = ref.get("evidence_role") or ref.get("role") or "GENERAL_BACKGROUND"
            permitted = ROLE_SECTION_PERMISSIONS.get(role, list(range(1, 29)))
            if section_num not in permitted:
                msg = f"منبع [{key}] با نقش شواهد '{role}' مجاز به استناد در بخش {section_num} نمی‌باشد (بخش‌های مجاز: {permitted})."
                violations.append(RoleSectionViolation(
                    citation_key=str(key),
                    evidence_role=str(role),
                    section_num=section_num,
                    permitted_sections=permitted,
                    violation_type="ROLE_SECTION_MISMATCH",
                    message_fa=msg
                ))
        return violations

    @classmethod
    def audit_document_sections(
        cls,
        document_text_or_sections: Any,
        bibliography: Dict[str, Dict[str, Any]],
        fail_closed: bool = False
    ) -> Dict[str, Any]:
        """Audits all proposal sections for evidence role compliance.
        Accepts either a dict of {section_num: text} or raw full document text.
        """
        sections_dict: Dict[int, str] = {}
        if isinstance(document_text_or_sections, dict):
            for k, v in document_text_or_sections.items():
                try:
                    s_num = int(k)
                    sections_dict[s_num] = str(v)
                except (ValueError, TypeError):
                    continue
        else:
            from core_policies import parse_proposal_sections
            sections_dict = parse_proposal_sections(str(document_text_or_sections))

        _math_prefix_re = re.compile(r'(?:بازه|در\s+بازه|∈|\bin\b|\bE\s*=|\bE\s*∈|interval|range|[∈=])\s*$', re.IGNORECASE)
        _non_cit_tag_re = re.compile(r'^(?:MeSH(?:\s+Terms)?|tiab|pt|tw|Title/Abstract|All\s+Fields|NOTE|TIP|IMPORTANT|WARNING|CAUTION)$', re.IGNORECASE)
        all_violations: List[RoleSectionViolation] = []
        for sec_num, sec_content in sections_dict.items():
            sec_keys = []
            for cm in re.finditer(r'\[([A-Za-z0-9_,\s\-–—]+)\]', sec_content):
                inner = cm.group(1).strip()
                if _non_cit_tag_re.match(inner):
                    continue
                prefix = sec_content[max(0, cm.start() - 24):cm.start()]
                if _math_prefix_re.search(prefix) and re.match(r'^[\d,\s\-–—]+$', inner):
                    continue
                for tok in inner.split(','):
                    t = tok.strip()
                    if not t:
                        continue
                    rm = re.match(r'^(\d+)\s*[\-–—]\s*(\d+)$', t)
                    if rm:
                        s_n, e_n = int(rm.group(1)), int(rm.group(2))
                        if s_n <= e_n and (e_n - s_n) <= 50:
                            sec_keys.extend(str(x) for x in range(s_n, e_n + 1))
                        else:
                            sec_keys.append(t)
                    else:
                        sec_keys.append(t)
            viol = cls.audit_section_citations(sec_num, sec_keys, bibliography)
            all_violations.extend(viol)

        is_compliant = (len(all_violations) == 0)
        can_proceed = is_compliant if fail_closed else True

        return {
            "is_compliant": is_compliant,
            "can_proceed": can_proceed,
            "violations_count": len(all_violations),
            "violations": [v.to_dict() for v in all_violations],
            "error_messages": [v.message_fa for v in all_violations]
        }


def check_vancouver_monotonic_order(raw_text: str) -> Dict[str, Any]:
    """
    Post-edit Vancouver monotonic order validator (excludes Section 28 bibliography).
    Flags out-of-order first appearances (e.g., [19] before [17, 18]) or skipped numbers.
    """
    body = re.split(r'^#{1,3}\s*(?:۲۸|28)\.', raw_text, maxsplit=1, flags=re.MULTILINE)[0]
    seen_order: List[int] = []
    violations: List[Dict[str, Any]] = []

    _math_prefix_re = re.compile(r'(?:بازه|در\s+بازه|∈|\bin\b|\bE\s*=|\bE\s*∈|interval|range|[∈=])\s*$', re.IGNORECASE)
    for match in re.finditer(r'\[([0-9۰-۹,\s\-–]+)\]', body):
        prefix = body[max(0, match.start() - 24):match.start()]
        if _math_prefix_re.search(prefix):
            continue
        raw_inner = match.group(1).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
        nums: List[int] = []
        for part in raw_inner.split(","):
            part = part.strip()
            range_m = re.match(r'^(\d+)\s*[\-–]\s*(\d+)$', part)
            if range_m:
                start_n, end_n = int(range_m.group(1)), int(range_m.group(2))
                if start_n <= end_n and (end_n - start_n) <= 50:
                    nums.extend(range(start_n, end_n + 1))
            elif part.isdigit():
                nums.append(int(part))

        for val in nums:
            if val not in seen_order:
                expected = len(seen_order) + 1
                if val != expected:
                    start_idx = max(0, match.start() - 35)
                    end_idx = min(len(body), match.end() + 35)
                    violations.append({
                        "citation": val,
                        "expected": expected,
                        "marker": match.group(0),
                        "context": body[start_idx:end_idx].replace("\n", " ").strip(),
                    })
                seen_order.append(val)

    return {
        "is_monotonic": len(violations) == 0,
        "violations_count": len(violations),
        "violations": violations,
        "first_appearance_order": seen_order,
    }


_COUNT_WORD_MAP = {
    "دو": 2, "۲": 2, "2": 2, "two": 2,
    "سه": 3, "۳": 3, "3": 3, "three": 3,
    "چهار": 4, "۴": 4, "4": 4, "four": 4,
    "پنج": 5, "۵": 5, "5": 5, "five": 5,
    "شش": 6, "۶": 6, "6": 6, "six": 6,
    "هفت": 7, "۷": 7, "7": 7, "seven": 7,
    "هشت": 8, "۸": 8, "8": 8, "eight": 8,
}

_DECLARED_LIST_RE = re.compile(
    r'(?:^|\s)(دو|سه|چهار|پنج|شش|هفت|هشت|[۲-۸]|[2-8]|two|three|four|five|six|seven|eight)\s+'
    r'(?:چالش|محدودیت|محور|هدف|گام|مرحله|عامل|دلیل|مورد|شاخص|سوال|پرسش|فرضیه|راهکار|مزیت|نکته|بخش|'
    r'challenges|limitations|axes|objectives|steps|phases|factors|reasons|items|criteria|questions|hypotheses|mechanisms|advantages)\b[^\n:]*:\s*$',
    re.IGNORECASE,
)
_LIST_ITEM_RE = re.compile(r'^(?:[-*•▪]|\d+[.)]|[۰-۹]+[.)])\s+\S+')


def check_enumeration_count_consistency(raw_text: str) -> Dict[str, Any]:
    """
    Post-edit enumeration consistency validator.
    Detects explicit count declarations ending with ':' (e.g., 'چهار چالش:')
    whose immediately following list contains a different number of items.
    """
    lines = raw_text.splitlines()
    mismatches: List[Dict[str, Any]] = []
    i = 0
    while i < len(lines):
        line_clean = lines[i].replace("**", "").strip()
        m = _DECLARED_LIST_RE.search(line_clean)
        if m:
            declared = _COUNT_WORD_MAP.get(m.group(1).lower())
            if declared:
                j = i + 1
                actual_count = 0
                while j < len(lines):
                    nxt = lines[j].strip()
                    if not nxt:
                        j += 1
                        continue
                    if nxt.startswith("#"):
                        break
                    if _LIST_ITEM_RE.match(nxt):
                        actual_count += 1
                        j += 1
                    elif actual_count > 0:
                        break
                    else:
                        break
                if actual_count >= 2 and actual_count != declared:
                    mismatches.append({
                        "line_number": i + 1,
                        "declaration": line_clean[:120],
                        "declared_count": declared,
                        "actual_count": actual_count,
                    })
                i = j
                continue
        i += 1

    return {
        "is_consistent": len(mismatches) == 0,
        "mismatches_count": len(mismatches),
        "mismatches": mismatches,
    }


_EMPIRICAL_CLAIM_RE = re.compile(
    r'(?:\d+(?:\.\d+)?\s*(?:%|درصد|mg|µg|ug|mm|cm|ml|iu|pfu|vp|months?|weeks?|years?|ماه|هفته|سال)|'
    r'\b(?:p\s*[<≤=]\s*0\.\d+|HR\s*=|OR\s*=|RR\s*=|CI\s*:|AUC\s*=|IC50)\b|'
    r'(?:نشان\s*داد(?:ند|ه)?|گزارش\s*(?:شد|کردند|گردید)|در\s*مقایسه\s*با|یافته‌ها\s*حاکی|مطالعات\s*(?:نشان|پیشین)|'
    r'\b(?:demonstrated|reported|showed|indicated|compared\s+to|previous\s+studies)\b))',
    re.IGNORECASE,
)


def detect_uncited_factual_claims(proposal_text: str) -> Dict[str, Any]:
    """
    Post-Edit Uncited Factual Claim Guard:
    Scans literature/background sections (Sections 2, 3, 4) for empirical,
    quantitative, or comparative sentences lacking any [n] citation marker.
    """
    from core_policies import parse_proposal_sections
    sections = parse_proposal_sections(proposal_text or "")
    uncited: List[Dict[str, Any]] = []

    _STUDY_DESIGN_EXEMPT_RE = re.compile(
        r"(?:در\s+این\s+(?:پژوهش|مطالعه)|در\s+مطالعه\s+حاضر|پژوهش\s+حاضر|طرح\s+حاضر|هدف\s+این\s+طرح|فرضیه\s+ما|پیشنهاد\s+می‌?شود|برنامه‌?ریزی\s+شده)",
        re.IGNORECASE,
    )
    for sec_num in (2, 3, 4):
        sec_txt = normalize_digits_to_ascii(sections.get(sec_num, ""))
        if not sec_txt:
            continue
        for sent in re.split(
            r'(?:\n+|[؟!]+|(?<!\d)(?<!\bet al)(?<!\bvs)(?<!\bFig)(?<!\bDr)(?<!\be\.g)(?<!\bi\.e)(?<!\bNo)(?<!\bvol)(?<!\bpp)\.(?!\d))',
            sec_txt,
            flags=re.IGNORECASE,
        ):
            s_clean = sent.strip()
            if len(s_clean) < 25 or s_clean.startswith("#") or s_clean.startswith("|"):
                continue
            if _STUDY_DESIGN_EXEMPT_RE.search(s_clean):
                continue
            if _EMPIRICAL_CLAIM_RE.search(s_clean) and not re.search(r'\[\d+(?:[,\s\-–]+\d+)*\]', s_clean):
                uncited.append({
                    "section": sec_num,
                    "sentence_excerpt": s_clean[:140],
                })

    return {
        "has_uncited_claims": len(uncited) > 0,
        "uncited_count": len(uncited),
        "uncited_claims": uncited,
    }


def audit_vancouver_6_author_format(proposal_text: str) -> Dict[str, Any]:
    """
    Vancouver 6-Author Format Guard:
    Scans Section 28 bibliography entries for premature 'et al.' / 'و همکاران'
    abbreviations with fewer than 6 authors listed before 'et al.'.
    """
    from core_policies import parse_proposal_sections
    sections = parse_proposal_sections(proposal_text or "")
    sec28 = sections.get(28, "")
    if not sec28:
        m_ref = re.search(r'^#{1,3}\s*(?:۲۸|28|۱۴|14)\.\s*.*$', proposal_text or "", re.MULTILINE)
        if m_ref:
            sec28 = (proposal_text or "")[m_ref.end():]
    if not sec28:
        return {"is_compliant": True, "violations_count": 0, "violations": []}

    violations: List[Dict[str, Any]] = []
    sec28_norm = normalize_digits_to_ascii(sec28)
    et_al_re = re.compile(r'^(?:\s*(?:\[\d+\]|\d+[.)]))\s*(.+?)(?:,?\s*\bet\s+al\.?|\s*و\s+همکاران)', re.IGNORECASE)
    for line in sec28_norm.splitlines():
        ln = line.strip()
        if not ln:
            continue
        m = et_al_re.match(ln)
        if m:
            authors_segment = m.group(1).strip()
            author_tokens = [a.strip() for a in re.split(r'[,،;]+', authors_segment) if a.strip()]
            if len(author_tokens) < 6:
                violations.append({
                    "authors_before_et_al": len(author_tokens),
                    "entry_excerpt": ln[:120],
                })

    return {
        "is_compliant": len(violations) == 0,
        "violations_count": len(violations),
        "violations": violations,
    }


def audit_vancouver_range_and_sentence_case(proposal_text: str) -> Dict[str, Any]:
    """
    Vancouver Range Compression & Sentence-Case Auditor:
    1. Flags uncompressed >=3 consecutive citations (e.g., [1, 2, 3] instead of [1-3]).
    2. Flags Title Case drift in Section 28 English article titles (Vancouver requires Sentence case).
    """
    from core_policies import normalize_digits_to_ascii
    norm_text = normalize_digits_to_ascii(proposal_text or "")
    body = re.split(r'^#{1,3}\s*(?:بخش\s*)?(?:۲۸|28)\.', norm_text, maxsplit=1, flags=re.MULTILINE)[0]
    uncompressed_ranges: List[Dict[str, Any]] = []
    for m in re.finditer(r'\[([0-9,\s]+)\]', body):
        nums = [int(x.strip()) for x in m.group(1).split(",") if x.strip().isdigit()]
        if len(nums) >= 3:
            nums_sorted = sorted(set(nums))
            consec = 1
            for k in range(1, len(nums_sorted)):
                if nums_sorted[k] == nums_sorted[k - 1] + 1:
                    consec += 1
                    if consec >= 3:
                        uncompressed_ranges.append({
                            "marker": m.group(0),
                            "suggested": f"[{nums_sorted[0]}-{nums_sorted[-1]}]",
                        })
                        break
                else:
                    consec = 1

    title_case_drifts: List[Dict[str, Any]] = []
    from core_policies import parse_proposal_sections
    sec28 = parse_proposal_sections(proposal_text or "").get(28, "")
    if not sec28:
        m_ref = re.search(r'^#{1,3}\s*(?:بخش\s*)?(?:۲۸|28|۱۴|14)[\.\:\s].*$', proposal_text or "", re.MULTILINE)
        if m_ref:
            sec28 = (proposal_text or "")[m_ref.end():]

    for line in sec28.splitlines():
        ln = line.strip()
        if not re.match(r'^(?:\[\d+\]|\d+[.)])\s+', ln):
            continue
        # Strip leading reference number before splitting into Author. Title. Journal.
        ln_body = re.sub(r'^(?:\[\d+\]|\d+[.)])\s+', '', ln)
        parts = [p.strip() for p in ln_body.split('. ') if p.strip()]
        if len(parts) < 3:
            continue
        title_cand = parts[1]
        if title_cand.lower() in ("et al", "al"):
            title_cand = parts[2] if len(parts) > 2 else ""
        words = [w.strip('.,:;()[]"\'') for w in title_cand.split() if len(w.strip('.,:;()[]"\'')) >= 4]
        non_acro = [w for w in words if not w.isupper() and re.match(r'^[A-Za-z]', w)]
        if len(non_acro) >= 4:
            cap_count = sum(1 for w in non_acro[1:] if w[0].isupper())
            if cap_count / max(1, len(non_acro[1:])) >= 0.7:
                title_case_drifts.append({
                    "title_excerpt": title_cand[:100],
                    "capitalized_ratio": round(cap_count / max(1, len(non_acro[1:])), 2),
                })

    is_compliant = (len(uncompressed_ranges) == 0 and len(title_case_drifts) == 0)
    return {
        "is_compliant": is_compliant,
        "uncompressed_ranges": uncompressed_ranges,
        "title_case_drifts": title_case_drifts,
    }

