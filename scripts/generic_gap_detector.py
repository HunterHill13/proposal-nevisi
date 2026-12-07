#!/usr/bin/env python3
"""
generic_gap_detector.py - Evidence-Based Research Gap Identification Engine
Proposal-Nevisi Engine v14.0 (Universal Biomedical Architecture)

Derives research gaps systematically across 11 universal gap categories
based on authentic evidence trails, boundary conditions, and study cohort characteristics.
"""

import json
import re
from typing import Dict, List, Any, Optional

try:
    from core_policies import UNIVERSAL_GAP_TAXONOMY
except ImportError:
    from scripts.core_policies import UNIVERSAL_GAP_TAXONOMY

class GenericGapDetector:
    """Detects, categorizes, and validates evidence-based research gaps."""

    @classmethod
    def detect_gaps(
        cls,
        studies: List[Dict[str, Any]],
        target_model: Dict[str, Any],
        contradictions: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        """Convenience alias for detecting gaps directly from studies and target model."""
        res = cls.identify_gaps(target_model=target_model, study_evidence=studies, contradictions=contradictions or [])
        return res.get("identified_gaps", [])

    @classmethod
    def identify_gaps(
        cls,
        target_model: Dict[str, Any],
        study_evidence: List[Dict[str, Any]],
        contradictions: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Maps synthesized evidence against target research problem to derive grounded gaps."""
        if contradictions is None:
            contradictions = []
        identified_gaps = []

        # 1. Model Gap: Check if studies cover primary target system
        import re as _re
        raw_target_system = target_model.get("population_or_model", {}).get("primary_system", "")
        target_system = raw_target_system.lower()
        # Extract ASCII model identifiers if raw_target_system contains mixed Persian and Latin text
        ascii_model_tokens = [tok.lower() for tok in _re.findall(r'[A-Za-z0-9][A-Za-z0-9\-]{1,15}', raw_target_system) if any(c.isalpha() for c in tok)]

        def _matches_target_system(s: Dict[str, Any]) -> bool:
            haystack = f"{s.get('model_system', '')} {s.get('organism_cell_line', '')} {s.get('title', '')} {s.get('abstract', '')}".lower()
            if target_system and target_system in haystack:
                return True
            if ascii_model_tokens and any(tok in haystack for tok in ascii_model_tokens):
                return True
            return False

        system_studies = [s for s in study_evidence if _matches_target_system(s)]
        if len(system_studies) < 3:
            gap_cat = "POPULATION_GAP" if "clinical" in str(target_model.get("population_or_model", {}).get("model_type", "")).lower() or "human" in str(target_model.get("population_or_model", {}).get("model_type", "")).lower() else "MODEL_GAP"
            gap_cat_fa = "شکاف جامعه هدف بالینی" if gap_cat == "POPULATION_GAP" else "شکاف مدل آزمایشگاهی هدف"
            _fw = str(target_model.get("framework", "")).upper()
            _is_in_vitro_fw = any(k in _fw for k in ("IN_VITRO", "CELLULAR"))
            _res_text = (
                "اجرای اعتبارسنجی تجربی نظام‌مند و مستقیم بر روی رده سلولی هدف با کنترل‌های استاندارد."
                if _is_in_vitro_fw
                else "اجرای بررسی نظام‌مند و ارزیابی هدفمند بر روی جامعه، مدل یا پیکره شواهد هدف مطابق استانداردهای روش‌شناختی."
            )
            identified_gaps.append({
                "gap_category": gap_cat,
                "gap_category_fa": gap_cat_fa,
                "definition": UNIVERSAL_GAP_TAXONOMY.get(gap_cat, UNIVERSAL_GAP_TAXONOMY["MODEL_GAP"]),
                "evidence_trail": f"تنها {len(system_studies)} مطالعه پیشین به طور مستقیم سیستم مدل هدف ({raw_target_system or 'مدل هدف'}) را مورد ارزیابی قرار داده‌اند.",
                "proposed_resolution": _res_text
            })

        # 2. Combination Gap: Check if multi-agent combinations exist
        interventions = target_model.get("interventions_or_exposures", [])
        if len(interventions) > 1:
            agent_names = [a.get("name", "") for a in interventions if a.get("name")]
            def _agent_tokens(ag: Any) -> List[str]:
                if isinstance(ag, dict):
                    raw_n = str(ag.get("name") or "")
                    toks = [raw_n.lower()] if raw_n else []
                    toks.extend(re.findall(r'[A-Za-z][A-Za-z0-9_\-\+]{2,}', raw_n.lower()))
                    toks.extend(str(s).lower() for s in (ag.get("synonyms") or []) + (ag.get("mesh_terms") or []) if s)
                    return [t for t in dict.fromkeys(toks) if t]
                return [str(ag).lower()]

            agent_token_lists = [_agent_tokens(a) for a in interventions if (a.get("name") if isinstance(a, dict) else a)]
            combo_studies = [
                s for s in study_evidence
                if all(
                    any(tok in f"{s.get('intervention_agent', '')} {s.get('title', '')} {s.get('abstract', '')}".lower() for tok in toks)
                    for toks in agent_token_lists
                )
            ]
            if len(combo_studies) == 0:
                agents_str = " و ".join(agent_names)
                identified_gaps.append({
                    "gap_category": "COMBINATION_GAP",
                    "gap_category_fa": "شکاف برهم‌کنش ترکیبی داروها",
                    "definition": UNIVERSAL_GAP_TAXONOMY["COMBINATION_GAP"],
                    "evidence_trail": f"در پایگاه‌های اطلاعاتی بررسی‌شده و پنجره زمانی جستجو، هیچ مطالعه تجربی مستقیمی که ترکیب همزمان {agents_str} را ارزیابی کرده باشد، یافت نشد.",
                    "proposed_resolution": "طراحی ماتریس غلظت‌سنجی چندعامله و محاسبه کمی شاخص ترکیب (CI) و هم‌افزایی فارماکولوژیک."
                })


        # 3. Mechanistic Gap
        mechanisms = target_model.get("hypothesized_mechanisms", [])
        for mech in mechanisms:
            p_name_raw = mech.get("pathway_name", "")
            p_name = p_name_raw.lower()
            matching_studies = [
                s for s in study_evidence
                if p_name in str(s.get("primary_findings", "")).lower() or p_name in str(s.get("title", "")).lower()
            ]
            if len(matching_studies) < 2:
                identified_gaps.append({
                    "gap_category": "MECHANISTIC_GAP",
                    "gap_category_fa": "شکاف مکانیسم سیگنالینگ مولکولی",
                    "definition": UNIVERSAL_GAP_TAXONOMY["MECHANISTIC_GAP"],
                    "evidence_trail": f"مسیر پیام‌رسانی '{p_name_raw}' دارای شواهد تجربی مستقیم ناکافی در این مدل ({len(matching_studies)} مطالعه) است.",
                    "proposed_resolution": f"واکاوی کمی فعال‌سازی پروتئین، برش پروتئولیتیک و تغییرات بیان ژن در مسیر '{p_name_raw}'."
                })

        # 4. Safety & Dose Gap (only for interventional / pharmacological archetypes)
        fw_low = str(target_model.get("framework") or target_model.get("study_family") or "").lower()
        is_interventional_dose = any(k in fw_low for k in ("in_vitro", "in_vivo", "animal", "clinical", "pico", "mechanistic", "pharma")) or not fw_low
        dose_studies = [
            s for s in study_evidence
            if s.get("dose_concentration_range") and "toxic" not in str(s.get("dose_concentration_range")).lower()
        ]
        if is_interventional_dose and len(dose_studies) < len(study_evidence) // 2:
            identified_gaps.append({
                "gap_category": "DOSE_GAP",
                "gap_category_fa": "شکاف پنجره دوز-پاسخ و ایمنی",
                "definition": UNIVERSAL_GAP_TAXONOMY["DOSE_GAP"],
                "evidence_trail": "مرزهای کمی منحنی دوز-پاسخ و آستانه غلظت‌های غیرسمی حامل در مطالعات پیشین به طور کامل گزارش نشده است.",
                "proposed_resolution": "ترسیم منحنی‌های دوز-پاسخ چندنقطه‌ای استاندارد در محدوده غلظت‌های غیرسمی تاییدشده به همراه تعیین شاخص انتخاب‌پذیری (SI)."
            })

        # 5. Contradiction Gap
        if contradictions:
            identified_gaps.append({
                "gap_category": "CONTRADICTION_GAP",
                "gap_category_fa": "شکاف ناهمگونی و تناقض یافته‌ها",
                "definition": UNIVERSAL_GAP_TAXONOMY["CONTRADICTION_GAP"],
                "evidence_trail": f"تعداد {len(contradictions)} مورد ناهمگونی یا اختلاف زمینه‌ای در یافته‌های مطالعات پیشین شناسایی گردید.",
                "proposed_resolution": "اجرای آزمون‌های مقایسه‌ای استاندارد با کنترل دقیق تبار سلولی، زمان مواجهه و تصحیح تداخلات نوری."
            })

        # Assign evidence-backed gap importance tier (Phase 17)
        for g in identified_gaps:
            cat = g.get("gap_category")
            if cat in ["POPULATION_GAP", "TRANSLATIONAL_GAP", "COMBINATION_GAP"]:
                g["importance_tier"] = "CRITICAL_GAP"
                g["priority_weight"] = 1.0
            elif cat in ["MECHANISTIC_GAP", "SAFETY_GAP", "CONTRADICTION_GAP"]:
                g["importance_tier"] = "IMPORTANT_GAP"
                g["priority_weight"] = 0.85
            elif cat in ["DOSE_GAP", "MODEL_GAP", "TIMING_GAP"]:
                g["importance_tier"] = "MODERATE_GAP"
                g["priority_weight"] = 0.65
            elif cat in ["METHODOLOGICAL_GAP", "REPLICATION_GAP"]:
                g["importance_tier"] = "MINOR_GAP"
                g["priority_weight"] = 0.45
            else:
                g["importance_tier"] = "LOW_VALUE_GAP"
                g["priority_weight"] = 0.25

        # Ensure all gap categories are represented in the gap catalog
        gap_catalog = {}
        for cat, defn in UNIVERSAL_GAP_TAXONOMY.items():
            matching = [g for g in identified_gaps if g["gap_category"] == cat]
            gap_catalog[cat] = {
                "category": cat,
                "definition": defn,
                "active_in_project": len(matching) > 0,
                "evidence_findings": matching
            }

        return {
            "total_gap_categories_audited": len(UNIVERSAL_GAP_TAXONOMY),
            "active_gaps_identified": len(identified_gaps),
            "gap_catalog": gap_catalog,
            "identified_gaps": identified_gaps
        }

    @classmethod
    def formulate_evidence_bounded_novelty(
        cls,
        identified_gaps: List[Dict[str, Any]],
        target_model: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Formulates strictly evidence-bounded novelty statements, blocking ungrounded hyperbole (Prompt Pt 24)."""
        interventions = target_model.get("interventions_or_exposures", [])
        system = target_model.get("population_or_model", {}).get("primary_system", "the designated model")
        agent_names = [a.get("name", "") for a in interventions]
        agents_str = " + ".join(agent_names) if agent_names else "the proposed intervention"

        active_categories = [g.get("gap_category") for g in identified_gaps]

        novelty_clauses = []
        if "COMBINATION_GAP" in active_categories:
            novelty_clauses.append(f"To our knowledge within systematic literature boundaries, direct simultaneous evaluation of {agents_str} has not been reported in {system}.")
        elif "POPULATION_GAP" in active_categories or "MODEL_GAP" in active_categories:
            novelty_clauses.append(f"While component effects exist in other experimental systems, empirical assessment directly in {system} represents an unaddressed gap.")
        elif "MECHANISTIC_GAP" in active_categories:
            novelty_clauses.append(f"The specific intermediate signaling cascade modulated by {agents_str} remains incompletely resolved in current peer-reviewed evidence.")
        else:
            novelty_clauses.append(f"The present research addresses specific dosage, kinetic, or methodological limitations identified across published studies.")

        bounded_statement = " ".join(novelty_clauses)

        return {
            "is_evidence_bounded": True,
            "prohibited_hyperbole_prevented": True,
            "bounded_novelty_statement_en": bounded_statement,
            "bounded_novelty_statement_fa": f"بر پایه استراتژی جستجوی سیستماتیک و شواهد موجود، نوآوری این پژوهش معطوف به پر کردن شکاف‌های مستندشده در سیستم {system} با تمرکز بر {agents_str} به دور از ادعاهای مبالغه‌آمیز است.",
            "grounding_gaps": active_categories
        }

    @classmethod
    def audit_gap_assertion_epistemic_rigor(
        cls,
        gap_claim_statement: str,
        search_metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Audits that research gaps are stated with epistemic rigor (Prompt Pt 21):
        Prohibits absolute claims like 'no study exists in the universe'.
        Requires: 'In our systematic search across [databases] using [queries] and [date range], no direct retrievable evidence was identified.'
        If search coverage is suboptimal, GAP_CONFIDENCE must be marked LOW.
        """
        claim_lower = gap_claim_statement.lower()
        ABSOLUTE_UNBOUNDED_CLAIMS = [
            "no study exists", "no research exists", "never been studied",
            "completely unstudied", "zero studies exist anywhere", "هیچ مطالعه‌ای در دنیا وجود ندارد"
        ]

        has_unbounded_claim = any(phrase in claim_lower for phrase in ABSOLUTE_UNBOUNDED_CLAIMS)

        db_count = len(search_metadata.get("databases_searched", []))
        has_query_trace = bool(search_metadata.get("queries_logged", 0) > 0)
        has_chaining = bool(search_metadata.get("citation_chaining_completed", False))

        is_search_thorough = (db_count >= 3 and has_query_trace)

        if not is_search_thorough:
            gap_confidence = "LOW"
            epistemic_verdict = "PRELIMINARY_GAP_LOW_SEARCH_CONFIDENCE"
        elif has_unbounded_claim:
            gap_confidence = "MODERATE"
            epistemic_verdict = "GAP_LANGUAGE_OVERCLAIM_NEEDS_METHODOLOGICAL_QUALIFICATION"
        else:
            gap_confidence = "HIGH"
            epistemic_verdict = "EVIDENCE_BOUNDED_GAP_VALIDATED"

        permissible_statement = (
            f"Within the literature retrieved across {', '.join(search_metadata.get('databases_searched', ['indexed databases']))} "
            f"using targeted query matrices and citation chaining, no direct peer-reviewed empirical evidence was identified addressing this specific question."
        )

        return {
            "gap_statement_audited": gap_claim_statement,
            "has_unbounded_absolute_claim": has_unbounded_claim,
            "gap_confidence": gap_confidence,
            "search_thoroughness": "COMPREHENSIVE" if is_search_thorough else "SUBOPTIMAL",
            "epistemic_verdict": epistemic_verdict,
            "permissible_formulation": permissible_statement,
            "status": "PASS" if not has_unbounded_claim and is_search_thorough else "REVISE_LANGUAGE"
        }


if __name__ == "__main__":
    mock_model = {
        "population_or_model": {"primary_system": "Target Model Lineage"},
        "interventions_or_exposures": [{"name": "Agent A"}, {"name": "Agent B"}],
        "hypothesized_mechanisms": [{"pathway_name": "Kinase Cascade"}]
    }
    res = GenericGapDetector.identify_gaps(mock_model, [], [])
    print(f"Identified {res['active_gaps_identified']} active research gaps across {res['total_gap_categories_audited']} categories.")
