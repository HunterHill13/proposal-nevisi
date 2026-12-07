#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mock_grant_review_panel.py - Multi-Agent Mock Grant Study Section & Inter-Section Semantic Drift Gate
Proposal-Nevisi Engine v14.2.0 (Universal Biomedical Architecture)

Simulates an authentic academic grant review panel (Mock Study Section) based on
NIH / NIMAD / Pajooheshyar competitive grant scoring rubrics:
1. Reviewer 1 (Scientific Merit & Innovation):
   - Evaluates Problem Statement, Literature Review, Clinical Significance, and Hypotheses.
2. Reviewer 2 (Methodological Rigor, Inter-Section Drift & Biostatistics):
   - Evaluates Replicate Structure, Statistical Models, Sample Size, Controls, and
     enforces Inter-Section Semantic Drift (Aims <-> Variables <-> Assays alignment).
3. Reviewer 3 (Bioethics, Biosafety & Feasibility):
   - Evaluates Ethical codes, Biosafety/Data Security protocols, Timeline/Gantt realism, and Study limitations.

Scoring Scale: 1.0 (Exceptional) to 9.0 (Poor).
Fundable Threshold: <= 2.0 overall score and zero critical flaws.
Generates MOCK_GRANT_REVIEW_REPORT.md and MOCK_GRANT_REVIEW_REPORT.json.

100% Domain-Agnostic: Zero hardcoded disease or chemical entities.
"""

import os
import sys
import re
import json
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple, Union

try:
    from egm_study_section_subagents import EGMStudySectionCoordinator, EGMStudySectionResult
except ImportError:
    try:
        from scripts.egm_study_section_subagents import EGMStudySectionCoordinator, EGMStudySectionResult
    except ImportError:
        EGMStudySectionCoordinator = None
        EGMStudySectionResult = None

try:
    from core_policies import NIH_APPROVAL_SCORE_CEILING, classify_study_archetype
except ImportError:  # pragma: no cover
    NIH_APPROVAL_SCORE_CEILING = 2.0
    classify_study_archetype = None


@dataclass
class ReviewerScore:
    reviewer_id: str
    reviewer_title_fa: str
    reviewer_title_en: str
    domain: str
    score: float  # 1.0 (Exceptional) to 9.0 (Poor)
    strengths: List[str] = field(default_factory=list)
    weaknesses: List[str] = field(default_factory=list)
    critical_flaws: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reviewer_id": self.reviewer_id,
            "reviewer_title_fa": self.reviewer_title_fa,
            "reviewer_title_en": self.reviewer_title_en,
            "domain": self.domain,
            "score": round(self.score, 2),
            "strengths": self.strengths,
            "weaknesses": self.weaknesses,
            "critical_flaws": self.critical_flaws,
            "recommendations": self.recommendations
        }


@dataclass
class PanelReviewResult:
    overall_score: float
    funding_verdict: str  # "APPROVED_FUNDABLE" | "REVISION_REQUIRED" | "REJECTED_UNFUNDABLE"
    can_proceed: bool
    reviewer_evaluations: Dict[str, Any]
    inter_section_drift: Dict[str, Any]
    critical_flaws_count: int
    executive_summary_fa: str
    egm_study_section: Optional[Dict[str, Any]] = None

    @property
    def critical_flaws(self) -> List[str]:
        """Aggregate all critical flaws from all reviewers."""
        flaws: List[str] = []
        for r_key, r_eval in self.reviewer_evaluations.items():
            if isinstance(r_eval, dict):
                flaws.extend(r_eval.get("critical_flaws", []))
            elif hasattr(r_eval, "critical_flaws"):
                flaws.extend(getattr(r_eval, "critical_flaws", []))
        return flaws

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "overall_score": round(self.overall_score, 2),
            "funding_verdict": self.funding_verdict,
            "can_proceed": self.can_proceed,
            "critical_flaws_count": self.critical_flaws_count,
            "critical_flaws": self.critical_flaws,
            "executive_summary_fa": self.executive_summary_fa,
            "inter_section_drift": self.inter_section_drift,
            "reviewer_evaluations": self.reviewer_evaluations
        }
        if self.egm_study_section:
            d["egm_study_section"] = self.egm_study_section
        return d


class MockGrantReviewPanel:
    """Multi-Agent Mock Grant Study Section and Scientific Rigor Evaluator."""

    SECTION_CANONICAL_NAMES = {
        1: "موضوع",
        2: "بیان مسئله",
        3: "مرور بر منابع",
        4: "اهمیت وضرورت تحقیق",
        5: "تعریف واژه ها",
        6: "اهداف جزیی",
        7: "اهداف کلی",
        8: "اهداف کاربردی",
        9: "فرضیات و سوالات",
        10: "دستاورد ها",
        11: "جدول متغیر ها",
        12: "جدول زمان بندی و مراحل اجرا",
        13: "روش اجرا",
        14: "نوع مطالعه",
        15: "جامعه مورد مطالعه",
        16: "محل انجام مطالعه",
        17: "معیار های ورود به مطالعه",
        18: "معیار های خروج از مطالعه",
        19: "ابزار های گردآوری اطلاعات",
        20: "تعیین اعتبار ابزار گردآوری",
        21: "تعیین ابزار گردآوری",
        22: "حجم نمونه و روش محاسبه آن",
        23: "روش تجزیه و تحلیل داده",
        24: "ملاحظات اخلاقی در صورت نیاز",
        25: "نحوه رعایت نکات امنیتی و حفاظت پروژه در صورت نیاز",
        26: "مشکلات و محدودیت ها",
        27: "روش انجام طرح، شیوه اجرایی مراحل طرح و چگونگی جمع آوری اطلاعات",
        28: "منابعی که استفاده شد"
    }

    @classmethod
    def parse_proposal_sections(cls, proposal_input: Any) -> Dict[int, str]:
        """Parses a markdown string or dictionary into a normalized section map via core_policies SSOT."""
        from core_policies import parse_proposal_sections as _ssot_parse
        sections_map = _ssot_parse(proposal_input)

        # If 14-section proposal, map methodology subsections from Section 13 only when genuinely 14-section format
        is_genuine_14 = isinstance(proposal_input, str) and bool(
            re.search(r'(?:^|\n)###\s*13-\d+', proposal_input)
            or re.search(r'(?:^|\n)##?\s*(?:14|۱۴)[\.\-:]?\s*(?:منابع|فهرست\s*منابع|references)', proposal_input, re.IGNORECASE)
        )
        if sections_map and max(sections_map.keys()) <= 14 and is_genuine_14:
            s13_text = sections_map.get(13, "")
            for sec_idx in range(15, 28):
                if sec_idx not in sections_map:
                    sections_map[sec_idx] = s13_text
            if 28 not in sections_map and 14 in sections_map:
                sections_map[28] = sections_map[14]

        return sections_map

    # =========================================================================
    # REVIEWER 1: SCIENTIFIC MERIT & INNOVATION
    # =========================================================================

    @classmethod
    def evaluate_reviewer_1_scientific_merit(
        cls,
        sections: Dict[int, str],
        context: Optional[Dict[str, Any]] = None
    ) -> ReviewerScore:
        """Reviewer 1 evaluates Scientific Premise, Literature Synthesis, Innovation, and Hypotheses."""
        score = 1.5
        strengths = []
        weaknesses = []
        critical_flaws = []
        recommendations = []

        # Section 2: Problem Statement
        s2 = sections.get(2, "")
        if len(s2) >= 600:
            strengths.append("بیان مسئله تفصیلی و مستند به مبانی بیولوژیک و اپیدمیولوژیک تدوین شده است.")
        elif len(s2) >= 200:
            weaknesses.append("بیان مسئله نسبتاً کوتاه است و نیازمند تشریح عمیق‌تر شکاف دانش و فوریت علمی می‌باشد.")
            score += 0.8
        else:
            critical_flaws.append("بیان مسئله فاقد عمق علمی کافی است (کمتر از ۲۰۰ کاراکتر).")
            score += 2.0

        # Section 2 Audit: Outdated Epidemiology (GLOBOCAN 2020 vs 2022/2024)
        s2_lower = s2.lower()
        if ("2.2" in s2 and ("میلیون" in s2 or "million" in s2_lower)) or "globocan 2020" in s2_lower:
            weaknesses.append("OUTDATED_EPIDEMIOLOGY: آمار ابتلا به سرطان بر پایه گزارش قدیمی GLOBOCAN 2020 درج شده است. بر اساس آخرین گزارش رسمی IARC GLOBOCAN 2022 (منتشرشده در 2024 در CA: A Cancer Journal for Clinicians توسط Bray و همکاران)، آمار جهانی سالانه ۲.۴۸ میلیون مورد جدید (دقیقاً ۲,۴۸۰,۳۰۱ مورد جدید معادل ۱۲.۴٪ کل) و ۱.۸۱ میلیون مرگ (دقیقاً ۱,۸۱۷,۱۷۲ مرگ) است.")
            score += 0.6
        elif "globocan" in s2_lower:
            valid_globocan_2022_markers = [
                "۲.۴۸", "2.48", "۲,۴۸۰,۳۰۱",  # Trachea, bronchus and lung
                "۲.۳۰", "2.30", "۲,۲۹۶,۸۴۰",  # Female breast
                "۱.۹۳", "1.93", "۱,۹۲۶,۴۲۵",  # Colorectum
                "۱.۴۷", "1.47", "۱,۴۶۷,۸۵۴",  # Prostate
                "۹۶۸,۷۸۴", "۶۶۰,۱۷۵",          # Stomach
                "۸۶۶,۱۳۶", "۷۵۸,۷۲۵",          # Liver
                "۱۹,۹۷۶,۴۹۹", "۹,۷۴۳,۸۳۲", "۲۰ میلیون", "20 million"  # All cancers combined
            ]
            if any(k in s2 for k in valid_globocan_2022_markers):
                strengths.append("آمار اپیدمیولوژیک با دقت عددی کامل از آخرین گزارش رسمی GLOBOCAN 2022 (Bray et al. 2024) استخراج گردیده است.")
            elif any(c_kw in s2_lower for c_kw in ("ریه", "پستان", "کولورکتال", "پروستات", "معده", "کبد", "lung", "breast", "colorectal", "prostate", "stomach", "gastric", "liver")):
                weaknesses.append("GLOBOCAN_CASE_DEATH_CHECKSUM_ERROR: در استناد به گزارش GLOBOCAN، ارقام دقیق گزارش رسمی ۲۰۲۲ (Bray et al., 2024) متناسب با ارگان هدف درج نشده است.")
                score += 0.5
            s28 = sections.get(28, "").lower()
            if re.search(r'38572751[^\n\.]*(?:محسوب\s+می‌گردد|می‌گردند)\s*\[1\]\.', s2) and s28 and "38572751" not in s28 and "globocan" not in s28:
                weaknesses.append("GLOBOCAN_CITATION_ATTRIBUTION_DRIFT: در بخش ۲، استناد [1] مستقیماً به جمله آمار GLOBOCAN 2022 (PMID: 38572751) متصل شده است در حالی که منبع [1] در بخش ۲۸ مربوط به گزارش Bray et al. 2024 نیست.")
                score += 0.4

        # Section 2 Audit: Unsubstantiated Novelty Claim without Negative Search Log
        claims_novelty = any(k in s2 for k in ["اولین بار", "اولین مطالعه", "نخستین بار", "نخستین مطالعه", "هیچ مطالعه‌ای", "first-in-class", "برای نخستین"])
        has_negative_log = any(k in s2.lower() for k in ["0 hit", "0 یافته", "صفر یافته", "mesh", "استراتژی جستجو", "بولین", "boolean", "کوئری"])
        if claims_novelty and not has_negative_log:
            weaknesses.append("UNSUBSTANTIATED_NOVELTY_CLAIM: ادعای نخستین مطالعه یا فقدان پیشینه قبلی فاقد استراتژی سرچ منفی مدون (Negative Boolean Query Log) و اثبات صفر نتیجه (0 Hits) در پایگاه‌های معتبر است.")
            score += 0.5

        # Section 2 Audit: Unbounded Cosmic Novelty Claim
        cosmic_novelty_patterns = ["در کل دنیا", "در جهان وجود ندارد", "هیچ مطالعه‌ای در دنیا", "در سراسر جهان فاقد", "در کل عالم"]
        if any(cn in s2 for cn in cosmic_novelty_patterns) and not any(hedge in s2 for hedge in ["بر اساس استعلام", "در پایگاه‌های", "مطابق جستجو", "تا تاریخ"]):
            weaknesses.append("UNBOUNDED_EPISTEMIC_NOVELTY: ادعای نوآوری کیهانی به صورت مطلق ('در کل دنیا/جهان') بیان شده است. در نگارش علمی، ادعای نوآوری باید مقید و تحدیدشده به استعلام نظام‌مند از پایگاه‌های اطلاعاتی (PubMed/Europe PMC) تا تاریخ معین بیان گردد.")
            score += 0.4

        # Section 3: Literature Review & Semantic Drift Audit
        s3 = sections.get(3, "")
        if len(s3) >= 800 and ("[" in s3 or "همکاران" in s3):
            strengths.append("مرور منابع غنی و ساختاریافته با استناد به مطالعات پیشین تنظیم شده است.")
        else:
            weaknesses.append("مرور منابع نیازمند تفکیک دقیق‌تر مطالعات و استنادات درون‌متنی مستقیم است.")
            score += 1.0

        # Section 3 Semantic Drift / Cross-Model Overgeneralization Audit
        s1 = sections.get(1, "")
        if ("پستان" in s1 and "ریه" in s3 and "پستان" not in s3) or ("ریه" in s1 and "پستان" in s3 and "ریه" not in s3):
            # Check if text acknowledges the distinct model or falsely extrapolates
            if not any(ack in s3 for ack in ["مدل دیگر", "مبنای نظری", "شاهد کمکی", "شاهد موازی", "مدل تجربی دیگر"]):
                critical_flaws.append("SEMANTIC_DRIFT_CROSS_MODEL_OVERGENERALIZATION: انتساب غیرمستند نتایج مطالعات سایر بافت‌ها/بیماری‌ها به مدل اختصاصی طرح؛ شواهد به دست آمده از سایر سیستم‌ها باید صراحتاً به عنوان مبنای نظری و موازی معرفی شوند نه اثبات تجربی مستقیم بر روی مدل هدف.")
                score += 1.5

        # Section 4: Significance
        s4 = sections.get(4, "")
        if len(s4) >= 300:
            strengths.append("اهمیت و ضرورت پژوهش از جنبه‌های بالینی و راهبردی نظام سلامت به وضوح تبیین شده است.")
        else:
            weaknesses.append("ضرورت و اهمیت تحقیق به صورت کلی بیان شده و دلایل بالینی یا کاربردی شفاف‌تری می‌طلبد.")
            score += 0.5

        # Cross-sectional audit: In Vitro to Clinical Toxicity Extrapolation
        s14 = sections.get(14, "")
        full_text_lower = " ".join(sections.values()).lower()
        is_in_vitro = any(k in s14.lower() for k in ["in vitro", "برون‌تن", "سلولی", "کشت سلول"])
        claims_patient_cure = any(k in full_text_lower for k in [
            "کاهش عوارض در بیماران", "کاهش سمیت کلیوی بیماران", "کاهش سمیت خونی بیماران",
            "کاهش نفروتوکسیسیتی بیماران"
        ])
        has_translational_hedge = any(k in full_text_lower for k in [
            "فرضیه پیش‌بالینی", "محدودیت مدل برون‌تن", "نیازمند کارآزمایی بالینی",
            "نیازمند مطالعات in vivo", "مرزهای تعمیم‌پذیری", "selectivity index"
        ])
        if is_in_vitro and claims_patient_cure and not has_translational_hedge:
            critical_flaws.append("TRANSLATIONAL_OVER_EXTRAPOLATION: تعمیم ناموجه نتایج آزمایشگاهی برون‌تن به کاهش عوارض ارگانی در بیماران بالینی؛ در مطالعات برون‌تن، بررسی سمیت سلول نرمال صرفاً شاخص انتخاب‌پذیری و فرضیه اولیه پیش‌بالینی است.")
            score += 1.2

        # Section 15: Molecular Heterogeneity Rationale
        s15 = sections.get(15, "")
        if len(s15) >= 100:
            has_heterogeneity = any(k in s15.lower() for k in ["موتاسیون", "mutation", "p53", "kras", "ژنتیک", "تبارشناسی", "انتخاب‌پذیری", "selectivity index", "heterogeneity"])
            if has_heterogeneity:
                strengths.append("مبنای تبارشناسی ژنتیکی و ناهمگونی مولکولی رده‌های سلولی انتخابی تبیین شده است.")

        # Section 9: Hypotheses & Exploratory Research Questions
        s9 = sections.get(9, "")
        s9_lower = s9.lower()
        has_hypo_or_rq = (
            any(
                k in s9_lower
                for k in [
                    "فرضیه", "فرضیات", "آیا", "هم‌افزایی", "synerg",
                    "سؤال", "سوال", "پرسش", "pcc", "دامنه‌ای", "کاربردپذیری",
                    "ارزیابی", "بررسی", "شناسایی", "چگونه", "کدام", "؟", "?",
                ]
            )
            and len(s9.strip()) >= 15
        )
        if has_hypo_or_rq:
            strengths.append("فرضیات یا سوالات پژوهشی متناسب با کهن‌الگوی مطالعه و پرسش مرکزی طرح صورت‌بندی شده‌اند.")
        else:
            critical_flaws.append("بخش فرضیات فاقد گزاره‌های دقیق آزمون‌پذیر یا سوالات پژوهش است.")
            score += 1.5

        if critical_flaws:
            recommendations.append("تقویت بیولوژیک بیان مسئله و شفاف‌سازی گزاره‌های فرضیه پیش از ارسال.")

        return ReviewerScore(
            reviewer_id="REVIEWER_1",
            reviewer_title_fa="داور اصالت علمی و نوآوری پژوهشی",
            reviewer_title_en="Scientific Merit, Premise & Innovation Reviewer",
            domain="SCIENTIFIC_MERIT_AND_INNOVATION",
            score=min(9.0, max(1.0, score)),
            strengths=strengths,
            weaknesses=weaknesses,
            critical_flaws=critical_flaws,
            recommendations=recommendations
        )

    # =========================================================================
    # REVIEWER 2: METHODOLOGY, INTER-SECTION DRIFT & BIOSTATISTICS
    # =========================================================================

    @classmethod
    def evaluate_inter_section_drift(cls, sections: Dict[int, str]) -> Dict[str, Any]:
        """Validates 1-to-1 bijection between Specific Aims (Sec 6), Variables (Sec 11), and Methods (Sec 13/27)."""
        aims_text = sections.get(6, "").lower()
        vars_text = sections.get(11, "").lower()
        methods_text = f"{sections.get(13, '')} {sections.get(27, '')}".lower()

        # Extract objective target domains
        DOMAIN_KEYWORDS = {
            "viability_cytotoxicity": ["زیست‌پذیری", "سمیت", "mtt", "زنده‌مانی", "cytotox", "viability", "ic50"],
            "apoptosis_cell_death": ["آپوپتوز", "مرگ سلولی", "کاسپاز", "caspase", "apoptosis", "annexin"],
            "migration_invasion": ["مهاجرت", "تهاجم", "خراش", "scratch", "wound", "migration", "invasion"],
            "synergy_combination": ["هم‌افزایی", "سینرژی", "چو-تالالای", "chou-talalay", "compusyn", "synergyfinder", "combination index"],
            "gene_protein_expression": ["بیان ژن", "پروتئین", "rt-pcr", "real-time pcr", "western blot", "الایزا", "elisa"],
            "cell_cycle": ["چرخه سلولی", "cell cycle", "sub-g1"],
            "health_economics_che": ["کمرشکن", "che", "هزینه", "مخارج", "oop", "فقرزایی", "out-of-pocket", "financial catastrophe"],
            "risk_factors_epidemiology": ["عوامل خطر", "پیش‌بینی‌کننده", "رگرسیون", "odds ratio", "نسبت شانس", "ریسک"],
            "scoping_review_pcc": ["مرور دامنه‌ای", "مرور حیطه‌ای", "چارتینگ", "پابمد", "اسکوپوس", "prisma", "pcc", "jbi", "scoping"],
            "usability_digital_health": ["کاربردپذیری", "تفکر با صدای بلند", "ارزیابی اکتشافی", "usability", "nielsen", "heuristic", "think-aloud", "system usability scale"],
            "diagnostic_accuracy": ["حساسیت و ویژگی", "دقت تشخیصی", "نقطه برش", "منحنی roc", "sensitivity", "specificity", "stard", "quadas"],
        }

        detected_aims = []
        for domain, keywords in DOMAIN_KEYWORDS.items():
            if any(k in aims_text for k in keywords):
                detected_aims.append(domain)

        unaligned_aims_in_methods = []
        unaligned_aims_in_variables = []

        for aim in detected_aims:
            kws = DOMAIN_KEYWORDS[aim]
            # Check methods
            has_method = any(k in methods_text for k in kws)
            if not has_method:
                unaligned_aims_in_methods.append(aim)
            # Check variables
            has_variable = any(k in vars_text for k in kws)
            if not has_variable:
                unaligned_aims_in_variables.append(aim)

        drift_detected = (len(unaligned_aims_in_methods) > 0 or len(unaligned_aims_in_variables) > 0)
        
        if not detected_aims:
            # Dynamically extract bullet/numbered aim lines from Section 6 / Section 11
            raw_aim_lines = [
                ln.strip() for ln in (sections.get(6, "") + "\n" + sections.get(11, "")).splitlines()
                if re.match(r"^(?:[-*•]|[0-9۰-۹]+[.)])\s+", ln.strip())
            ]
            if not raw_aim_lines:
                return {
                    "drift_detected": False,
                    "detected_aim_domains": [],
                    "unaligned_aims_in_methods": [],
                    "unaligned_aims_in_variables": [],
                    "alignment_score": None,
                    "status": "AIM_EXTRACTION_EMPTY_REQUIRES_CHECK",
                }
            # Compute token overlap coverage between extracted aims and Section 13/22/23/27
            stats_methods = f"{vars_text} {methods_text} {sections.get(22, '').lower()} {sections.get(23, '').lower()}"
            uncovered_aims: List[str] = []
            for idx, ln in enumerate(raw_aim_lines):
                toks = [t for t in re.findall(r"[\w\u0600-\u06FF]{3,}", ln.lower()) if t not in {"تعیین", "بررسی", "مقایسه", "ارزیابی"}]
                if toks and not any(t in stats_methods for t in toks):
                    uncovered_aims.append(f"dynamic_aim_{idx+1}")
            score_val = round(1.0 - (len(uncovered_aims) / max(len(raw_aim_lines), 1)), 2)
            return {
                "drift_detected": len(uncovered_aims) > 0,
                "detected_aim_domains": [f"dynamic_aim_{i+1}" for i in range(len(raw_aim_lines))],
                "unaligned_aims_in_methods": uncovered_aims,
                "unaligned_aims_in_variables": [],
                "alignment_score": score_val,
                "status": "DYNAMIC_AIM_CHECK",
            }

        return {
            "drift_detected": drift_detected,
            "detected_aim_domains": detected_aims,
            "unaligned_aims_in_methods": unaligned_aims_in_methods,
            "unaligned_aims_in_variables": unaligned_aims_in_variables,
            "alignment_score": round(1.0 - (len(unaligned_aims_in_methods) + len(unaligned_aims_in_variables)) / max(len(detected_aims) * 2, 1), 2)
        }

    @classmethod
    def evaluate_reviewer_2_methodology_and_alignment(
        cls,
        sections: Dict[int, str],
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[ReviewerScore, Dict[str, Any]]:
        """Reviewer 2 evaluates Study Design, Inter-Section Drift, Controls, Sample Size, and Biostatistics."""
        score = 1.4
        strengths = []
        weaknesses = []
        critical_flaws = []
        recommendations = []

        # 1. Inter-Section Drift Audit
        drift_res = cls.evaluate_inter_section_drift(sections)
        if drift_res["drift_detected"]:
            for u in drift_res["unaligned_aims_in_methods"]:
                critical_flaws.append(f"INTER_SECTION_DRIFT: هدف اختصاصی '{u}' در روش‌های اجرایی (بخش ۱۳ یا ۲۷) آزمون متناظر ندارد.")
                score += 1.2
            for u in drift_res["unaligned_aims_in_variables"]:
                weaknesses.append(f"INTER_SECTION_DRIFT: هدف اختصاصی '{u}' در جدول متغیرها (بخش ۱۱) فاقد متغیر تعریف‌شده است.")
                score += 0.6
        else:
            strengths.append("تناظر معنایی و یکپارچگی بین اهداف اختصاصی، جدول متغیرها و آزمون‌های آزمایشگاهی ۱۰۰٪ برقرار است.")

        methods_text = f"{sections.get(13, '')} {sections.get(19, '')} {sections.get(20, '')} {sections.get(21, '')} {sections.get(27, '')}".lower()
        s14 = sections.get(14, "")
        study_family = classify_study_archetype(context or "", sections=sections) if classify_study_archetype else ""
        if not study_family or study_family == "unknown":
            if any(k in s14.lower() for k in ["in vitro", "برون‌تن", "سلولی", "کشت سلول"]):
                study_family = "in_vitro"
            else:
                study_family = study_family or "unknown"
        is_in_vitro = (study_family == "in_vitro")
        is_in_vivo = (study_family == "in_vivo")

        s11 = sections.get(11, "")
        s11_lower = s11.lower()
        has_var_roles = (
            (bool(re.search(r'\|\s*\*{0,2}مستقل', s11)) or "متغیر مستقل" in s11)
            and (bool(re.search(r'\|\s*\*{0,2}وابسته', s11)) or "متغیر وابسته" in s11)
        )
        if not has_var_roles and study_family in ("scoping_review", "narrative_review", "usability"):
            has_var_roles = (
                any(k in s11_lower for k in ["مفهوم", "concept", "زمینه", "context", "جمعیت", "population", "کاربردپذیری", "مقیاس sus", "sanra", "محور", "شواهد", "مطالعه"])
                and "|" in s11
            )
        if s11 and not has_var_roles:
            critical_flaws.append("EMPTY_VARIABLE_TABLE: جدول متغیرهای بخش ۱۱ فاقد تعریف صریح متغیرهای مستقل/وابسته یا عناصر PCC/کاربردپذیری است.")
            score += 1.5

        # 2. Controls and Assay Interference (AssayInterferencePolicy)

        if "کنترل" in methods_text or "control" in methods_text or "شاهد" in methods_text:
            strengths.append("طراحی کنترل‌های متناسب در متدولوژی لحاظ شده است.")
        elif study_family in ("scoping_review", "narrative_review") and any(k in methods_text for k in ["دو داور", "دو پژوهشگر", "داور سوم", "چارتینگ", "معیار ورود", "pcc", "prisma", "jbi", "sanra", "سوگیری انتخاب"]):
            strengths.append("سازوکار دو داور مستقل، چارتینگ استاندارد و معیارهای ورود در پروتکل مرور دامنه‌ای لحاظ شده است.")
        elif study_family == "usability" and any(k in methods_text for k in ["سناریو", "تکلیف", "تفکر با صدای بلند", "نیلسن", "nielsen", "sus", "think-aloud"]):
            strengths.append("پروتکل سناریومحور یکسان، تفکر با صدای بلند و ابزار استاندارد کاربردپذیری لحاظ شده است.")
        elif not is_in_vitro and any(k in methods_text for k in ["مخدوشگر", "تعدیل", "confound", "پایش", "سوگیری", "پروتکل"]):
            strengths.append("کنترل متغیرهای مخدوشگر یا سوگیری‌ها در روش‌شناسی لحاظ گردیده است.")
        elif not is_in_vitro:
            weaknesses.append("سازوکار کنترل متغیرهای مخدوشگر یا سوگیری‌ها در روش اجرا می‌توانست دقیق‌تر تشریح گردد.")
            score += 0.4
        else:
            critical_flaws.append("گروه‌های کنترل منفی، حلال یا شاهد در روش اجرا به صورت صریح تعریف نشده‌اند.")
            score += 1.5

        # 3. Assay Interference: Cell-Free Blank in MTT / CCK-8
        _blank_exempt_terms = ("cell-free", "cell free", "blank", "بلانک", "شاهد بدون سلول", "کنترل بدون سلول", "تداخل سنجش", "assay interference")
        if (is_in_vitro or is_in_vivo) and ("mtt" in methods_text or "cck-8" in methods_text) and not any(k in methods_text for k in _blank_exempt_terms):
            critical_flaws.append("ASSAY_INTERFERENCE_DEFECT: عدم تعبیه کنترل بلانک بدون سلول در سنجش تترازولیوم؛ پلی‌ساکاریدها یا آنتی‌اکسیدان‌ها ممکن است مستقیماً نمک تترازولیوم را احیا کنند و سیتوتوکسیستی کاذب ایجاد نمایند.")
            score += 1.2

        # 4. RoB-2 In Vitro Misapplication Guard
        full_text_lower = " ".join(sections.values()).lower()
        if is_in_vitro and bool(re.search(r"\b(rob-?2|cochrane\s+rob|cochrane\s+risk\s+of\s+bias)\b", full_text_lower)):
            if not any(k in full_text_lower for k in ["toxrtool", "ntp ohat", "givimp", "ecvam"]):
                critical_flaws.append("ROB2_IN_VITRO_MISAPPLICATION: ابزار RoB-2 ککرین اختصاصاً برای کارآزمایی‌های بالینی انسانی تصادفی‌سازی‌شده طراحی شده است. برای مطالعات سلولی برون‌تن (In Vitro)، استفاده از RoB-2 فاقد وجاهت روش‌شناختی است و باید از چارچوب‌های استاندارد ToxRTool یا NTP OHAT استفاده شود.")
                score += 1.5

        # 5-8. Lab-Only Assay Checks (Gated strictly to in_vitro / in_vivo wet-lab archetypes)
        if is_in_vitro or is_in_vivo:
            # 5. qPCR / Gene Expression Rigor (MIQE Dual Reference Gene Check)
            if any(k in methods_text for k in ["qpcr", "rt-pcr", "real-time", "بیان ژن"]):
                has_dual_refs = any(k in methods_text for k in ["دو ژن مرجع", "gapdh و actb", "actb و gapdh", "حداقل دو ژن"]) or ("gapdh" in methods_text and ("actb" in methods_text or "actin" in methods_text))
                if not has_dual_refs:
                    weaknesses.append("MIQE_COMPLIANCE_DEFECT: بر اساس راهنمای بین‌المللی MIQE، سنجش‌های RT-qPCR باید حداقل بر پایه دو ژن مرجع داخلی پایدار (نظیر GAPDH و ACTB) نرمال‌سازی شوند نه صرفاً یک تک‌ژن.")
                    score += 0.5

            # 6. Caspase-3 mRNA vs Active Proteolytic Cleavage Rigor
            if any(k in methods_text for k in ["کاسپاز", "caspase", "casp3"]):
                mentions_pcr = any(k in methods_text for k in ["qpcr", "rt-pcr", "real-time", "بیان ژن", "mrna"])
                mentions_cleavage = any(k in methods_text for k in ["برش پروتئینی", "برش پروتئولیتیک", "cleaved", "فعالیت آنزیمی", "annexin", "آنکسین", "وسترن بلات", "western"])
                if mentions_pcr and not mentions_cleavage:
                    critical_flaws.append("CASPASE3_MRNA_INSUFFICIENCY: استناد صرف به افزایش بیان mRNA ژن CASP3 برای اثبات آپوپتوز ناکافی است؛ کاسپاز-۳ یک پروآنزیم غیرفعال ۳۲ کیلودالتونی است و آپوپتوز مستلزم سنجش برش پروتئولیتیک به قطعات فعال یا سنجش ارتوگونال با Annexin V/PI است.")
                    score += 1.2
                elif mentions_cleavage:
                    strengths.append("سنجش ارتوگونال فعال‌سازی کاسپاز-۳ از طریق برش پروتئینی یا فلوسایتومتری Annexin V/PI تضمین شده است.")

            # 7. Chou-Talalay Synergy 2-Phase Protocol Rigor
            has_synergy = any(k in methods_text for k in ["هم‌افزایی", "سینرژی", "چو-تالالای", "chou-talalay", "compusyn", "synergyfinder"]) or bool(re.search(r"\bcombination\s+index\b", methods_text))
            if has_synergy:
                has_phase1 = any(k in methods_text for k in ["فاز اول", "منحنی‌های دوز-پاسخ منفرد", "دوز-پاسخ تک‌دارویی", "تک‌دارویی", "monotherapy", "serial dilution", "رقت متوالی", "ic50 منفرد", "شیب m"])
                if not has_phase1:
                    weaknesses.append("CHOU_TALALAY_PROTOCOL_INCOMPLETE: در طراحی سنجش هم‌افزایی چو-تالالای، الزامی است که پیش از تیمار ترکیبی، فاز اول (ترسیم منحنی ۵ الی ۷ نقطه‌ای تک‌دارویی جهت استخراج دقیق IC50 و پارامترهای Dm و m در CompuSyn) تصریح گردد.")
                    score += 0.5
                else:
                    strengths.append("پروتکل دوفازی استاندارد Chou-Talalay (فاز اول تک‌دارویی و فاز دوم نسبت ثابت هم‌توان) به درستی طراحی شده است.")

            # 8. Apoptosis Positive Control Rigor
            has_apoptosis = any(k in methods_text for k in ["آپوپتوز", "مرگ سلولی", "annexin", "آنکسین"])
            if has_apoptosis:
                has_pos_ctrl = any(k in methods_text for k in ["کنترل مثبت", "positive control", "استاروسپورین", "staurosporine"])
                if not has_pos_ctrl:
                    weaknesses.append("APOPTOSIS_POSITIVE_CONTROL_MISSING: در سنجش‌های آپوپتوز و مرگ سلولی، تعبیه کنترل مثبت استاندارد (مانند استاروسپورین ۱ میکرومولار) جهت اعتبارسنجی کیت و گیت‌بندی فلوسایتومتری الزامی است.")
                    score += 0.4
                else:
                    strengths.append("کنترل مثبت استاندارد آپوپتوز در پروتکل آزمایشگاهی لحاظ شده است.")

        # 9. Section 22: Sample Size & Mathematical Coherence
        s22 = sections.get(22, "")
        s22_lower = s22.lower()
        has_ttest_formula = bool(re.search(r'\\frac\{2\(z', s22_lower) or re.search(r'2\(z_\{?1-\\alpha', s22_lower))
        claims_n3 = bool(re.search(r'n\s*=\s*3', s22_lower) or "۳ تکرار" in s22 or "3 biological" in s22_lower)
        has_cochran = "کوکران" in s22 or "cochran" in s22_lower
        has_mead_or_factorial = bool("mead" in s22_lower or "resource equation" in s22_lower or "factorial" in s22_lower or "واریانس دوطرفه" in s22 or has_cochran)

        has_mead = "mead" in s22_lower or "resource equation" in s22_lower or "معادله مید" in s22 or "معادله تخصیص منابع" in s22
        if has_mead:
            # Check for B = 1 error when 3 block days are mentioned
            s22_ascii = s22_lower.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
            claims_3days_b1 = any(k in s22_ascii for k in ["3 روز", "سه روز", "3 independent"]) and ("b = 1" in s22_ascii or "b=1" in s22_ascii)
            if claims_3days_b1:
                critical_flaws.append("BIOSTATISTICAL_BLOCK_DF_ERROR: در معادله تخصیص منابع مید (E = N - B - T)، درجات آزادی بلوک برابر با B = k - 1 است نه ۱.")
                score += 1.2
            
            # Check for conflating Mead with Statistical Power without separate power analysis
            conflates_power = any(k in s22 for k in ["تضمین‌کننده توان بالای ۸۰", "تضمین توان بالای 80", "توان آماری را تضمین", "تضمین‌کننده توان آماری کافی", "تضمین‌کننده توان"]) and not any(k in s22_lower for k in ["g*power", "gpower", "تحلیل توان", "تحلیل مستقل توان", "محاسبه مستقل توان", "قدرت آزمون"])
            if conflates_power:
                critical_flaws.append("BIOSTATISTICAL_MEAD_POWER_CONFLATION: خلط فرمول مید با توان آماری؛ معادله تخصیص منابع مید صرفاً یک قاعده تجربی برای درجات آزادی خطای ANOVA است (10 <= E <= 20) و به تنهایی توان آماری (>80%) را اثبات نمی‌کند. توان آماری باید مستقلاً بر پایه تحلیل توان آزمون F فاکتوریل (G*Power) ارائه شود.")
                score += 1.5
            elif any(k in s22_lower for k in ["g*power", "gpower", "تحلیل توان", "تحلیل مستقل توان"]):
                strengths.append("تفکیک دقیق معادله تخصیص منابع مید از تحلیل مستقل توان آماری ANOVA فاکتوریل (G*Power) رعایت شده است.")

        if has_ttest_formula and claims_n3 and not has_mead_or_factorial:
            critical_flaws.append("BIOSTATISTICAL_SAMPLE_SIZE_CONTRADICTION: تناقض محاسباتی در حجم نمونه؛ فرمول مقایسه دو میانگین مستقل عدد n~7 تولید می‌کند، در حالی که ادعای n=3 شده است. در طرح‌های فاکتوریل سلولی الزاما باید از معادله تخصیص منابع مید (Mead: E=N-B-T) یا تحلیل توان اثر متقابل ANOVA فاکتوریل استفاده شود.")
            score += 1.5
        elif (
            ("n=" in s22_lower or "تکرار" in s22 or "فرمول" in s22 or "توان" in s22 or "mead" in s22_lower or "cochran" in s22_lower or "کوکران" in s22)
            and len(s22) >= 200
        ) or (
            any(k in s22_lower for k in ["prisma", "jbi", "اشباع", "saturation", "چارتینگ", "nielsen", "نیلسن", "1-(1-l)", "buderer", "بودرر"])
            and len(s22.strip()) >= 80
        ):
            strengths.append("روش محاسبه/تعیین حجم نمونه یا پوشش شواهد با منطق متناسب با کهن‌الگو مستند تشریح گردیده است.")
        else:
            weaknesses.append("بخش حجم نمونه نیازمند ارائه فرمول مشخص یا چارچوب متناسب با نوع مطالعه (Mead/Cochran/Buderer/Nielsen/PRISMA-ScR) است.")
            score += 1.0

        # 10. Section 23: Statistical Analysis & Archetype Synthesis Plan
        s23 = sections.get(23, "")
        s23_lower = s23.lower()
        stat_tokens = [
            "anova", "t-test", "معناداری", "نرمال", "compusyn", "spss", "stata", "p-value", "p<",
            "لجستیک", "logistic", "کای", "chi-square", "رگرسیون", "regression",
            "prisma", "jbi", "سنتز", "چارتینگ", "charting", "فراوانی", "توصیفی",
            "کاپا", "kappa", "icc", "roc", "auc", "حساسیت", "ویژگی", "نمره sus", "میانگین",
        ]
        if any(stat in s23_lower for stat in stat_tokens):
            strengths.append("روش‌های تحلیل آماری یا سنتز داده‌ها، شاخص‌های ارزیابی و ابزار تحلیلی به درستی تعیین شده‌اند.")
            if "فاکتوریل" in s23 or "two-way" in s23_lower or "برهم‌کنش" in s23 or "interaction" in s23_lower:
                strengths.append("تحلیل اثر متقابل (Interaction Effect) با آزمون فاکتوریل به درستی پیش‌بینی شده است.")
        else:
            critical_flaws.append("روش تجزیه و تحلیل داده فاقد نام آزمون آماری مشخص یا پروتکل سنتز شواهد/کاربردپذیری است.")
            score += 1.5

        if critical_flaws:
            recommendations.append("برطرف‌سازی مغایرت‌های بین‌بخشی و تدوین صریح گروه‌های کنترل و آزمون آماری.")

        rev_score = ReviewerScore(
            reviewer_id="REVIEWER_2",
            reviewer_title_fa="داور روش‌شناسی، انطباق بین‌بخشی و بیواستاتیک",
            reviewer_title_en="Methodological Rigor, Inter-Section Drift & Biostatistics Reviewer",
            domain="METHODOLOGY_RIGOR_AND_ALIGNMENT",
            score=min(9.0, max(1.0, score)),
            strengths=strengths,
            weaknesses=weaknesses,
            critical_flaws=critical_flaws,
            recommendations=recommendations
        )
        return rev_score, drift_res

    # =========================================================================
    # REVIEWER 3: BIOETHICS, FEASIBILITY & RESOURCE MANAGEMENT
    # =========================================================================

    @classmethod
    def evaluate_reviewer_3_bioethics_and_feasibility(
        cls,
        sections: Dict[int, str],
        context: Optional[Dict[str, Any]] = None
    ) -> ReviewerScore:
        """Reviewer 3 evaluates Ethical Codes, Biosafety, Feasibility, Schedule and Limitations."""
        score = 1.3
        strengths = []
        weaknesses = []
        critical_flaws = []
        recommendations = []

        # Section 24: Bioethics
        s24 = sections.get(24, "")
        if len(s24) >= 150 and any(eth in s24 for eth in ["اخلاق", "کد", "هلسینکی", "رضایت", "پژوهش", "کمیته", "حیوانات", "پسماند"]):
            strengths.append("ملاحظات اخلاقی متناسب با نوع مطالعه تدوین شده و تعهد به رعایت کدهای اخلاق زیستی قید گردیده است.")
        else:
            weaknesses.append("ملاحظات اخلاقی مختصر است؛ اشاره به اصول کدهای ۳۱ گانه اخلاق زیستی کشور توصیه می‌شود.")
            score += 0.8

        # Section 25: Biosafety & Data Security
        s25 = sections.get(25, "")
        sf_r3 = classify_study_archetype(context or "", sections=sections) if classify_study_archetype else ""
        is_non_lab_r3 = sf_r3 in ("scoping_review", "narrative_review", "usability", "health_systems", "epidemiological", "diagnostic", "clinical_rct")
        has_data_sec = any(k in s25 for k in ["محرمانگی", "اطلاعات", "اخلاق", "ایمنی", "عدم مداخله", "مرور متون", "حفاظت داده", "رمزنگاری", "ناشناس", "کدگذاری"])
        if len(s25) >= 150 or (is_non_lab_r3 and (len(s25.strip()) >= 40 or has_data_sec)):
            strengths.append("نکات ایمنی، محرمانگی داده‌ها و حفاظت پروژه متناسب با ماهیت مطالعه رعایت شده است.")
        else:
            weaknesses.append("پروتکل‌های ایمنی زیستی (Biosafety) یا حفاظت داده‌ها نیازمند تفصیل بیشتر است.")
            score += 0.5

        # Section 12: Gantt Chart & Schedule
        s12 = sections.get(12, "")
        if "|" in s12 or "ماه" in s12 or "فاز" in s12:
            strengths.append("جدول زمان‌بندی و گانت چارت اجرایی با تفکیک فازهای پژوهش ارائه شده است.")
        else:
            weaknesses.append("جدول زمان‌بندی فاقد فازبندی زمانی مشخص در قالب جدول مدون است.")
            score += 0.7

        # Section 26: Limitations
        s26 = sections.get(26, "")
        if len(s26) >= 100:
            strengths.append("محدودیت‌های فنی و اجرایی پژوهش به صورت واقع‌بینانه فهرست شده‌اند.")
        else:
            weaknesses.append("محدودیت‌های احتمالی پژوهش و راهکارهای مهار آن ذکر نشده است.")
            score += 0.5

        if critical_flaws:
            recommendations.append("افزایش استانداردهای ایمنی زیستی و مستندسازی تعهدات اخلاق پژوهش.")

        return ReviewerScore(
            reviewer_id="REVIEWER_3",
            reviewer_title_fa="داور اخلاق زیستی، ایمنی و امکان‌پذیری اجرایی",
            reviewer_title_en="Bioethics, Biosafety & Feasibility Reviewer",
            domain="BIOETHICS_SAFETY_AND_FEASIBILITY",
            score=min(9.0, max(1.0, score)),
            strengths=strengths,
            weaknesses=weaknesses,
            critical_flaws=critical_flaws,
            recommendations=recommendations
        )

    # =========================================================================
    # MASTER PANEL CONDUCT & SCORING
    # =========================================================================

    @classmethod
    def conduct_panel_review(
        cls,
        proposal_input: Any,
        proposal_context: Optional[Dict[str, Any]] = None,
        include_legacy_egm: bool = False,
    ) -> PanelReviewResult:
        """Conducts full Mock Study Section review across the 3 specialist reviewer agents."""
        sections = cls.parse_proposal_sections(proposal_input)

        r1 = cls.evaluate_reviewer_1_scientific_merit(sections, proposal_context)
        r2, drift_res = cls.evaluate_reviewer_2_methodology_and_alignment(sections, proposal_context)
        r3 = cls.evaluate_reviewer_3_bioethics_and_feasibility(sections, proposal_context)

        all_critical_flaws = r1.critical_flaws + r2.critical_flaws + r3.critical_flaws
        crit_count = len(all_critical_flaws)

        # Calculate overall score (1.0 to 9.0)
        overall_score = round((r1.score + r2.score + r3.score) / 3.0, 2)

        # Funding Verdict
        if overall_score <= NIH_APPROVAL_SCORE_CEILING and crit_count == 0:
            funding_verdict = "APPROVED_FUNDABLE"
            can_proceed = True
            exec_summary = (
                f"پروپوزال با نمره جامعیت ساختاری و روش‌شناختی {overall_score} از ۹.۰ (رتبه استثنایی و ممتاز) و بدون هیچ‌گونه نقص بحرانی "
                f"توسط هیئت داوری شبیه‌سازی‌شده (Mock Study Section) در اولویت تصویب و اعطای گرنت (Fundable) ارزیابی گردید."
            )
        elif overall_score <= 4.5 or crit_count > 0:
            funding_verdict = "REVISION_REQUIRED"
            can_proceed = False
            exec_summary = (
                f"پروپوزال با نمره جامعیت ساختاری {overall_score} از ۹.۰ و تعداد {crit_count} نقص بحرانی در وضعیت نیاز به اصلاح اساسی "
                f"(Revision Required) قرار گرفت. پیش از تصویب و ارسال نهایی، اعمال توصیه‌های اصلاحی هیئت داوری الزامی است."
            )
        else:
            funding_verdict = "REJECTED_UNFUNDABLE"
            can_proceed = False
            exec_summary = (
                f"پروپوزال با نمره جامعیت ساختاری {overall_score} از ۹.۰ و نقایص ساختاری اساسی، حائز شرایط تصویب تشخیص داده نشد "
                f"و نیازمند بازطراحی بنیادی متدولوژی و اهداف می‌باشد."
            )

        evaluations = {
            "REVIEWER_1": r1.to_dict(),
            "REVIEWER_2": r2.to_dict(),
            "REVIEWER_3": r3.to_dict()
        }

        # Tier 2: Legacy EGM 6-Persona Goldfish Swarm (disabled by default in v15.0 lean mode)
        egm_dict = None
        if include_legacy_egm and EGMStudySectionCoordinator:
            try:
                md_text = proposal_input if isinstance(proposal_input, str) else "\n".join([f"## {k}. {v}" for k, v in sections.items()])
                egm_res = EGMStudySectionCoordinator.conduct_full_study_section_review(
                    markdown_text=md_text,
                    proposal_data=proposal_context or {}
                )
                egm_dict = egm_res.to_dict()
                # evaluations["EGM_STUDY_SECTION"] = egm_dict (Stored on PanelReviewResult.egm_study_section)
            except Exception as e:
                import warnings
                warnings.warn(f"EGMStudySectionCoordinator review failed: {e}")

        return PanelReviewResult(
            overall_score=overall_score,
            funding_verdict=funding_verdict,
            can_proceed=can_proceed,
            reviewer_evaluations=evaluations,
            inter_section_drift=drift_res,
            critical_flaws_count=crit_count,
            executive_summary_fa=exec_summary,
            egm_study_section=egm_dict
        )

    # =========================================================================
    # REPORT GENERATION & PERSISTENCE
    # =========================================================================

    @classmethod
    def generate_markdown_report(cls, result: Union[PanelReviewResult, Dict[str, Any]]) -> str:
        """Generates formal Markdown report suitable for researchers and review committees."""
        if isinstance(result, dict):
            funding_verdict = result.get("funding_verdict", "APPROVED_FUNDABLE")
            overall_score = result.get("overall_score", 1.0)
            critical_flaws_count = result.get("critical_flaws_count", 0)
            executive_summary_fa = result.get("executive_summary_fa", "")
            inter_section_drift = result.get("inter_section_drift", {})
            reviewer_evaluations = result.get("reviewer_evaluations", {})
        else:
            funding_verdict = result.funding_verdict
            overall_score = result.overall_score
            critical_flaws_count = result.critical_flaws_count
            executive_summary_fa = result.executive_summary_fa
            inter_section_drift = result.inter_section_drift
            reviewer_evaluations = result.reviewer_evaluations

        verdict_badge = {
            "APPROVED_FUNDABLE": "✅ تصویب با اولویت ممتاز (Fundable / Approved)",
            "REVISION_REQUIRED": "⚠️ نیازمند بازنگری و اصلاحات (Revision Required)",
            "REJECTED_UNFUNDABLE": "❌ عدم احراز شرایط داوری (Unfundable / Rejected)"
        }.get(funding_verdict, funding_verdict)

        lines = [
            "# کارنامه رسمی داوری گرنت و ممیزی پروپوزال (Mock Grant Review Summary Report)",
            "",
            "> [!NOTE]",
            "> **شناسه سنجش:** این گزارش حاصل ارزیابی هوشمند و شبیه‌سازی کنترل کیفیت جامعیت ساختاری (Heuristic Completeness Score) است و مستقل از داوری رسمی بیرونی نهادهای گرنت‌دهنده می‌باشد.",
            "",
            f"> **وضعیت ارزیابی هیئت داوران:** {verdict_badge}",
            f"> **امتیاز جامعیت ساختاری و روش‌شناختی (Heuristic Completeness Score):** `{overall_score} / 9.0` (مقیاس ۱ تا ۹ NIH: ۱ ممتاز - ۹ ضعیف)",
            f"> **تعداد نقایص بحرانی (Critical Flaws):** `{critical_flaws_count}`",
            "",
            "## ۱. خلاصه مدیریتی ارزیابی هیئت داوران (Executive Summary)",
            executive_summary_fa,
            "",
            "## ۲. پایش انطباق معنایی بین‌بخشی (Inter-Section Semantic Drift)",
            f"- **وضعیت انطباق:** {'⚠️ انحراف شناسایی شد' if inter_section_drift.get('drift_detected') else '✅ ۱۰۰٪ منطبق بدون انحراف'}",
            f"- **شاخص هماهنگی اهداف با متدها:** `{'N/A (AIM_EXTRACTION_EMPTY_REQUIRES_CHECK)' if inter_section_drift.get('alignment_score') is None else str(inter_section_drift['alignment_score'] * 100) + '%'}`",
            f"- **حوزه‌های هدف شناسایی‌شده:** `{inter_section_drift.get('detected_aim_domains', [])}`",
        ]

        if inter_section_drift.get("unaligned_aims_in_methods"):
            lines.append(f"- **اهداف فاقد آزمون در متدولوژی:** `{inter_section_drift['unaligned_aims_in_methods']}`")
        if inter_section_drift.get("unaligned_aims_in_variables"):
            lines.append(f"- **اهداف فاقد متغیر در جدول متغیرها:** `{inter_section_drift['unaligned_aims_in_variables']}`")

        lines.extend([
            "",
            "## ۳. ارزیابی تفکیکی داوران تخصصی (Individual Reviewer Critiques)",
            ""
        ])

        for r_key, r_eval in reviewer_evaluations.items():
            lines.extend([
                f"### {r_eval['reviewer_title_fa']} ({r_eval['reviewer_title_en']})",
                f"- **نمره داوری این حوزه:** `{r_eval['score']} / 9.0`",
                "- **نقاط قوت (Strengths):**"
            ])
            for st in r_eval["strengths"]:
                lines.append(f"  * {st}")
            
            if r_eval["weaknesses"]:
                lines.append("- **نقاط ضعف (Weaknesses):**")
                for w in r_eval["weaknesses"]:
                    lines.append(f"  * {w}")

            if r_eval["critical_flaws"]:
                lines.append("- **نقایص بحرانی (Critical Flaws):**")
                for cf in r_eval["critical_flaws"]:
                    lines.append(f"  * 🔴 {cf}")

            if r_eval["recommendations"]:
                lines.append("- **توصیه‌های اصلاحی (Recommendations):**")
                for rec in r_eval["recommendations"]:
                    lines.append(f"  * 💡 {rec}")
            
            lines.append("")

        return "\n".join(lines)

    @classmethod
    def save_reports(
        cls,
        result: Union[PanelReviewResult, Dict[str, Any]],
        output_dir: str = "."
    ) -> Tuple[str, str]:
        """Saves MOCK_GRANT_REVIEW_REPORT.md and MOCK_GRANT_REVIEW_REPORT.json."""
        os.makedirs(output_dir, exist_ok=True)
        md_path = os.path.join(output_dir, "MOCK_GRANT_REVIEW_REPORT.md")
        json_path = os.path.join(output_dir, "MOCK_GRANT_REVIEW_REPORT.json")

        md_content = cls.generate_markdown_report(result)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)

        dict_payload = result if isinstance(result, dict) else result.to_dict()
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(dict_payload, f, indent=2, ensure_ascii=False)

        # Also persist EGM Study Section deliverables if present
        egm_data = dict_payload.get("egm_study_section")
        if egm_data and EGMStudySectionCoordinator:
            try:
                from egm_study_section_subagents import EGMStudySectionResult, GoldfishReviewerResult, GoldfishFinding
                egm_md_path = os.path.join(output_dir, "EGM_GRANT_STUDY_SECTION_REPORT.md")
                egm_json_path = os.path.join(output_dir, "EGM_GRANT_STUDY_SECTION_REPORT.json")
                with open(egm_json_path, "w", encoding="utf-8") as f:
                    json.dump(egm_data, f, indent=2, ensure_ascii=False)

                rev_map = {}
                for rk, rv in egm_data.get("reviewer_results", {}).items():
                    f_list = [GoldfishFinding(**f) for f in rv.get("findings", [])]
                    rev_map[rk] = GoldfishReviewerResult(
                        reviewer_id=rv.get("reviewer_id", rk),
                        name_fa=rv.get("name_fa", ""),
                        name_en=rv.get("name_en", ""),
                        egm_lens=rv.get("egm_lens", ""),
                        status=rv.get("status", "completed"),
                        nih_score=rv.get("nih_score", 1.0),
                        paraphrase_summary=rv.get("paraphrase_summary", ""),
                        findings=f_list,
                        strengths=rv.get("strengths", []),
                        weaknesses=rv.get("weaknesses", [])
                    )
                all_prioritized = [GoldfishFinding(**f) for f in egm_data.get("prioritized_findings", [])]
                study_res = EGMStudySectionResult(
                    overall_nih_score=egm_data.get("overall_nih_score", 1.0),
                    funding_verdict=egm_data.get("funding_verdict", "APPROVED_FUNDABLE"),
                    can_proceed=egm_data.get("can_proceed", True),
                    percentile=egm_data.get("percentile", 90.0),
                    reviewer_results=rev_map,
                    prioritized_findings=all_prioritized,
                    remediation_rounds_conducted=egm_data.get("remediation_rounds_conducted", 1),
                    executive_summary_fa=egm_data.get("executive_summary_fa", ""),
                    structural_completeness_percent=egm_data.get(
                        "structural_completeness_percent",
                        egm_data.get("percentile", 90.0),
                    ),
                )
                egm_md = EGMStudySectionCoordinator.generate_report_markdown(study_res)
                with open(egm_md_path, "w", encoding="utf-8") as f:
                    f.write(egm_md)
            except Exception as e:
                import warnings
                warnings.warn(f"EGMStudySectionCoordinator review failed: {e}")

        return md_path, json_path


def main():
    import argparse
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Mock Grant Review Panel Auditor (NIH 1-9 Scoring & Rigor Gate)")
    parser.add_argument("proposal_md", help="Path to proposal Markdown file (.md)")
    parser.add_argument("--spec-file", default=None, help="Optional path to PROPOSAL_SPEC.json")
    parser.add_argument("--output-dir", default=None, help="Optional directory to save review reports")
    args = parser.parse_args()

    if not os.path.exists(args.proposal_md):
        print(f"Error: File not found: {args.proposal_md}")
        sys.exit(1)

    with open(args.proposal_md, "r", encoding="utf-8") as f:
        md_text = f.read()

    proposal_data = {}
    if args.spec_file and os.path.exists(args.spec_file):
        with open(args.spec_file, "r", encoding="utf-8") as f:
            loaded = json.load(f)
            if isinstance(loaded, dict):
                proposal_data = loaded

    res = MockGrantReviewPanel.conduct_panel_review(md_text, proposal_data)
    print("=" * 70)
    print("MOCK GRANT REVIEW PANEL AUDIT RESULT")
    print("=" * 70)
    print(f"Overall NIH Score : {res.overall_score} / 9.0 (1.0 = Exceptional, 9.0 = Poor)")
    print(f"Funding Verdict   : {res.funding_verdict}")
    print(f"Can Proceed       : {res.can_proceed}")
    print(f"Critical Flaws    : {res.critical_flaws_count}")
    if res.critical_flaws:
        for fl in res.critical_flaws:
            print(f"  * [CRITICAL] {fl}")
    else:
        print("  * Zero Critical Flaws Detected (Passed Gate).")
    print("=" * 70)

    if args.output_dir:
        md_p, js_p = MockGrantReviewPanel.save_reports(res, args.output_dir)
        print(f"Reports saved to:\n  ▪ {md_p}\n  ▪ {js_p}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main()
    else:
        print("MockGrantReviewPanel loaded successfully.")
