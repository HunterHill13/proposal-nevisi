#!/usr/bin/env python3
"""
proposal_structure_validator.py - Strict Institutional 14-Section Proposal Structure Gate
Proposal-Nevisi Engine v14.0 (Universal Biomedical Architecture)

Validates that proposal documents (Markdown and compiled DOCX) strictly adhere
to the institutional Iranian medical research structure without section merging,
omission, or ordering drift.
"""

import os
import re
import sys
from typing import Dict, List, Any, Optional
try:
    from core_policies import MANDATORY_28_SECTIONS, MANDATORY_14_SECTIONS, MANDATORY_SUBSECTIONS_13, SECTION_CONTENT_EXPECTATIONS
except ImportError:
    from scripts.core_policies import MANDATORY_28_SECTIONS, MANDATORY_14_SECTIONS, MANDATORY_SUBSECTIONS_13, SECTION_CONTENT_EXPECTATIONS

class ProposalStructureValidator:
    """Validates structural integrity, ordering, and presence of all required sections."""

    @classmethod
    def is_28_section_format(cls, text: str) -> bool:
        """Determines if the proposal text follows the canonical 28-section structure."""
        if re.search(r"(?:^|\n)##?\s*(?:28|۲۸)[\.\-:]?", text):
            return True
        if re.search(r"(?:^|\n)##?\s*(?:14|۱۴)[\.\-:]?\s*(?:نوع\s*مطالعه|study\s*type)", text):
            return True
        if re.search(r"(?:^|\n)##?\s*(?:27|۲۷)[\.\-:]?", text):
            return True
        return False

    @classmethod
    def validate_proposal_text(cls, text: str) -> Dict[str, Any]:
        """Audits markdown proposal text for adherence (supporting 28-section canonical and 14-section legacy)."""
        if cls.is_28_section_format(text):
            return cls.validate_28_section_text(text)
        return cls.validate_14_section_text(text)

    @classmethod
    def validate_28_section_text(cls, text: str) -> Dict[str, Any]:
        """Audits markdown proposal text for canonical 28-section adherence."""
        section_status = []
        last_index = -1
        ordering_violated = False

        PERSIAN_DIGITS = {str(i): "".join("۰۱۲۳۴۵۶۷۸۹"[int(d)] for d in str(i)) for i in range(1, 35)}

        # 1. Audit 28 Top-level sections
        for num, name, patterns in MANDATORY_28_SECTIONS:
            p_num = PERSIAN_DIGITS.get(str(num), str(num))
            pattern_regex = rf"(?:^|\n)##?\s*(?:{num}|{p_num})[\.\-:\s]+[^\n]*?(?:{'|'.join(patterns)})"
            match = re.search(pattern_regex, text, re.IGNORECASE)
            if match:
                found_pos = match.start()
                if found_pos < last_index:
                    ordering_violated = True
                last_index = found_pos
                section_status.append({"section_num": num, "name": name, "found": True, "pos": found_pos})
            else:
                section_status.append({"section_num": num, "name": name, "found": False, "pos": -1})

        missing_sections = [s["name"] for s in section_status if not s["found"]]

        # 2. Check Variable Table (including JBI PCC Extraction Matrix) and Timeline
        has_var_table = bool(
            re.search(r"\|\s*نام\s*متغیر\s*\|", text)
            or re.search(r"\|\s*متغیر\s*\|", text)
            or re.search(r"\|\s*محور\s*استخراج", text)
            or re.search(r"\|\s*مؤلفه\s*(?:PCC|JBI)", text, re.IGNORECASE)
        )
        has_timeline = bool(re.search(r"\|\s*فاز[^\n\|]*\|", text) or re.search(r"\|\s*مرحله[^\n\|]*\|", text) or re.search(r"گانت", text) or re.search(r"زمان[\s\-\u200c]*بندی", text))

        # 3. Content Depth Audit
        words = text.split()
        total_word_count = len(words)

        sec_2_match = re.search(r"(?:^|\n)##?\s*(?:2|۲)[\.\-:]?\s*بیان\s*مس[ئأه]له", text)
        sec_3_match = re.search(r"(?:^|\n)##?\s*(?:3|۳)[\.\-:]?\s*مرور\s*بر\s*منابع", text)
        sec_4_match = re.search(r"(?:^|\n)##?\s*(?:4|۴)[\.\-:]?\s*اهمیت\s*و\s*ضرورت", text)

        sec_2_words = 0
        if sec_2_match and sec_3_match:
            sec_2_text = text[sec_2_match.end():sec_3_match.start()]
            sec_2_words = len(sec_2_text.split())

        sec_3_words = 0
        if sec_3_match and sec_4_match:
            sec_3_text = text[sec_3_match.end():sec_4_match.start()]
            sec_3_words = len(sec_3_text.split())

        # 4. Reference count in Section 28 (Ceiling: 25, Floor: 15)
        sec_28_text = ""
        sec_28_match = re.search(r"(?:^|\n)##?\s*(?:28|۲۸)[\.\-:]?\s*(?:منابع|references)", text, re.IGNORECASE)
        if sec_28_match:
            sec_28_text = text[sec_28_match.end():]
        ref_entries = re.findall(r'(?:^|\n)\s*(?:\[\s*\d+\s*\]|\d+\.\s+)', sec_28_text)
        ref_count = len(ref_entries)

        ref_count_valid = True
        ref_violation = None
        if sec_28_match:
            if ref_count > 25:
                ref_count_valid = False
                ref_violation = f"EXCEEDS_MAX_REFERENCE_CEILING_25 (Count: {ref_count}, Ceiling: 25)"
            elif ref_count < 15:
                ref_count_valid = False
                ref_violation = f"BELOW_MIN_REFERENCE_FLOOR_15 (Count: {ref_count}, Floor: 15)"

        # 5. Check Section 3 for prohibited artificial axis headers
        has_artificial_axis_headers = False
        if sec_3_match and sec_4_match:
            sec_3_body = text[sec_3_match.end():sec_4_match.start()]
            if re.search(r'###\s*محور\s+', sec_3_body) or re.search(r'###\s*Axis\s+', sec_3_body, re.IGNORECASE):
                has_artificial_axis_headers = True

        passed = (
            len(missing_sections) == 0 and
            not ordering_violated and
            has_var_table and
            has_timeline and
            (ref_count_valid or not sec_28_match) and
            not has_artificial_axis_headers
        )

        status_str = "PASS" if passed else "FAIL"

        return {
            "status": status_str,
            "PROPOSAL_STRUCTURE_VALIDATION": status_str,
            "format_detected": "28_SECTIONS",
            "all_28_sections_present": len(missing_sections) == 0,
            "all_14_sections_present": True,
            "all_subsections_13_present": True,
            "section_ordering_intact": not ordering_violated,
            "variable_table_present": has_var_table,
            "timeline_schedule_present": has_timeline,
            "reference_count": ref_count,
            "reference_count_valid": ref_count_valid,
            "reference_ceiling_violation": ref_violation,
            "has_artificial_axis_headers": has_artificial_axis_headers,
            "total_word_count": total_word_count,
            "problem_statement_word_count": sec_2_words,
            "literature_review_word_count": sec_3_words,
            "missing_sections": missing_sections,
            "missing_subsections_13": [],
            "section_audit_details": section_status
        }

    @classmethod
    def validate_14_section_text(cls, text: str) -> Dict[str, Any]:
        """Audits markdown proposal text for 14-section adherence."""
        section_status = []
        last_index = -1
        ordering_violated = False

        PERSIAN_DIGITS = {
            "1": "۱", "2": "۲", "3": "۳", "4": "۴", "5": "۵",
            "6": "۶", "7": "۷", "8": "۸", "9": "۹", "10": "۱۰",
            "11": "۱۱", "12": "۱۲", "13": "۱۳", "14": "۱۴"
        }

        # 1. Audit 14 Top-level sections
        for num, name, patterns in MANDATORY_14_SECTIONS:
            p_num = PERSIAN_DIGITS.get(str(num), str(num))
            pattern_regex = rf"(?:^|\n)##?\s*(?:{num}|{p_num})[\.\-:\s]+[^\n]*?(?:{'|'.join(patterns)})"
            match = re.search(pattern_regex, text, re.IGNORECASE)
            if match:
                found_pos = match.start()
                if found_pos < last_index:
                    ordering_violated = True
                last_index = found_pos
                section_status.append({"section_num": num, "name": name, "found": True, "pos": found_pos})
            else:
                section_status.append({"section_num": num, "name": name, "found": False, "pos": -1})

        missing_sections = [s["name"] for s in section_status if not s["found"]]

        # 2. Audit Section 13 Sub-sections
        sec_13_text = ""
        sec_13_match = re.search(r"(?:^|\n)##?\s*(?:13|۱۳)[\.\-:]?\s*(?:روش\s*اجرا|متدولوژی)", text)
        sec_14_match = re.search(r"(?:^|\n)##?\s*(?:14|۱۴)[\.\-:]?\s*(?:منابع|فهرست\s*منابع)", text)
        if sec_13_match:
            start_pos = sec_13_match.end()
            end_pos = sec_14_match.start() if sec_14_match else len(text)
            sec_13_text = text[start_pos:end_pos]

        subsec_status = []
        for sub_id, sub_name, patterns in MANDATORY_SUBSECTIONS_13:
            p_sub_id = sub_id.replace("13-", "۱۳-")
            for en_d, fa_d in [("1", "۱"), ("2", "۲"), ("3", "۳"), ("4", "۴"), ("5", "۵"), ("6", "۶"), ("7", "۷"), ("8", "۸"), ("9", "۹"), ("0", "۰")]:
                p_sub_id = p_sub_id.replace(en_d, fa_d)
            pattern_regex = rf"(?:^|\n)###?\s*(?:{sub_id}|{p_sub_id})[\.\-:\s]+[^\n]*?(?:{'|'.join(patterns)})"
            found = bool(re.search(pattern_regex, sec_13_text, re.IGNORECASE))
            subsec_status.append({"subsection_id": sub_id, "name": sub_name, "found": found})

        missing_subsections = [s["name"] for s in subsec_status if not s["found"]]

        # 3. Check Variable Table and Timeline
        has_var_table = bool(re.search(r"\|\s*نام\s*متغیر\s*\|", text) or re.search(r"\|\s*متغیر\s*\|", text))
        has_timeline = bool(re.search(r"\|\s*فاز[^\n\|]*\|", text) or re.search(r"\|\s*مرحله[^\n\|]*\|", text) or re.search(r"گانت", text) or re.search(r"زمان[\s\-\u200c]*بندی", text))

        # 4. Content Depth Audit (Minimum Word Counts & Substantive Proportions)
        words = text.split()
        total_word_count = len(words)
        
        # Word counts per section
        sec_2_match = re.search(r"(?:^|\n)##?\s*(?:2|۲)[\.\-:]?\s*بیان\s*مس[ئأه]له", text)
        sec_3_match = re.search(r"(?:^|\n)##?\s*(?:3|۳)[\.\-:]?\s*مرور\s*بر\s*منابع", text)
        sec_4_match = re.search(r"(?:^|\n)##?\s*(?:4|۴)[\.\-:]?\s*اهمیت\s*و\s*ضرورت", text)
        
        sec_2_words = 0
        if sec_2_match and sec_3_match:
            sec_2_text = text[sec_2_match.end():sec_3_match.start()]
            sec_2_words = len(sec_2_text.split())
            
        sec_3_words = 0
        if sec_3_match and sec_4_match:
            sec_3_text = text[sec_3_match.end():sec_4_match.start()]
            sec_3_words = len(sec_3_text.split())
        
        # 5. Reference count and Section 14 ceiling audit (Strict 15-25 References)
        sec_14_text = ""
        sec_14_match = re.search(r"(?:^|\n)##?\s*(?:14|۱۴)[\.\-:]?\s*(?:منابع|فهرست\s*منابع|references)", text, re.IGNORECASE)
        if sec_14_match:
            sec_14_text = text[sec_14_match.end():]
        ref_entries = re.findall(r'(?:^|\n)\s*(?:\[\s*\d+\s*\]|\d+\.\s+)', sec_14_text)
        ref_count = len(ref_entries)
        
        ref_count_valid = True
        ref_violation = None
        if sec_14_match and ref_count > 0:
            if ref_count > 25:
                ref_count_valid = False
                ref_violation = f"EXCEEDS_MAX_REFERENCE_CEILING_25 (Count: {ref_count}, Ceiling: 25)"
            elif ref_count < 15:
                ref_count_valid = False
                ref_violation = f"BELOW_MIN_REFERENCE_FLOOR_15 (Count: {ref_count}, Floor: 15)"

        # 6. Check Section 3 for prohibited artificial axis grouping headers
        has_artificial_axis_headers = False
        if sec_3_match and sec_4_match:
            sec_3_body = text[sec_3_match.end():sec_4_match.start()]
            if re.search(r'###\s*محور\s+', sec_3_body) or re.search(r'###\s*Axis\s+', sec_3_body, re.IGNORECASE):
                has_artificial_axis_headers = True

        passed = (
            len(missing_sections) == 0 and
            len(missing_subsections) == 0 and
            not ordering_violated and
            has_var_table and
            has_timeline and
            (ref_count_valid or not sec_14_match) and
            not has_artificial_axis_headers
        )

        status_str = "PASS" if passed else "FAIL"

        return {
            "status": status_str,
            "PROPOSAL_STRUCTURE_VALIDATION": status_str,
            "all_14_sections_present": len(missing_sections) == 0,
            "all_subsections_13_present": len(missing_subsections) == 0,
            "section_ordering_intact": not ordering_violated,
            "variable_table_present": has_var_table,
            "timeline_schedule_present": has_timeline,
            "reference_count": ref_count,
            "reference_count_valid": ref_count_valid,
            "reference_ceiling_violation": ref_violation,
            "has_artificial_axis_headers": has_artificial_axis_headers,
            "total_word_count": total_word_count,
            "problem_statement_word_count": sec_2_words,
            "literature_review_word_count": sec_3_words,
            "missing_sections": missing_sections,
            "missing_subsections_13": missing_subsections,
            "section_audit_details": section_status
        }

    @classmethod
    def validate_proposal_consistency(cls, model_or_proposal_dict: Dict[str, Any]) -> Dict[str, Any]:
        """Validates directed consistency graph across Title -> Question -> Objectives -> Hypotheses -> Variables -> Outcomes -> Design -> Analysis -> Conclusion Scope (Part 12)."""
        title = model_or_proposal_dict.get("research_title_fa") or model_or_proposal_dict.get("research_title_en") or ""
        cond = model_or_proposal_dict.get("target_condition", {})
        cond_name = cond.get("name_en") or cond.get("name_fa") or ""
        interventions = model_or_proposal_dict.get("interventions_or_exposures", [])
        outcomes = model_or_proposal_dict.get("primary_outcomes", [])
        framework = model_or_proposal_dict.get("framework", "")
        stat_plan = model_or_proposal_dict.get("statistical_analysis_plan", {})
        
        flags = []
        checks = {}

        # 1. Condition reflected in title
        has_cond_in_title = bool(cond_name and (cond_name.lower() in title.lower() or any(w.lower() in title.lower() for w in cond_name.split() if len(w) > 3)))
        checks["condition_in_title"] = has_cond_in_title or len(title) == 0
        if not checks["condition_in_title"]:
            flags.append("TITLE_CONDITION_MISMATCH")

        # 2. Interventions aligned with objectives/hypotheses
        agent_names = [a.get("name", "") for a in interventions if a.get("name")]
        checks["interventions_specified"] = len(agent_names) > 0 or framework in ["OBSERVATIONAL", "PECO"]
        if not checks["interventions_specified"]:
            flags.append("MISSING_INTERVENTIONS_IN_EXPERIMENTAL_GRAPH")

        # 3. Outcomes defined and linked
        outcome_names = [o.get("name", "") for o in outcomes if o.get("name")]
        checks["outcomes_specified"] = len(outcome_names) > 0
        if not checks["outcomes_specified"]:
            flags.append("MISSING_PRIMARY_OUTCOMES_GRAPH")

        # 4. Statistical plan matches framework
        primary_test = str(stat_plan.get("primary_analysis", ""))
        fw_up = str(framework).upper()
        test_matches_design = True
        if fw_up in ["DIAGNOSTIC", "DIAGNOSTIC_ACCURACY_AND_BIOMARKER"] and "حساسیت" not in primary_test and "sensitivity" not in primary_test.lower() and "roc" not in primary_test.lower():
            test_matches_design = False
            flags.append("DIAGNOSTIC_FRAMEWORK_ANALYSIS_MISMATCH")
        elif fw_up in ["PICO", "CLINICAL_TRIAL"] and not any(k in primary_test.lower() for k in ["itt", "قصد درمان", "cox", "anova", "t-test", "ancova"]):
            test_matches_design = False
            flags.append("CLINICAL_TRIAL_ANALYSIS_MISMATCH")
        elif "SCOPING" in fw_up and not any(k in primary_test.lower() for k in ["prisma", "jbi", "kappa", "کاپا", "نگاشت", "فراوانی", "توصیفی"]):
            test_matches_design = False
            flags.append("SCOPING_REVIEW_ANALYSIS_MISMATCH")
        elif "USABILITY" in fw_up and not any(k in primary_test.lower() for k in ["sus", "nielsen", "نیلسن", "کاربردپذیری", "تکلیف"]):
            test_matches_design = False
            flags.append("USABILITY_ANALYSIS_MISMATCH")

        checks["statistical_analysis_aligned"] = test_matches_design

        is_consistent = len(flags) == 0

        return {
            "consistency_status": "GRAPH_CONSISTENT" if is_consistent else "CONSISTENCY_BREACH",
            "is_internally_consistent": is_consistent,
            "consistency_checks": checks,
            "detected_inconsistencies": flags,
            "directed_graph_path": "Title -> Question -> Objectives -> Hypotheses -> Variables -> Outcomes -> Design -> Analysis -> Conclusion Scope"
        }

    _MUTUALLY_EXCLUSIVE_METHOD_PAIRS = [
        (
            "search_paradigm",
            ("جستجوی دومسیره", "جستجوی دو مسیره", "dual-path search", "dual path search"),
            ("جستجوی ماژولار", "modular search"),
        ),
        (
            "review_vs_rct",
            ("مرور روایتی", "مرور دامنه‌ای", "narrative review", "scoping review", "sanra", "prisma-scr"),
            ("کارآزمایی بالینی تصادفی", "randomized controlled trial", "consort"),
        ),
        (
            "observational_vs_rct",
            ("مطالعه مقطعی", "هم‌گروهی", "مورد-شاهدی", "cross-sectional", "cohort study", "case-control"),
            ("کارآزمایی بالینی تصادفی", "randomized controlled trial"),
        ),
    ]

    @classmethod
    def check_cross_section_terminology_consistency(cls, proposal_text: str) -> Dict[str, Any]:
        """
        Cross-Section Terminology Consistency Checker:
        Detects stale contradictory methodological/search terms in downstream sections
        (2, 4, 23, 26, 27) when authoritative design sections (13, 14, 22) declare
        a mutually exclusive paradigm.
        """
        from core_policies import parse_proposal_sections
        sections = parse_proposal_sections(proposal_text or "")
        auth_text = " ".join(sections.get(s, "") for s in (13, 14, 22)).lower()
        drifts: List[Dict[str, Any]] = []

        if not auth_text.strip():
            return {"is_consistent": True, "drifts_count": 0, "drifts": []}

        negation_prefix_re = re.compile(r'(?:فاقد|بدون|عدم|غیر|نه|not|without|no)\s+$', re.IGNORECASE)

        for pair_id, terms_a, terms_b in cls._MUTUALLY_EXCLUSIVE_METHOD_PAIRS:
            has_a = any(t.lower() in auth_text for t in terms_a)
            has_b = any(t.lower() in auth_text for t in terms_b)
            if has_a == has_b:
                continue
            excluded_terms = terms_b if has_a else terms_a
            adopted_label = terms_a[0] if has_a else terms_b[0]

            for sec_num in (2, 4, 23, 26, 27):
                sec_txt = sections.get(sec_num, "")
                if not sec_txt:
                    continue
                sec_low = sec_txt.lower()
                for stale_term in excluded_terms:
                    for m_st in re.finditer(re.escape(stale_term.lower()), sec_low):
                        idx = m_st.start()
                        prefix = sec_low[max(0, idx - 25):idx]
                        if negation_prefix_re.search(prefix):
                            continue
                        drifts.append({
                            "pair_id": pair_id,
                            "authoritative_term": adopted_label,
                            "stale_term": stale_term,
                            "section": sec_num,
                        })
                        break

        return {
            "is_consistent": len(drifts) == 0,
            "drifts_count": len(drifts),
            "drifts": drifts,
        }

    @classmethod
    def check_temporal_and_structural_parity(
        cls,
        proposal_text: str,
        current_year_gregorian: Optional[int] = None,
        current_year_jalali: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Temporal & Structural Parity Gate:
        1. Flags past absolute calendar years used as search-end cutoffs in prospective protocols (Sec 13/14/27).
        2. Checks Section 12 Gantt phase count vs Section 27 execution step count parity.
        """
        import datetime as _dt
        if current_year_gregorian is None:
            current_year_gregorian = _dt.date.today().year
        if current_year_jalali is None:
            current_year_jalali = current_year_gregorian - 621
        from core_policies import parse_proposal_sections
        sections = parse_proposal_sections(proposal_text or "")
        issues: List[Dict[str, Any]] = []

        cutoff_re = re.compile(
            r'(?:تا\s+(?:پایان|انتهای|تاریخ)?|until|through|up\s+to)\s+[^\n.]{0,30}?\b(1[34]\d{2}|20\d{2})\b',
            re.IGNORECASE,
        )
        digits_map = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
        for sec_num in (13, 14, 27):
            sec_txt = sections.get(sec_num, "").translate(digits_map)
            for m in cutoff_re.finditer(sec_txt):
                yr = int(m.group(1))
                is_past = (yr < current_year_jalali) if yr < 1600 else (yr < current_year_gregorian)
                if is_past:
                    issues.append({
                        "type": "PAST_SEARCH_CUTOFF_IN_PROSPECTIVE_PROTOCOL",
                        "section": sec_num,
                        "year": yr,
                        "excerpt": m.group(0)[:80],
                    })

        sec12 = sections.get(12, "").translate(digits_map)
        sec27 = sections.get(27, "").translate(digits_map)
        sec12_phases = 0
        if sec12:
            tbl_rows = [
                ln for ln in sec12.splitlines()
                if ln.strip().startswith("|")
                and not set(ln.replace("|", "").replace("-", "").replace(":", "").strip()) == set()
            ]
            if len(tbl_rows) >= 3:
                sec12_phases = len(tbl_rows) - 1
            else:
                sec12_phases = len(re.findall(r'(?:^|\n)\s*(?:فاز|مرحله|phase)\s*\d+', sec12, re.IGNORECASE))

        sec27_steps = 0
        if sec27:
            sec27_steps = len(re.findall(r'(?:^|\n)\s*(?:گام|مرحله|فاز|step|phase)\s*\d+', sec27, re.IGNORECASE))
            if sec27_steps == 0:
                sec27_steps = len(re.findall(r'(?:^|\n)\s*\d+[.)]\s+\S+', sec27))

        if sec12_phases >= 2 and sec27_steps >= 2 and sec12_phases != sec27_steps:
            issues.append({
                "type": "SECTION12_SECTION27_PHASE_STEP_PARITY_MISMATCH",
                "section12_phases": sec12_phases,
                "section27_steps": sec27_steps,
            })

        return {
            "is_aligned": len(issues) == 0,
            "issues_count": len(issues),
            "issues": issues,
        }

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            target_text = f.read()
        res = ProposalStructureValidator.validate_proposal_text(target_text)
        print("Validation Status:", res["PROPOSAL_STRUCTURE_VALIDATION"])
        if res["PROPOSAL_STRUCTURE_VALIDATION"] != "PASS":
            print("Missing sections:", res["missing_sections"])
            print("Missing subsections:", res["missing_subsections_13"])
            print("Ordering intact:", res["section_ordering_intact"])
    else:
        demo_text = """
        # 1. موضوع تحقیق
        ## 2. بیان مسئله
        ## 3. مرور بر منابع
        ## 4. اهمیت و ضرورت تحقیق
        ## 5. تعریف واژه‌ها
        ## 6. اهداف جزیی
        ## 7. اهداف کلی
        ## 8. اهداف کاربردی
        ## 9. فرضیات و سوالات
        ## 10. دستاوردها
        ## 11. جدول متغیرها
        | نام متغیر | نقش متغیر | نوع متغیر | تعریف عملیاتی | نحوه اندازه‌گیری |
        | متغیر A | مستقل | کیفی | تعریف | روش |
        ## 12. جدول زمان‌بندی و مراحل اجرا
        | فاز | ماه |
        | ۱ | ۲ |
        ## 13. روش اجرا
        ### 13-1. نوع مطالعه
        ### 13-2. جامعه مورد مطالعه
        ### 13-3. محل انجام مطالعه
        ### 13-4. معیارهای ورود به مطالعه
        ### 13-5. معیارهای خروج از مطالعه
        ### 13-6. ابزارهای گردآوری اطلاعات
        ### 13-7. تعیین روایی ابزار
        ### 13-8. تعیین پایایی ابزار
        ### 13-9. حجم نمونه و روش محاسبه آن
        ### 13-10. روش تجزیه و تحلیل داده
        ### 13-11. ملاحظات اخلاقی در صورت نیاز
        ### 13-12. نحوه رعایت نکات امنیتی و حفاظت پروژه
        ### 13-13. مشکلات و محدودیت‌ها
        ### 13-14. شیوه اجرایی مراحل طرح
        ## 14. فهرست منابع
        [1] Author et al.
        """
        res = ProposalStructureValidator.validate_proposal_text(demo_text)
        print("Demo Validation Status:", res["PROPOSAL_STRUCTURE_VALIDATION"])
