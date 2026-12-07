#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
methodology_research_subagent.py - Dedicated Scientific Methodology & Cohesive Protocol Engine
Proposal-Nevisi Engine v14.0 (Layer 2: Structural & Methodological Integrity)

Solves the "Frankenstein / Chimera Methodology" problem:
Prevents stitching incompatible protocol fragments from disparate papers by deriving
a cohesive, mutually compatible, gold-standard experimental design aligned with:
1. OECD Guidance Document on Good Cell Culture Practice (GCCP) / ARRIVE 2.0.
2. MIQE Guidelines for RT-qPCR (Bustin et al., 2009) enforcing dual validated reference genes.
3. Chou-Talalay Combination Index Theory (Chou, 2006) with unified tiers.
4. Mead's Resource Equation (Festing, 2006) & Two-Way Factorial ANOVA Power Analysis (Cohen's f).
5. Assay Interference Mitigation: Cell-Free Blank & Differential Wavelength spectrophotometry.

100% General-Purpose & Domain-Agnostic.
"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

from verify_biostatistics import (
    SampleSizeCalculator,
    compute_mead_error_df,
    compute_anova_power_and_n,
    compute_buderer_sample_size,
    compute_health_systems_sample_size,
    resolve_cell_line_medium,
)


@dataclass
class CohesiveProtocolResult:
    archetype: str
    target_model_specs: Dict[str, Any]
    culture_conditions: Dict[str, Any]
    exposure_regimen: Dict[str, Any]
    assays_and_controls: Dict[str, Any]
    gene_expression_miqe: Dict[str, Any]
    sample_size_biostatistics: Dict[str, Any]
    combination_index_rules: Dict[str, Any]
    formatted_sections_fa: Dict[int, str]
    coherence_score: float = 1.0
    detected_inconsistencies: List[str] = field(default_factory=list)
    missing_protocol_inputs: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "archetype": self.archetype,
            "target_model_specs": self.target_model_specs,
            "culture_conditions": self.culture_conditions,
            "exposure_regimen": self.exposure_regimen,
            "assays_and_controls": self.assays_and_controls,
            "gene_expression_miqe": self.gene_expression_miqe,
            "sample_size_biostatistics": self.sample_size_biostatistics,
            "combination_index_rules": self.combination_index_rules,
            "coherence_score": self.coherence_score,
            "detected_inconsistencies": self.detected_inconsistencies,
            "missing_protocol_inputs": self.missing_protocol_inputs,
            "formatted_sections_fa": self.formatted_sections_fa
        }


class MethodologyResearchSubagent:
    """Specialized cognitive agent for designing internally coherent biomedical protocols."""

    @classmethod
    def identify_study_archetype(cls, topic: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Determines the biological and methodological archetype via canonical core_policies classifier."""
        from core_policies import classify_study_archetype

        _MAP = {
            "scoping_review": "SCOPING_REVIEW_AND_EVIDENCE_SYNTHESIS",
            "narrative_review": "NARRATIVE_REVIEW_SANRA",
            "usability": "USABILITY_AND_DIGITAL_HEALTH",
            "health_systems": "HEALTH_SYSTEMS_AND_HEALTH_POLICY",
            "diagnostic": "DIAGNOSTIC_ACCURACY_AND_BIOMARKER",
            "epidemiological": "EPIDEMIOLOGICAL_OBSERVATIONAL",
            "clinical_rct": "CLINICAL_TRIAL_OR_COHORT",
            "in_vivo": "IN_VIVO_ANIMAL_MODEL",
            "in_vitro": "IN_VITRO_CELLULAR_COMBINATION",
        }

        if isinstance(context, dict):
            mapped = classify_study_archetype(context)
            if mapped != "unknown":
                return _MAP[mapped]
            combined_probe = f"{topic} {context.get('topic', '')} {context.get('title', '')}"
        else:
            combined_probe = f"{topic} {context or ''}"

        mapped = classify_study_archetype(combined_probe)
        if mapped != "unknown":
            return _MAP[mapped]

        return "UNKNOWN_STUDY_ARCHETYPE"

    @classmethod
    def _resolve_sub_archetype(cls, archetype: str, topic: str, context: Optional[Dict[str, Any]] = None) -> str:
        ctx = context if isinstance(context, dict) else {}
        explicit = str(ctx.get("sub_archetype") or "").strip().lower()
        t_lower = f"{topic} {ctx.get('title', '')} {ctx.get('study_design', '')}".lower()

        if archetype == "HEALTH_SYSTEMS_AND_HEALTH_POLICY":
            if explicit in ("financial_protection_che", "service_delivery", "policy_evaluation"):
                return explicit
            if any(k in t_lower for k in ("che", "oop", "کمرشکن", "کاکوانی", "kakwani", "پرداخت از جیب", "catastrophic")):
                return "financial_protection_che"
            if any(k in t_lower for k in ("اورژانس", "کیفیت خدمات", "رضایت", "ارائه خدمت", "service delivery")):
                return "service_delivery"
            return "policy_evaluation"

        if archetype == "EPIDEMIOLOGICAL_OBSERVATIONAL":
            if explicit in ("cross_sectional", "cohort", "case_control"):
                return explicit
            if any(k in t_lower for k in ("cohort", "کوهورت", "همگروهی", "آینده‌نگر", "آینده نگر")):
                return "cohort"
            if any(k in t_lower for k in ("case-control", "case control", "مورد-شاهدی", "مورد شاهدی")):
                return "case_control"
            return "cross_sectional"

        if archetype in ("CLINICAL_TRIAL_INTERVENTIONAL", "CLINICAL_TRIAL_OR_COHORT"):
            if explicit in ("pharmacological", "surgical", "behavioral_digital"):
                return explicit
            if any(k in t_lower for k in ("جراحی", "لاپاراسکوپی", "surgical", "surgery", "laparoscop")):
                return "surgical"
            if any(k in t_lower for k in ("رفتاری", "شناختی", "مشاوره", "توانبخشی", "دیجیتال", "behavioral", "rehabilitation", "psychotherapy")):
                return "behavioral_digital"
            return "pharmacological"

        if archetype in ("DIAGNOSTIC_ACCURACY_AND_BIOMARKER", "DIAGNOSTIC"):
            if explicit in ("wetlab_biomarker", "imaging_ai", "clinical_scale"):
                return explicit
            if any(k in t_lower for k in ("mri", "ct ", "ecg", "هوش مصنوعی", "یادگیری ماشین", "تصویربرداری", "رادیولوژی", "deep learning", "imaging")):
                return "imaging_ai"
            if any(k in t_lower for k in ("مقیاس", "اسکور", "پرسشنامه", "clinical scale", "score")):
                return "clinical_scale"
            return "wetlab_biomarker"

        return "default"

    @classmethod
    def derive_cohesive_protocol(
        cls,
        topic: str,
        target_model: str = "Standard Biological / Cellular Model",
        interventions: Optional[List[str]] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> CohesiveProtocolResult:
        """Derives a complete, harmonious, non-chimera experimental protocol."""
        archetype = cls.identify_study_archetype(topic, context)
        sub_archetype = cls._resolve_sub_archetype(archetype, topic, context)
        ctx_dict = context if isinstance(context, dict) else {}
        proto_params = ctx_dict.get("protocol_parameters", {}) if isinstance(ctx_dict.get("protocol_parameters"), dict) else {}
        stat_ctx = ctx_dict.get("statistical_parameters", {}) if isinstance(ctx_dict.get("statistical_parameters"), dict) else {}
        missing_protocol_inputs: List[str] = []
        interventions = interventions or ["مداخله اول"]
        agt1 = interventions[0] if len(interventions) >= 1 else "مداخله اول"
        agt2 = interventions[1] if len(interventions) >= 2 else ""
        agents_joined = f"{agt1} و {agt2}" if agt2 else agt1

        # =====================================================================
        # ARCHETYPE 1: HEALTH SYSTEMS, HEALTH ECONOMICS & HEALTH POLICY
        # =====================================================================
        if archetype == "HEALTH_SYSTEMS_AND_HEALTH_POLICY":
            is_che = (sub_archetype == "financial_protection_che")
            panel_desc = proto_params.get("expert_panel_desc") or "پانل متخصصان ذی‌ربط (تعداد و آستانه‌های CVR/CVI نیازمند ثبت در گیت اول)"
            pilot_desc = proto_params.get("pilot_desc") or "مطالعه پایلوت مقدماتی جهت سنجش پایایی (تعداد نمونه پایلوت نیازمند ثبت در گیت اول)"
            if "deff" not in stat_ctx:
                missing_protocol_inputs.append("statistical_parameters.deff")
            if not proto_params.get("expert_panel_desc"):
                missing_protocol_inputs.append("protocol_parameters.expert_panel_desc")
            if not proto_params.get("pilot_desc"):
                missing_protocol_inputs.append("protocol_parameters.pilot_desc")

            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "خانوارها و بیماران مراجعه‌کننده به مراکز درمانی",
                "authentication": (
                    "پرسشنامه استاندارد اعتبارسنجی‌شده سازمان جهانی بهداشت (WHO World Health Survey) و حساب‌های ملی سلامت (NHA)"
                    if is_che
                    else "ابزارهای استاندارد ارزیابی خدمات سلامت و شاخص‌های سیاست‌گذاری (WHO Service Quality / Health Policy Tools)"
                ),
                "sampling_strategy": "نمونه‌گیری تصادفی خوشه‌ای طبقه‌بندی‌شده چندمرحله‌ای (Multi-Stage Stratified Cluster Sampling)",
                "target_population": "خانوارها و بیماران مبتلا و خانواده‌های آنها مراجعه‌کننده به مراکز درمانی تشخیصی و بیمارستان‌های منتخب",
                "governance": "انطباق با موازین اخلاق پژوهش، بیانیه هلسینکی، اخذ رضایت‌آگاهانه کتبی و امانتداری داده‌های محرمانه"
            }
            if is_che:
                exposure_regimen = {
                    "che_thresholds": "سنجش مواجهه با هزینه‌های کمرشکن سلامت (CHE) بر مبنای آستانه‌های بین‌المللی WHO (۱۰٪ کل هزینه‌های خانوار و ۴۰٪ ظرفیت پرداخت خانوار)",
                    "oop_components": "سنجش پرداخت‌های مستقیم از جیب (OOP) شامل هزینه‌های مستقیم درمانی، مستقیم غیردرمانی و غیرمستقیم",
                    "recall_periods": "تعیین بازه یادآوری استاندارد خدمات سرپایی و بستری مطابق دستورالعمل WHO WHS"
                }
            else:
                exposure_regimen = {
                    "service_exposure": f"ارزیابی کیفیت ارائه خدمات، دسترسی و پیامدهای سیاست‌گذاری پیرامون {agt1}",
                    "comparators": "مقایسه سطوح مختلف مراکز درمانی و گروه‌های بهره‌مند از خدمات سلامت",
                    "recall_periods": "ثبت سوابق خدمات دریافتی بر مبنای پرونده‌های سامانه اطلاعات بیمارستانی (HIS)"
                }
            assays_and_controls = {
                "survey_instrument": {
                    "name": "پرسشنامه ساختارمند استاندارد سازمان جهانی بهداشت (WHO WHS & NHA)" if is_che else "پرسشنامه استاندارد ارزیابی کیفیت خدمات و سیاست سلامت",
                    "validity": f"ارزیابی روایی صوری و محتوایی توسط {panel_desc}",
                    "reliability": f"ارزیابی پایایی در {pilot_desc}"
                },
                "bias_mitigation": {
                    "recall_bias_control": "تطبیق داده‌های گزارش‌شده با اسناد و سوابق الکترونیک سامانه اطلاعات بیمارستانی (HIS)",
                    "selection_bias_control": "تخصیص وزن‌های نمونه‌گیری و ممیزی تصادفی پرسشنامه‌ها بر اساس پروتکل مصوب"
                }
            }
            gene_expression_miqe = {
                "guideline": "استانداردهای بین‌المللی حاکمیت داده‌های سلامت و کدگذاری استاندارد (ICD-10 / CPT)",
                "data_entry": "ورود دوگانه داده‌ها (Double Data Entry) جهت حذف خطای انسانی",
                "outlier_handling": "شناسایی و تصحیح داده‌های پرت با روش فاصله‌ای چارکی و سانسور آماری (Winsorization / Trimming)",
                "missing_data": "جایگزینی مقادیر گمشده با روش جایگزینی چندگانه (Multiple Imputation by Chained Equations: MICE)"
            }
            hs_res = compute_health_systems_sample_size(
                prevalence=stat_ctx.get("prevalence", stat_ctx.get("p")),
                precision_d=stat_ctx.get("precision_d", stat_ctx.get("d")),
                deff=float(stat_ctx.get("deff", 1.0)),
                population_size=stat_ctx.get("population_size"),
                num_predictors=stat_ctx.get("num_predictors"),
                event_rate=stat_ctx.get("event_rate"),
                dropout=float(stat_ctx.get("dropout", 0.0)),
            )
            if hs_res["status"] == "COMPUTED":
                n_final_hs = hs_res["final_n"]
                derivation_hs = (
                    f"بخش الف (دقت برآورد نسبت/شیوع): بر اساس فرمول کوکران با لحاظ اثر طرح ($DEFF = {hs_res['deff']}$)، "
                    f"حجم نمونه پایه $n_{{cochran}} = {hs_res['n_cochran_final']}$ به دست آمد. "
                    + (
                        f"بخش ب (مدل‌سازی چندمتغیره رگرسیون لجستیک با معیار EPV): حداقل نمونه مورد نیاز $n_{{multivariable}} = {hs_res['n_multivariable']}$ محاسبه گردید. "
                        if hs_res.get("n_multivariable") is not None
                        else "مدل‌سازی رگرسیون لجستیک چندمتغیره نیازمند تعیین جداگانه تعداد متغیرهای پیش‌بین و نرخ رویداد (EPV) است. "
                    )
                    + f"بر این اساس حجم نمونه نهایی برابر با $N_{{final}} = {n_final_hs}$ خانوار/بیمار تثبیت می‌شود."
                )
                n_hs_label = f"$n = {n_final_hs}$"
            else:
                derivation_hs = (
                    "وضعیت محاسبه حجم نمونه: `SAMPLE_SIZE_REQUIRES_INPUT` — تعیین حجم نمونه مستلزم ثبت شیوع مورد انتظار ($p$)، "
                    "دقت برآورد ($d$) و برای مدل‌های رگرسیون لجستیک چندمتغیره مستلزم تعداد پیش‌بین‌ها و نرخ رویداد (EPV) از گیت اول است."
                )
                n_hs_label = "`SAMPLE_SIZE_REQUIRES_INPUT`"

            sample_size_biostatistics = {
                "replicate_structure": "نمونه‌گیری از خانوارهای مستقل در سطح جامعه و مراکز درمانی در قالب خوشه‌های مستقل با پرهیز از هم‌پوشانی",
                "experimental_unit": "خانوار یا بیمار ثبت‌شده به عنوان ۱ واحد تجربی و آماری مستقل در تحلیل مدلسازی",
                "sample_size_formula_name": "فرمول کوکران (دقت برآورد) و معیار EPV برای رگرسیون چندمتغیره",
                "cochran_equation": r"$$n_0 = \frac{Z_{1-\alpha/2}^2 \cdot p(1-p)}{d^2}, \quad N_{final} = \max(n_{cochran}, n_{EPV})$$",
                "derivation": derivation_hs,
                "computed_result": hs_res,
                "statistical_test": (
                    "آمار توصیفی جامع، آزمون‌های ناپارامتری (من-ویتنی و کروسکال-والیس)، مدل‌های رگرسیون لجستیک چندمتغیره (Multivariable Logistic Regression) جهت تعیین نسبت شانس تعدیل‌شده (AOR)، و شاخص و منحنی تمرکز کاکوانی (Kakwani Concentration Index) در نرم‌افزارهای Stata v17 یا R v4.3"
                    if is_che
                    else "آمار توصیفی جامع، آزمون‌های مقایسه‌ای پارامتری و ناپارامتری و مدل‌های رگرسیون چندمتغیره در نرم‌افزارهای Stata v17 یا R v4.3"
                )
            }
            combination_index_rules = (
                {
                    "software": "نرم‌افزار رسمی Stata v17 / R v4.3 با ماژول اختصاصی DASP / conindex",
                    "che_definition": "CHE: مخارج مستقیم سلامت >= ۴۰٪ ظرفیت پرداخت خانوار (CTP) یا >= ۱۰٪ کل هزینه‌ها",
                    "equity_rule": "شاخص تمرکز منفی (Negative Concentration Index) نشان‌دهنده توزیع نامتناسب بار مالی به زیان اقشار کم‌درآمد است."
                }
                if is_che
                else {"software": "نرم‌افزار رسمی Stata v17 / R v4.3"}
            )
            che_outcome_text = (
                "شیوع هزینه‌های کمرشکن سلامت (CHE)، سهم پرداخت‌های مستقیم از جیب (OOP) و شاخص تمرکز کاکوانی"
                if is_che
                else "شاخص‌های کیفیت خدمات، دسترسی و اثربخشی مداخله/سیاست سلامت"
            )
            formatted_sections = {
                13: (
                    f"طرح حاضر یک پژوهش توصیفی-تحلیلی در حوزه {'اقتصاد سلامت و حفاظت مالی' if is_che else 'نظام سلامت و سیاست‌گذاری'} است "
                    f"که بر روی جامعه آماری {model_specs['model_name']} اجرا می‌شود. "
                    f"پیامدهای اصلی شامل سنجش {che_outcome_text} از طریق مدل‌های رگرسیون چندمتغیره می‌باشد."
                ),
                14: (
                    "مطالعه حاضر یک پژوهش کاربردی مبتنی بر جامعه از نوع توصیفی-تحلیلی و اقتصاد سلامت (Cross-Sectional Health Systems & Health Economics Study) است که مطابق با استانداردهای بین‌المللی سازمان جهانی بهداشت (WHO) طراحی گردیده است."
                    if is_che
                    else "مطالعه حاضر یک پژوهش کاربردی در حوزه نظام سلامت و ارزیابی خدمات/سیاست‌گذاری سلامت (Health Systems & Policy Evaluation Study) است."
                ),
                15: (
                    f"جامعه پژوهش شامل کلیه بیماران و خانوارهای مراجعه‌کننده مرتبط با {model_specs['model_name']} است که جهت دریافت خدمات به بیمارستان‌ها و مراکز درمانی منتخب مراجعه نموده‌اند.\n\n"
                    f"▪ **چارچوب ساختارمند متدولوژی (PECO Framework):**\n\n"
                    f"| مؤلفه ساختاری | شرح عملیاتی در مطالعه حاضر |\n"
                    f"| :--- | :--- |\n"
                    f"| **P (Population)** | خانوارها و بیماران مراجعه‌کننده به مراکز درمانی منتخب ({model_specs['model_name']}) |\n"
                    f"| **E (Exposure)** | {'مواجهه با بار مالی و هزینه‌های درمانی' if is_che else f'مواجهه با خدمات و سیاست‌های مرتبط با {agt1}'} |\n"
                    f"| **C (Comparator)** | {'مقایسه دهک‌های درآمدی/هزینه‌ای و وضعیت پوشش بیمه' if is_che else 'مقایسه سطوح مراکز درمانی یا گروه‌های دریافت‌کننده خدمت'} |\n"
                    f"| **O (Outcomes)** | {che_outcome_text} |\n\n"
                    f"نمونه‌گیری به شیوه خوشه‌ای چندمرحله‌ای طبقه‌بندی‌شده از میان مراکز درمانی منتخب صورت می‌پذیرد."
                ),
                16: (
                    "بیمارستان‌های دانشگاهی، مراکز درمانی تخصصی و مراکز جامع خدمات سلامت منتخب وابسته به دانشگاه علوم پزشکی."
                ),
                17: (
                    f"- تشخیص بالینی یا ثبت رسمی خدمت در پرونده پزشکی و سامانه HIS برای جامعه هدف ({model_specs['model_name']}).\n"
                    "- سابقه مراجعه درمانی در دوره ارزیابی مراکز درمانی منتخب.\n"
                    "- اعلام رضایت آگاهانه کتبی جهت مشارکت در مصاحبه و تکمیل پرسشنامه."
                ),
                18: (
                    "- انصراف یا عدم تمایل بیمار یا سرپرست خانوار به تداوم مشارکت در هر مرحله از پژوهش.\n"
                    "- نقص شدید اطلاعاتی در متغیرهای کلیدی بدون امکان استعلام از سامانه HIS."
                ),
                19: (
                    "- پرسشنامه ساختارمند استاندارد سازمان بهداشت جهانی (WHO WHS & NHA).\n" if is_che else "- پرسشنامه استاندارد ارزیابی خدمات و سیاست‌های نظام سلامت.\n"
                ) + (
                    "- سامانه الکترونیک اطلاعات بیمارستانی (HIS) جهت اعتبارسنجی سوابق.\n"
                    "- نرم‌افزارهای تخصصی تحلیل آماری (Stata نسخه ۱۷ و R نسخه ۴.۳)."
                ),
                20: (
                    f"- اعتبارسنجی روایی صوری و محتوایی ابزار جمع‌آوری داده با نظر {panel_desc}.\n"
                    f"- اجرای {pilot_desc}.\n"
                    "- برگزاری کارگاه آموزشی مدون برای پرسشگران جهت یکسان‌سازی شیوه مصاحبه."
                ),
                21: (
                    "- مهار سوگیری یادآوری (Recall Bias) با تطبیق داده‌های گزارش‌شده با سامانه HIS.\n"
                    "- مهار سوگیری انتخاب (Selection Bias) از طریق اجرای دقیق طرح نمونه‌گیری تصادفی خوشه‌ای.\n"
                    "- کنترل خطای ثبت داده‌ها از طریق شیوه ورود دوگانه مستقل (Double Data Entry)."
                ),
                22: (
                    "تعیین حجم نمونه بر مبنای تفکیک محاسبه دقت برآورد (فرمول کوکران با اصلاح FPC و DEFF) و کفایت مدل‌سازی چندمتغیره (معیار EPV) صورت پذیرفته است:\n\n"
                    f"{sample_size_biostatistics['cochran_equation']}\n\n"
                    f"{sample_size_biostatistics['derivation']}"
                ),
                23: (
                    "- گزارش شاخص‌های آمار توصیفی (فراوانی، درصد، میانگین، انحراف معیار و صدک‌ها).\n"
                    "- آزمون شاپیرو-ویلک جهت بررسی توزیع نرمال متغیرها و استفاده از آزمون‌های ناپارامتری در صورت چولگی داده‌ها.\n"
                    + (
                        "- محاسبه نسبت خانوارهای مواجه با هزینه‌های کمرشکن سلامت (CHE) بر مبنای رویکرد رسمی سازمان جهانی بهداشت.\n"
                        "- ارزیابی نابرابری در توزیع بار مالی از طریق محاسبه شاخص تمرکز (Concentration Index) و رسم منحنی تمرکز (Concentration Curve).\n"
                        if is_che else ""
                    )
                    + "- تحلیل عوامل پیش‌بینی‌کننده با مدل رگرسیون لجستیک چندمتغیره (Multivariable Logistic Regression) و گزارش نسبت‌های شانس تعدیل‌شده (Adjusted Odds Ratio: AOR) به همراه فاصله اطمینان ۹۵٪.\n"
                    "- تحلیل‌های آماری در نرم‌افزارهای Stata نسخه ۱۷ یا R نسخه ۴.۳ انجام شده و سطح معنی‌داری p < 0.05 لحاظ خواهد شد."
                ),
                24: (
                    "- اخذ کد مصوب اخلاق در پژوهش از کمیته منطقه‌ای اخلاق در پژوهش‌های زیست‌پزشکی دانشگاه علوم پزشکی.\n"
                    "- اخذ رضایت‌آگاهانه کتبی از کلیه شرکت‌کنندگان پس از تبیین کامل اهداف پژوهش.\n"
                    "- تضمین رازداری و محرمانگی اکید اطلاعات از طریق اختصاص کدهای شناسایی ناشناس (De-identified Coding)."
                ),
                25: (
                    "- حفاظت از امنیت داده‌های الکترونیک با رمزنگاری پیشرفته (AES-256).\n"
                    "- ذخیره‌سازی داده‌های پرسشنامه‌ها در پایگاه داده امن با دسترسی محدود و امحاء ایمن اسناد کاغذی پس از ورود داده."
                ),
                26: (
                    "- سوگیری یادآوری (Recall Bias): مهار از طریق تطبیق داده‌ها با اسناد رسمی سامانه HIS.\n"
                    "- عدم دسترسی یکپارچه به سوابق برخی مراکز درمانی و لزوم استعلام مستقیم از پرونده‌ها."
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی طرح پژوهشی (Step-by-Step Cohesive Protocol)\n\n"
                    f"**گام ۱: بومی‌سازی و اعتبارسنجی ابزار سنجش:** {'بومی‌سازی پرسشنامه استاندارد سلامت جهانی (WHO WHS) و ' if is_che else ''}اعتبارسنجی ابزار پژوهش با {panel_desc} و {pilot_desc}.\n\n"
                    f"**گام ۲: نمونه‌گیری تصادفی خوشه‌ای چندمرحله‌ای:** انتخاب مراکز درمانی منتخب و انتخاب تصادفی شرکت‌کنندگان تا سقف حجم نمونه مصوب ({n_hs_label}).\n\n"
                    "**گام ۳: مصاحبه ساختارمند و گردآوری داده‌ها:** اجرای مصاحبه‌های ساختارمند پس از اخذ رضایت‌آگاهانه کتبی.\n\n"
                    "**گام ۴: اعتبارسنجی متقابل با سامانه HIS:** تطبیق داده‌های گزارش‌شده با اسناد الکترونیک سامانه اطلاعات بیمارستانی (HIS).\n\n"
                    "**گام ۵: ممیزی و پاکسازی داده‌ها (Data Cleaning):** ورود دوگانه داده‌ها، پاکسازی مقادیر گم‌شده و پرت با روش‌های MICE و Winsorization.\n\n"
                    f"**گام ۶: مدلسازی آماری و نگارش گزارش تحلیلی:** {'برآورد شاخص‌های CHE و OOP، برازش رگرسیون لجستیک چندمتغیره و ترسیم منحنی تمرکز' if is_che else 'برازش مدل‌های رگرسیون چندمتغیره و تحلیل عوامل مرتبط با کیفیت و عملکرد نظام سلامت'}."
                )
            }

        # =====================================================================
        # ARCHETYPE 2: OBSERVATIONAL EPIDEMIOLOGY (CROSS-SECTIONAL / COHORT)
        # =====================================================================
        elif archetype == "EPIDEMIOLOGICAL_OBSERVATIONAL":
            epi_design_fa = {
                "cohort": "همگروهی (Cohort Study)",
                "case_control": "مورد-شاهدی (Case-Control Study)",
                "cross_sectional": "مقطعی تحلیلی (Cross-Sectional Observational Study)",
            }.get(sub_archetype, "مشاهده‌ای تحلیلی (Observational Analytical Study)")
            epi_reliability = proto_params.get("epi_reliability_desc") or "ارزیابی پایایی بین دو ارزیاب مستقل (ضریب کاپا نیازمند ثبت در گیت اول)"
            if not proto_params.get("epi_reliability_desc"):
                missing_protocol_inputs.append("protocol_parameters.epi_reliability_desc")
            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "جامعه آماری جمعیت هدف و گروه شاهد",
                "authentication": "تعاریف استاندارد بالینی و سرعنوان‌های تشخیصی مصوب بین‌المللی (ICD-10 / STROBE Guidelines)",
                "sampling_strategy": "نمونه‌گیری تصادفی طبقه‌بندی‌شده یا متوالی مبتنی بر جمعیت",
                "target_population": "افراد واجد معیارهای ورود بر پایه پروتکل ثبت مدون",
                "governance": "رعایت بیانیه هلسینکی، کد اخلاق زیست‌پزشکی و رضایت‌آگاهانه"
            }
            exposure_regimen = {
                "exposure_definition": f"ارزیابی مواجهه با {agents_joined} بر پایه چک‌لیست‌های استاندارد اپیدمیولوژیک",
                "outcome_definition": "سنجش بروز یا شیوع پیامد هدف با ابزارهای استاندارد تشخیصی و معیارهای بالینی معتبر",
                "confounder_control": "ثبت متغیرهای مخدوش‌کننده شناخته‌شده (سن، جنس، وضعیت اقتصادی، بیماری‌های زمینه‌ای)"
            }
            assays_and_controls = {
                "measurement_tools": {
                    "name": "چک‌لیست استخراج داده‌ها منطبق با دستورالعمل STROBE",
                    "validity": "تطبیق با پرونده‌های سلامت معتبر و آزمون‌های پاراکلینیک تاییدشده",
                    "reliability": epi_reliability
                },
                "bias_controls": {
                    "selection_bias": "تعریف دقیق معیارهای ورود و خروج و استفاده از نمونه‌گیری سیستماتیک",
                    "information_bias": "کورسازی ارزیاب نسبت به وضعیت مواجهه/پیامد در حد امکان"
                }
            }
            gene_expression_miqe = {
                "guideline": "دستورالعمل بین‌المللی STROBE برای گزارش‌دهی مطالعات مشاهده‌ای",
                "missing_data": "تحلیل الگوی داده‌های گمشده و استفاده از روش Multiple Imputation",
                "confounding_adjustment": "کنترل مخدوش‌کننده‌ها از طریق رگرسیون چندمتغیره و نمره تمایل (Propensity Score)"
            }
            ctx_dict = context if isinstance(context, dict) else {}
            stat_ctx = ctx_dict.get("statistical_parameters", {})
            epi_calc = SampleSizeCalculator.compute("epidemiological", stat_ctx)
            if epi_calc.total_n is not None:
                epi_n_label = f"$n = {epi_calc.total_n}$"
                epi_derivation = epi_calc.persian_justification
            else:
                epi_n_label = "حجم نمونه مصوب (نیازمند ثبت شیوع مورد انتظار و دقت برآورد)"
                epi_derivation = (
                    "تعیین حجم نمونه دقیق مستلزم ثبت پارامترهای شیوع مورد انتظار ($P$) و دقت برآورد ($d$) "
                    "در مشخصات طرح (`PROPOSAL_SPEC.json`) و محاسبه از طریق موتور بیواستاتیک است."
                )

            sample_size_biostatistics = {
                "replicate_structure": "واحدهای مستقل مشاهده‌ای انسانی با ثبت متغیرهای دموگرافیک و بالینی",
                "experimental_unit": "هر شرکت‌کننده در مطالعه به عنوان یک واحد آماری مستقل",
                "sample_size_formula_name": "فرمول کوکران جهت برآورد شیوع در مطالعات مشاهده‌ای",
                "cochran_equation": epi_calc.latex_equation or r"$$n = \frac{Z_{1-\alpha/2}^2 \cdot P(1-P)}{d^2}$$",
                "derivation": epi_derivation,
                "computed_n": epi_calc.total_n,
                "statistical_test": "رگرسیون لجستیک چندمتغیره جهت برآورد نسبت شانس تعدیل‌شده (AOR) به همراه فواصل اطمینان ۹۵٪ در SPSS/R"
            }
            combination_index_rules = {
                "software": "نرم‌افزار آماری SPSS v27 / R v4.3",
                "synergism": "اثر فزاینده متقابل بیش از جمع‌پذیر در مدل‌های رگرسیون (Interaction OR > OR1 * OR2)",
                "additive": "اثر جمع‌پذیر مطابق مدل خطی یا ضربی",
                "antagonism": "اثر منفی متقابل زیر حد جمع‌پذیر"
            }
            formatted_sections = {
                13: (
                    f"مطالعه حاضر به صورت {epi_design_fa} بر روی {model_specs['model_name']} "
                    f"منطبق با دستورالعمل بین‌المللی STROBE طراحی شده است. "
                    f"ارزیابی متغیرهای مواجهه و پیامد با ابزارهای اعتبارسنجی‌شده صورت می‌گیرد و هدف آن "
                    f"بررسی ارتباط آماری بین مواجهه و پیامد هدف می‌باشد."
                ),
                14: (
                    f"مطالعه حاضر یک پژوهش مشاهده‌ای تحلیلی از نوع {epi_design_fa} است که مطابق با دستورالعمل بین‌المللی بیانیه STROBE طراحی گردیده است."
                ),
                15: (
                    f"جامعه پژوهش شامل کلیه افراد جامعه هدف و گروه مقایسه در جمعیت تحت پوشش مطالعه می‌باشد.\n\n"
                    f"▪ **چارچوب ساختارمند متدولوژی (PECO Framework):**\n\n"
                    f"| مؤلفه ساختاری | شرح عملیاتی در مطالعه حاضر |\n"
                    f"| :--- | :--- |\n"
                    f"| **P (Population)** | {target_model} و جامعه تحت پوشش |\n"
                    f"| **E (Exposure)** | مواجهه با {agt1} و عوامل خطر مورد بررسی |\n"
                    f"| **C (Comparator)** | افراد غیرمواجهه یا گروه شاهد همتاسازی‌شده |\n"
                    f"| **O (Outcomes)** | بروز، شیوع، نسبت شانس (OR) و شاخص‌های سلامت |\n\n"
                    f"نمونه‌گیری به شیوه تصادفی طبقه‌بندی‌شده یا خوشه‌ای مبتنی بر جمعیت انجام خواهد شد."
                ),
                16: (
                    "مراکز بهداشتی درمانی، پایگاه‌های سلامت شهری/روستایی و مراکز جامع خدمات سلامت تحت پوشش دانشگاه علوم پزشکی."
                ),
                17: (
                    f"- سکونت در منطقه تحت مطالعه در طول دوره اجرای طرح.\n"
                    f"- داشتن شرایط سنی و معیارهای تعریف‌شده برای جامعه هدف ({target_model}).\n"
                    f"- اعلام رضایت آگاهانه کتبی جهت شرکت در مطالعه."
                ),
                18: (
                    "- عدم تمایل یا انصراف شرکت‌کننده در هر یک از مراحل مطالعه.\n"
                    "- نقص اطلاعاتی بیش از ۱۵ درصد در متغیرهای کلیدی پرسشنامه یا چک‌لیست.\n"
                    "- وجود بیماری‌های همراه شدید که مانع از پاسخگویی دقیق گردد."
                ),
                19: (
                    "- چک‌لیست ساختارمند استخراج داده‌ها منطبق بر استانداردهای STROBE.\n"
                    "- سامانه‌های ثبت و بایگانی پرونده‌های پزشکی الکترونیک.\n"
                    "- نرم‌افزارهای تحلیلی آماری SPSS و R جهت مدلسازی چندمتغیره."
                ),
                20: (
                    "- ارزیابی روایی ابزار توسط متخصصان اپیدمیولوژی و پزشکی اجتماعی.\n"
                    f"- {epi_reliability}.\n"
                    "- اجرای پایلوت مقدماتی جهت اعتبارسنجی چک‌لیست مطابق پروتکل طرح."
                ),
                21: (
                    "- مهار سوگیری انتخاب با نمونه‌گیری تصادفی سیستماتیک و تدوین دقیق معیارهای ورود و خروج.\n"
                    "- مهار سوگیری اطلاعات با اعتبارسنجی متقابل داده‌ها با پرونده‌های بالینی.\n"
                    "- کنترل متغیرهای مخدوش‌کننده با تحلیل‌های چندمتغیره آماری."
                ),
                22: (
                    "محاسبه حجم نمونه بر مبنای فرمول استاندارد کوکران برای مطالعات مشاهده‌ای صورت پذیرفته است:\n\n"
                    f"{sample_size_biostatistics['cochran_equation']}\n\n"
                    f"{sample_size_biostatistics['derivation']}"
                ),
                23: (
                    "- گزارش شاخص‌های آمار توصیفی (فراوانی، درصد، میانگین، انحراف معیار).\n"
                    "- تحلیل دومتغیره با آزمون‌های کای-دو، تی مستقل یا معادل‌های ناپارامتری.\n"
                    "- تحلیل چندمتغیره با رگرسیون لجستیک جهت محاسبه نسبت شانس تعدیل‌شده (AOR) با فاصله اطمینان ۹۵٪.\n"
                    "- سطح معنی‌داری آماری در تمام آزمون‌ها p < 0.05 لحاظ می‌گردد."
                ),
                24: (
                    "- اخذ تاییدیه و کد مصوب از کمیته منطقه‌ای اخلاق در پژوهش‌های زیست‌پزشکی دانشگاه علوم پزشکی.\n"
                    "- اخذ رضایت‌آگاهانه کتبی و شفاف از کلیه شرکت‌کنندگان پس از تبیین کامل اهداف پژوهش.\n"
                    "- رعایت کامل محرمانگی داده‌ها و بی‌نام‌سازی پرسشنامه‌ها با کدهای اختصاصی (De-identified Coding).\n"
                    "- انطباق کامل با موازین بیانیه هلسینکی."
                ),
                25: (
                    "- امنیت داده‌ها با ذخیره‌سازی الکترونیک رمزنگاری‌شده (AES-256) با دسترسی محدود پژوهشگر اصلی.\n"
                    "- امحاء و خرد کردن اسناد فیزیکی و کاغذی پس از اتمام دوره ورود داده‌ها و راستی‌آزمایی کیفیت.\n"
                    "- رعایت پروتکل‌های بهداشتی فردی پرسشگران در مواجهه‌های میدانی."
                ),
                26: (
                    "- سوگیری انتخاب (Selection Bias): کنترل با روش نمونه‌گیری تصادفی و به حداقل رساندن نرخ عدم پاسخ.\n"
                    "- سوگیری یادآوری (Recall Bias): کنترل با استفاده از سوالات عینی با دوره‌های یادآوری کوتاه و تطبیق با اسناد پزشکی.\n"
                    "- متغیرهای مخدوش‌کننده (Confounders): شناسایی و کنترل از طریق تحلیل‌های چندمتغیره رگرسیون لجستیک و برازش نمره تمایل."
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی طرح پژوهشی (Step-by-Step Cohesive Protocol)\n\n"
                    "**گام ۱: تدوین و اعتبارسنجی ابزار:** آماده‌سازی چک‌لیست استخراج داده منطبق با STROBE و سنجش روایی و پایایی.\n\n"
                    f"**گام ۲: نمونه‌گیری:** اخذ کد اخلاق و اجرای نمونه‌گیری تصادفی از جامعه هدف بر اساس حجم نمونه مصوب ({epi_n_label}).\n\n"
                    "**گام ۳: جمع‌آوری داده‌ها:** تکمیل چک‌لیست‌ها از طریق مصاحبه و بررسی پرونده‌های بالینی با حفظ محرمانگی.\n\n"
                    "**گام ۴: کنترل کیفیت و پاکسازی:** بازبینی ممیزی ورود داده‌ها، بررسی مقادیر گم‌شده و پرت.\n\n"
                    "**گام ۵: تحلیل آماری:** برازش مدل‌های رگرسیون چندمتغیره و استخراج نسبت شانس تعدیل‌شده و عوامل پیش‌بینی‌کننده."
                )
            }

        # =====================================================================
        # ARCHETYPE 3: CLINICAL TRIAL / HUMAN INTERVENTIONAL
        # =====================================================================
        elif archetype in ["CLINICAL_TRIAL_INTERVENTIONAL", "CLINICAL_TRIAL_OR_COHORT"]:
            is_pharma = (sub_archetype == "pharmacological")
            rct_blinding = (
                "کورسازی دوطرفه (Double-Blind) شامل بیمار و ارزیاب پیامد بالینی"
                if is_pharma
                else "کورسازی ارزیاب پیامد و تحلیل‌گر آماری (Outcome-Assessor & Analyst Blinded)"
            )
            rct_control = (
                "دریافت دارونما یا درمان استاندارد رایج (Standard of Care) با رعایت اصول اخلاقی"
                if is_pharma
                else f"دریافت درمان/مراقبت استاندارد رایج ({agt2 or 'Standard of Care'}) با رعایت اصول اخلاقی"
            )
            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "بیماران واجد معیارهای ورود به کارآزمایی بالینی",
                "authentication": "استانداردهای بین‌المللی GCP، دستورالعمل CONSORT و ثبت در مرکز ثبت کارآزمایی‌های بالینی (IRCT)",
                "sampling_strategy": "تخصیص تصادفی بلوک‌بندی‌شده (Block Randomization) همراه با پنهان‌سازی تخصیص (Allocation Concealment)",
                "target_population": "بیماران قطعی مراجعه‌کننده با معیارهای دقیق ورود و خروج",
                "governance": "تاییدیه کمیته ملی اخلاق پزشکی، بیانیه هلسینکی و رضایت‌آگاهانه کتبی"
            }
            exposure_regimen = {
                "intervention_arm": f"مواجهه با رژیم مداخله‌ای استاندارد ({agt1}) با پروتکل بالینی مدون",
                "control_arm": rct_control,
                "blinding": rct_blinding
            }
            assays_and_controls = {
                "efficacy_endpoint": {
                    "name": "پیامد اولیه بالینی بر مبنای معیارهای استاندارد بین‌المللی",
                    "monitoring": "ارزیابی دوره‌ای در فواصل زمانی مدون پیگیری بالینی",
                    "safety": "پایش و ثبت رخدادهای نامطلوب (Adverse Events) بر مبنای CTCAE v5.0" if is_pharma else "پایش و ثبت رخدادهای نامطلوب بالینی و عوارض مداخله مطابق پروتکل ایمنی"
                },
                "compliance_control": {
                    "adherence": "پایش پایبندی دارویی با شمارش داروها و گزارش مکتوب بیمار" if is_pharma else "پایش پایبندی و تکمیل جلسات/پروتکل مداخله توسط تیم پژوهش",
                    "itt_analysis": "تحلیل آماری بر پایه قصد درمان (Intention-to-Treat: ITT)"
                }
            }
            gene_expression_miqe = {
                "guideline": "دستورالعمل بین‌المللی CONSORT 2010 برای کارآزمایی‌های بالینی تصادفی‌شده",
                "data_safety": "تشکیل کمیته مستقل پایش داده و ایمنی (DSMB)",
                "preregistration": "پیش‌ثبت رسمی در پایگاه IRCT یا ClinicalTrials.gov پیش از شروع بیمارگیری"
            }
            stat_ctx = (context or {}).get("statistical_parameters", {}) if isinstance(context, dict) else {}
            rct_calc = SampleSizeCalculator.compute("clinical_rct", stat_ctx)
            if rct_calc.total_n is not None:
                rct_derivation = (
                    f"بر اساس پارامترهای تاییدشده ({rct_calc.parameters_used})، حجم نمونه پایه برابر $n = {rct_calc.per_arm_n}$ بیمار در هر بازو "
                    f"و مجموعاً $N = {rct_calc.total_n}$ بیمار محاسبه می‌گردد."
                )
            else:
                rct_derivation = (
                    "وضعیت محاسبه حجم نمونه: `SAMPLE_SIZE_REQUIRES_INPUT` — محاسبه حجم نمونه کارآزمایی بالینی مستلزم دریافت اندازه اثر ($d$ یا نسبت‌های $p_1, p_2$ / $HR$) "
                    "و نرخ ریزش احتمالی از گیت اول یا مطالعه پایلوت مستند است."
                )
            age_spec = (context or {}).get("age_range") if isinstance(context, dict) else None
            sex_spec = (context or {}).get("sex") if isinstance(context, dict) else None
            eligibility_age_sex = (
                f"- محدوده سنی و جنسیتی منطبق بر مشخصات بیماری هدف ({age_spec or 'تعیین بر اساس اپیدمیولوژی بیماری هدف'}, {sex_spec or 'تعیین بر اساس جمعیت هدف'})."
                if (age_spec or sex_spec)
                else "- محدوده سنی و جنسیتی منطبق بر اپیدمیولوژی و مشخصات بالینی بیماری هدف (نیازمند تثبیت در مشخصات طرح)."
            )
            sample_size_biostatistics = {
                "replicate_structure": "بیماران مستقل تخصیص‌یافته به دو بازوی درمانی موازی",
                "experimental_unit": "هر بیمار به عنوان یک واحد تجربی و آماری مستقل",
                "sample_size_formula_name": "فرمول مقایسه دو بازوی موازی در کارآزمایی بالینی (Chow et al.)",
                "chow_equation": rct_calc.latex_equation or r"$$n = \frac{2(Z_{1-\alpha/2} + Z_{1-\beta})^2}{d^2}$$",
                "derivation": rct_derivation,
                "computed_result": rct_calc.to_dict(),
                "statistical_test": "آزمون تی مستقل، تحلیل کوواریانس (ANCOVA) برای تعدیل مقادیر پایه، و رویکرد Intention-to-Treat در نرم‌افزار SPSS/R"
            }
            combination_index_rules = {
                "software": "نرم‌افزار آماری R / SPSS",
                "synergism": "بهبود معنادار بالینی و آماری بازوی ترکیبی نسبت به هر یک از درمان‌های استاندارد",
                "additive": "اثربخشی مشابه مجموع آثار",
                "antagonism": "تداخل منفی یا کاهش اثربخشی"
            }
            formatted_sections = {
                13: (
                    f"طرح حاضر یک کارآزمایی بالینی تصادفی‌شده کنترل‌دار (Randomized Controlled Trial) منطبق بر راهنمای CONSORT است "
                    f"که بر روی {model_specs['model_name']} اجرا می‌شود. "
                    f"بیماران به صورت تصادفی در بازوهای مداخله و شاهد تخصیص یافته و اثربخشی و ایمنی مداخلات مقایسه می‌گردد."
                ),
                14: (
                    "کارآزمایی بالینی تصادفی‌سازی‌شده کنترل‌دار موازی دوسوکور (Double-Blind Randomized Controlled Trial: RCT) منطبق با راهنمای بین‌المللی CONSORT 2010."
                    if is_pharma
                    else "کارآزمایی بالینی تصادفی‌سازی‌شده کنترل‌دار موازی با کورسازی ارزیاب پیامد (Assessor-Blinded RCT) منطبق با راهنمای بین‌المللی CONSORT 2010."
                ),
                15: (
                    f"جامعه آماری شامل کلیه بیماران مبتلا به {target_model} مراجعه‌کننده به مراکز درمانی منتخب می‌باشند.\n\n"
                    f"▪ **چارچوب ساختارمند متدولوژی (CONSORT PICO Framework):**\n\n"
                    f"| مؤلفه ساختاری | شرح عملیاتی در مطالعه حاضر |\n"
                    f"| :--- | :--- |\n"
                    f"| **P (Population)** | بیماران قطعی واجد معیارهای بالینی ورود به کارآزمایی |\n"
                    f"| **I (Intervention)** | مداخله آزمایشی ({agt1} به همراه مراقبت‌های استاندارد) |\n"
                    f"| **C (Comparator)** | {rct_control} |\n"
                    f"| **O (Outcomes)** | پیامدهای اولیه اثربخشی بالینی، ایمنی، و رخدادهای نامطلوب (Adverse Events) |\n\n"
                    f"تخصیص بیماران به بازوهای موازی با روش تصادفی‌سازی بلوکی با اندازه بلوک‌های متغیر صورت می‌گیرد."
                ),
                16: (
                    "بیمارستان‌ها، درمانگاه‌های تخصصی سرپایی و بخش‌های بالینی وابسته به دانشگاه علوم پزشکی."
                ),
                17: (
                    f"- تشخیص قطعی بالینی و آزمایشگاهی بیماری بر مبنای معیارهای استاندارد تشخیصی.\n"
                    f"{eligibility_age_sex}\n"
                    f"- عدم سابقه مصرف داروهای مداخله‌گر در حداقل ۴ هفته گذشته.\n"
                    f"- اعلام رضایت آگاهانه کتبی جهت شرکت در کارآزمایی بالینی."
                ),
                18: (
                    f"- وجود بیماری‌های همراه شدید زمینه‌ای کنترل‌نشده (نارسایی حاد کبدی یا کلیوی، بیماری‌های پیشرفته قلبی).\n"
                    f"- بارداری، شیردهی یا عدم تمایل به استفاده از روش‌های مطمئن پیشگیری از بارداری در طول مطالعه.\n"
                    f"- بروز عوارض جانبی دارویی شدید یا عدم تحمل دارو در طول دوره پیگیری.\n"
                    + ("- انصراف بیمار یا عدم پایبندی به مصرف داروی پژوهش مطابق پروتکل.\n" if is_pharma else "- انصراف بیمار یا عدم تکمیل جلسات و پیگیری‌های مداخله مطابق پروتکل.\n")
                ),
                19: (
                    "- داروهای تجویزی با استاندارد GMP و دارونماهای هم‌شکل.\n" if is_pharma else f"- تجهیزات و پروتکل استاندارد اجرای مداخله ({agt1}).\n"
                ) + (
                    "- تجهیزات بالینی استاندارد جهت پایش پارامترهای حیاتی و پیامدهای درمانی.\n"
                    "- سامانه‌های ثبت داده‌های بالینی الکترونیک (eCRF)."
                ),
                20: (
                    "- تخصیص تصادفی رایانه‌ای و پنهان‌سازی تخصیص با پاکت‌های مات درپوش‌دار متوالی.\n"
                    + (
                        "- اعتبارسنجی کورسازی دوطرفه در مقاطع زمانی مختلف.\n"
                        if is_pharma
                        else "- اعتبارسنجی کورسازی ارزیاب پیامد (Assessor Blinding) در مقاطع زمانی مختلف.\n"
                    )
                    + "- ممیزی پروتکل توسط ناظر بالینی مستقل (Clinical Monitor)."
                ),
                21: (
                    "- مهار سوگیری تخصیص با پنهان‌سازی زنجیره تصادفی.\n"
                    "- مهار سوگیری اصطکاک (Attrition Bias) با تحلیل مبتنی بر قصد درمان (ITT).\n"
                    "- مهار سوگیری گزارش‌دهی با پیش‌ثبت رسمی پیامدها در سامانه IRCT."
                ),
                22: (
                    "محاسبه حجم نمونه بر اساس استاندارد مرجع کارآزمایی‌های بالینی چو و وانگ صورت پذیرفته است:\n\n"
                    f"{sample_size_biostatistics['chow_equation']}\n\n"
                    f"{sample_size_biostatistics['derivation']}"
                ),
                23: (
                    "- مقایسه میانگین پیامد اولیه با آزمون Independent Samples t-test و تحلیل کوواریانس (ANCOVA).\n"
                    "- تحلیل پیامدهای دوحالتی با آزمون Chi-Square و رگرسیون لجستیک جهت برآورد خطر نسبی (RR).\n"
                    "- تحلیل آماری اولیه بر پایه رویکرد Intention-to-Treat (ITT).\n"
                    "- سطح معنی‌داری در کلیه آزمون‌ها p < 0.05 تعیین گردیده است."
                ),
                24: (
                    "- اخذ تاییدیه رسمی از کمیته ملی/منطقه‌ای اخلاق در پژوهش‌های زیست‌پزشکی.\n"
                    "- پیش‌ثبت رسمی پروتکل در مرکز کارآزمایی‌های بالینی ایران (IRCT) پیش از ورود نخستین بیمار.\n"
                    "- اخذ رضایت‌آگاهانه کتبی معتبر از تمامی بیماران منطبق بر بیانیه هلسینکی و اصول ICH-GCP.\n"
                    "- تشکیل کمیته مستقل پایش داده و ایمنی (DSMB) و پیش‌بینی پوشش بیمه مسئولیت مدنی برای شرکت‌کنندگان."
                ),
                25: (
                    ("- نگهداری داروهای کارآزمایی در شرایط استاندارد با ثبت پیوسته دما و سیستم ثبت ردیابی بچ نامبر.\n" if is_pharma else "- رعایت استانداردهای ایمنی بالینی و کنترل عفونت/پروتکل ایمنی محیط اجرا.\n")
                    + "- ثبت الکترونیک داده‌ها در سامانه امن eCRF با رمزنگاری AES-256 و ثبت لاگ تمامی تغییرات (Audit Trail).\n"
                    "- گزارش فوری هرگونه رخداد نامطلوب جدی (SAE) به کمیته اخلاق ظرف ۲۴ ساعت."
                ),
                26: (
                    "- ریزش بیماران در طول پیگیری (Loss to Follow-up): مهار با پیگیری‌های منظم و تحلیل مبتنی بر قصد درمان (ITT).\n"
                    + (
                        "- عدم پایبندی به رژیم دارویی (Non-adherence): پایش دقیق از طریق دفترچه ثبت مصرف و پایش مصرف دارو.\n"
                        "- چالش کورسازی: مهار با استفاده از دارونماهای مشابه از نظر شکل، رنگ و بسته‌بندی."
                        if is_pharma
                        else "- عدم پایبندی به جلسات مداخله یا تفاوت در اجرای استاندارد مداخله: مهار با آموزش یکسان تیم اجرا و ثبت چک‌لیست پایش پروتکل.\n"
                        "- سوگیری ارزیابی پیامد: مهار با کورسازی کامل ارزیاب پیامد و تحلیل‌گر آماری."
                    )
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی کارآزمایی بالینی (Step-by-Step Cohesive Protocol)\n\n"
                    "**گام ۱: اخذ مجوزها و پیش‌ثبت:** دریافت تاییدیه اخلاق زیست‌پزشکی و ثبت در سامانه IRCT.\n\n"
                    "**گام ۲: غربالگری و اخذ رضایت‌آگاهانه:** ارزیابی معیارهای ورود و خروج در بیماران مراجعه‌کننده و اخذ رضایت کتبی.\n\n"
                    "**گام ۳: تخصیص تصادفی و کورسازی:** تخصیص تصادفی بیماران به بازوهای موازی مداخله و شاهد با کدهای کورسازی‌شده.\n\n"
                    "**گام ۴: اعمال مداخله و پیگیری دوره‌ای:** تجویز رژیم‌های درمانی و پایش منظم اثربخشی و رخدادهای نامطلوب (Adverse Events).\n\n"
                    "**گام ۵: ممیزی داده‌ها و کدگشایی:** ممیزی فرم‌های گزارش موردی (eCRF)، قفل پایگاه داده و کدگشایی آماری.\n\n"
                    "**گام ۶: تحلیل آماری و گزارش‌دهی:** اجرای آزمون‌های آماری مطابق ITT و نگارش گزارش نهایی منطبق بر استانداردهای CONSORT."
                )
            }

        # =====================================================================
        # ARCHETYPE 4: IN VIVO ANIMAL MODEL
        # =====================================================================
        elif archetype == "IN_VIVO_ANIMAL_MODEL":
            ctx_dict = context if isinstance(context, dict) else {}
            species = ctx_dict.get("species")
            strain = ctx_dict.get("strain")
            sex_animal = ctx_dict.get("sex")
            age_weeks = ctx_dict.get("age_weeks")
            primary_outcome = ctx_dict.get("primary_outcome")
            missing_animal_fields = [
                f_name for f_name, f_val in [
                    ("species", species), ("strain", strain), ("sex", sex_animal),
                    ("age_weeks", age_weeks), ("primary_outcome", primary_outcome),
                ] if not f_val
            ]
            if missing_animal_fields and target_model == "Standard Biological / Cellular Model":
                animal_model_label = f"MISSING_ANIMAL_MODEL_SPEC ({', '.join(missing_animal_fields)})"
            elif target_model != "Standard Biological / Cellular Model":
                animal_model_label = target_model
            else:
                animal_model_label = f"{species} ({strain}, {sex_animal}, {age_weeks} weeks)"
            outcome_label = primary_outcome or "پیامد اولیه اختصاصی بیماری هدف (ثبت‌شده در PROPOSAL_SPEC)"

            stat_ctx = ctx_dict.get("statistical_parameters", {})
            invivo_groups = stat_ctx.get("groups")
            invivo_n_per_group = stat_ctx.get("n_per_group")
            invivo_block_df = int(stat_ctx.get("block_df", 0))
            if invivo_groups and invivo_n_per_group:
                invivo_total = int(invivo_groups) * int(invivo_n_per_group)
                mead_vivo = compute_mead_error_df(total_units=invivo_total, num_treatments=int(invivo_groups), block_df=invivo_block_df)
                invivo_derivation = (
                    f"بر اساس {invivo_groups} بازوی آزمایشی و {invivo_n_per_group} سر حیوان در هر گروه ($N = {invivo_total}$)، "
                    f"مقدار درجات آزادی خطا طبق معادله صحیح مید برابر ${mead_vivo['formula']}$ محاسبه می‌شود ({mead_vivo['status']})."
                )
                invivo_n_label = f"$N = {invivo_total}$"
            else:
                mead_vivo = {"status": "SAMPLE_SIZE_REQUIRES_INPUT"}
                invivo_derivation = (
                    "وضعیت محاسبه حجم نمونه: `SAMPLE_SIZE_REQUIRES_INPUT` — محاسبه معادله مید مستلزم ثبت تعداد گروه‌ها ($t$)، "
                    "تعداد حیوانات در هر گروه و درجات آزادی بلوک‌بندی ($B$) در مشخصات طرح است."
                )
                invivo_n_label = "`SAMPLE_SIZE_REQUIRES_INPUT`"

            model_specs = {
                "model_name": animal_model_label,
                "missing_animal_fields": missing_animal_fields,
                "authentication": f"تایید گونه/نژاد ({species or 'REQUIRES_INPUT'}/{strain or 'REQUIRES_INPUT'})، سن ({age_weeks or 'REQUIRES_INPUT'} هفته) و وضعیت SPF",
                "medium": "نگهداری در شرایط استاندارد حیوانی (دما ۲۲±۲ درجه، چرخه ۱۲ ساعت روشنایی/تاریکی و دسترسی آزاد به آب و غذا)",
                "incubation": "تهویه مناسب قفس‌ها و رعایت دوره سازگاری حداقل ۱ هفته پیش از شروع مداخلات",
                "governance": "انطباق با راهنماهای مراقبت و استفاده از حیوانات آزمایشگاهی (ARRIVE 2.0 Guidelines)"
            }
            exposure_regimen = {
                "dosing_regimen": f"تجویز دوزهای استاندارد بر پایه mg/kg از {agents_joined} به صورت تک‌دارویی و ترکیبی",
                "route_of_administration": "تزریق داخل صفاقی (IP) یا گاواژ خوراکی با سرنگ‌های انسولین کالیبره",
                "vehicle_control": "گروه کنترل شم (Vehicle Control) دریافت‌کننده حجم معادل نرمال سالین یا حلال استاندارد"
            }
            assays_and_controls = {
                "in_vivo_endpoints": {
                    "name": f"سنجش اثر درمانی در مدل حیوانی ({outcome_label}، تغییرات وزن و آسیب‌شناسی بافتی)",
                    "monitoring": "ثبت روزانه وزن و وضعیت عمومی و اندازه‌گیری دوره‌ای پیامد اولیه",
                    "welfare": "پایش نقاط پایانی انسانی (Humane Endpoints) جهت کاهش رنج حیوانات"
                },
                "histopathology": {
                    "name": "بررسی پاتولوژی و رنگ‌آمیزی H&E بافت‌های ارگان هدف جهت ارزیابی ایمنی و اثربخشی",
                    "differentiation": "ارزیابی شاخص‌های بافتی و سمیت ارگانی (کبد و کلیه)"
                }
            }
            gene_expression_miqe = {
                "guideline": "راهنمای ARRIVE 2.0 برای گزارش‌دهی پژوهش‌های حیوانی",
                "welfare_monitoring": "پایش سلامت حیوانات با چک‌لیست معتبر رفاه حیوانات",
                "dual_reference_genes": "سنجش بیان ژن‌ها با RT-qPCR با نرمال‌سازی نسبت به ژن‌های پایدار بافتی (Gapdh و Actb)"
            }
            sample_size_biostatistics = {
                "replicate_structure": "تخصیص تصادفی حیوانات در بازوهای آزمایشی بر مبنای استاندارد ARRIVE و Festing",
                "experimental_unit": "هر سر حیوان آزمایشگاهی به عنوان یک واحد تجربی و آماری مستقل",
                "sample_size_formula_name": "معادله تخصیص منابع فستینگ (Mead's Resource Equation for Animals)",
                "mead_equation": r"$$E = (N - 1) - B - (T - 1)$$",
                "derivation": invivo_derivation,
                "computed_result": mead_vivo,
                "statistical_test": "تحلیل واریانس اندازه‌گیری‌های مکرر (Repeated Measures ANOVA) و آزمون تعقیبی توکی در GraphPad Prism"
            }
            combination_index_rules = {
                "software": "نرم‌افزار تحلیلی GraphPad Prism v9 / SPSS",
                "synergism": f"بهبود معنادار آماری پیامد اولیه ({outcome_label}) در گروه ترکیبی نسبت به تک‌دارویی‌ها",
                "additive": "اثر جمع‌پذیر معادل مجموع مهار",
                "antagonism": "تداخل منفی یا افزایش عوارض سمیت"
            }
            formatted_sections = {
                13: (
                    f"مطالعه حاضر به صورت تجربی برون‌تنی/درون‌تنی (In Vivo) بر روی {model_specs['model_name']} "
                    f"منطبق با دستورالعمل بین‌المللی ARRIVE 2.0 طراحی شده است. "
                    f"پس از دوره سازگاری، حیوانات در بازوهای درمانی تصادفی تخصیص یافته و تحت مواجهه با رژیم‌های منفرد و ترکیبی "
                    f"({agents_joined}) قرار می‌گیرند و پارامترهای اثربخشی، بقا و بیومارکرهای سرمی پایش خواهد شد."
                ),
                14: (
                    "مطالعه تجربی مداخله‌ای پیش‌بالینی در مدل حیوانی درون‌تنی (In Vivo Animal Experimental Study) "
                    "منطبق با دستورالعمل بین‌المللی ARRIVE 2.0."
                ),
                15: (
                    f"جامعه هدف مطالعه شامل حیوانات آزمایشگاهی استاندارد ({model_specs['model_name']}) می‌باشد.\n\n"
                    f"▪ **چارچوب ساختارمند متدولوژی حیوانی (ARRIVE Framework):**\n\n"
                    f"| مؤلفه ساختاری | شرح عملیاتی در مطالعه حاضر |\n"
                    f"| :--- | :--- |\n"
                    f"| **مدل حیوانی (Animal Model)** | {model_specs['model_name']} با سن و وزن استاندارد و تاییدیه سلامت SPF |\n"
                    f"| **مداخله تجربی (Experimental Exposure)** | تجویز دوزهای استاندارد {agents_joined} به صورت منفرد و ترکیبی |\n"
                    f"| **گروه شاهد (Control Group)** | گروه شم (Vehicle Control) دریافت‌کننده حجم معادل نرمال سالین یا حلال استاندارد |\n"
                    f"| **پیامدهای زیستی (Biological Endpoints)** | تغییرات وزن، مهار ضایعه، آسیب‌شناسی بافتی، و بیومارکرهای سرمی |\n\n"
                    f"تخصیص حیوانات به بازوهای آزمایشی به شیوه تصادفی‌سازی کامل با جدول اعداد تصادفی انجام می‌گیرد."
                ),
                16: (
                    "مرکز نگهداری و پرورش حیوانات آزمایشگاهی و آزمایشگاه تحقیقاتی فیزیولوژی و فارماکولوژی دانشکده علوم پزشکی."
                ),
                17: (
                    (f"- سن استاندارد ({age_weeks} هفته) و وزن یکنواخت در شروع مطالعه.\n" if age_weeks else "- سن و وزن استاندارد متناسب با مدل حیوانی تاییدشده در شروع مطالعه.\n") +
                    "- سلامت کامل بالینی و عاری بودن از عوامل بیماری‌زا (Specific Pathogen Free: SPF).\n"
                    "- سپری نمودن موفق دوره سازگاری حداقل ۱ هفته در محیط آزمایشگاه."
                ),
                18: (
                    "- بروز علائم دیسترس شدید یا کاهش وزن بیش از ۲۰٪ پیش از زمان پایان مطالعه (بر مبنای نقاط پایانی انسانی).\n"
                    "- تلفات تصادفی ناشی از حوادث غیرمرتبط با داروی پژوهش.\n"
                    "- وجود ناهنجاری‌های آناتومیک مادرزادی مشاهده‌شده در معاینه اولیه."
                ),
                19: (
                    "- تجهیزات استاندارد خانه حیوانات (قفس‌های استاندارد، تهویه مطبوع، ترازوی دیجیتال و کولیس).\n"
                    "- تجهیزات بیهوشی استاندارد (ایزوفلوران) و ست‌های جراحی و نمونه‌برداری بافتی.\n"
                    "- دستگاه الایزا ریدر و اسپکتروفتومتر جهت ارزیابی بیومارکرهای سرمی.\n"
                    "- نرم‌افزارهای تخصصی GraphPad Prism و SPSS جهت تحلیل‌های آماری."
                ),
                20: (
                    "- تصادفی‌سازی کامل حیوانات با جدول اعداد تصادفی پیش از آغاز مداخلات.\n"
                    "- کالیبراسیون روزانه ابزارهای اندازه‌گیری (ترازو و کولیس دیجیتال).\n"
                    "- کورسازی متخصص پاتولوژیست نسبت به بازوهای درمانی در ارزیابی نمونه‌های بافتی."
                ),
                21: (
                    "- مهار سوگیری جایگاهی با چرخش تصادفی موقعیت قفس‌ها در قفسه‌بندی اتاق حیوانات.\n"
                    "- کنترل شوک دمایی و محیطی با پایش مداوم دما و رطوبت.\n"
                    "- ثبت دقیق دلایل تلفات احتمالی و ممانعت از جایگزینی سلیقه‌ای نمونه‌ها."
                ),
                22: (
                    "تعیین حجم نمونه بر اساس استاندارد بین‌المللی ARRIVE 2.0 و معادله تخصیص منابع فستینگ (Mead's Resource Equation) انجام شده است:\n\n"
                    f"{sample_size_biostatistics['mead_equation']}\n\n"
                    f"{sample_size_biostatistics['derivation']}\n\n"
                    "این طراحی متضمن تامین درجات آزادی خطای کافی طبق معادله تخصیص منابع مید بدون استفاده غیرضروری از حیوانات آزمایشگاهی می‌باشد."
                ),
                23: (
                    "- بررسی نرمال بودن توزیع داده‌ها با آزمون شاپیرو-ویلک (Shapiro-Wilk).\n"
                    "- مقایسه روند زمانی تغییرات بین گروه‌ها با آزمون Repeated Measures Two-Way ANOVA.\n"
                    "- مقایسه‌های زوجی بین گروه‌ها با آزمون تعقیبی توکی (Tukey's Post-Hoc Test).\n"
                    "- تحلیل بقای حیوانات با روش کاپلان-مایر (Kaplan-Meier) و آزمون Log-Rank.\n"
                    "- سطح معنی‌داری آماری در تمام آزمون‌ها p < 0.05 لحاظ خواهد شد."
                ),
                24: (
                    "- اخذ تاییدیه و کد اختصاصی اخلاق کار با حیوانات آزمایشگاهی از کمیته اخلاق در پژوهش‌های زیست‌پزشکی دانشگاه.\n"
                    "- رعایت دقیق اصول سه‌گانه 3Rs (جایگزینی، کاهش و پالایش: Replacement, Reduction, Refinement).\n"
                    "- پایش مستمر نقاط پایانی انسانی (Humane Endpoints) جهت پیشگیری از رنج غیرضروری حیوانات.\n"
                    "- اجرای اتانازی بدون درد در پایان مطالعه مطابق با دستورالعمل‌های استاندارد AVMA."
                ),
                25: (
                    "- نگهداری حیوانات در شرایط تهویه استاندارد با فیلتر هپا (HEPA) و مدیریت کنترل بو و ذرات معلق.\n"
                    "- رعایت نکات حفاظت زیستی سطح ۲ (BSL-2) در مواجهه با مواد شیمیایی و ترشحات بیولوژیک.\n"
                    "- امحاء و دفع بهداشتی لاشه‌ها و پسماندهای عفونی خانه حیوانات از طریق اتوکلاو و کوره‌سوزی استاندارد دانشگاه."
                ),
                26: (
                    "- تفاوت‌های بیولوژیک بین‌گونه‌ای (Interspecies Translation): مهار از طریق انتخاب مدل حیوانی تاییدشده با همگونی ساختاری بالا با انسان.\n"
                    "- سوگیری جایگاهی در اتاق حیوانات (Cage Location Effect): مهار با چرخش تصادفی موقعیت قفس‌ها در قفسه‌ها.\n"
                    "- اثرات استرس جابجایی و دستکاری: مهار از طریق آموزش اپراتور و رعایت دوره آرام‌سازی پیش از اندازه‌گیری‌ها."
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی مطالعه حیوانی (Step-by-Step Cohesive Protocol)\n\n"
                    "**گام ۱: سازگاری و قرنطینه حیوانات:** نگهداری حیوانات آزمایشگاهی در خانه حیوانات به مدت ۷ روز پیش از مداخله در شرایط استاندارد نوری و دمایی.\n\n"
                    f"**گام ۲: تصادفی‌سازی و گروه‌بندی:** تخصیص تصادفی حیوانات به بازوهای شاهد و مداخله بر اساس حجم نمونه مصوب ({invivo_n_label}).\n\n"
                    "**گام ۳: اعمال مداخلات درمانی:** تجویز دوره‌ای دوزهای بهینه‌شده داروها با سرنگ‌های کالیبره طبق جدول زمان‌بندی مدون.\n\n"
                    "**گام ۴: پایش پارامترهای عمومی و پیامدها:** اندازه‌گیری منظم وزن، مصرف آب و غذا و رصد نشانه‌های رفتاری و بالینی.\n\n"
                    "**گام ۵: اتانازی اخلاقی و نمونه‌برداری:** اجرای اتانازی بدون درد در پایان دوره، خونگیری جهت سنجش بیومارکرهای سرمی و جداسازی بافت‌های هدف.\n\n"
                    "**گام ۶: ارزیابی‌های هیستوپاتولوژی و مولکولی:** آماده‌سازی مقاطع بافتی، رنگ‌آمیزی H&E و ارزیابی آسیب‌شناسی به شیوه دوسوکور."
                )
            }

        # =====================================================================
        # ARCHETYPE 5: DIAGNOSTIC ACCURACY & BIOMARKERS (STARD 2015)
        # =====================================================================
        elif archetype in ["DIAGNOSTIC_ACCURACY_AND_BIOMARKER", "DIAGNOSTIC"]:
            is_wetlab_diag = (sub_archetype == "wetlab_biomarker")
            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "بیماران مشکوک به بیماری هدف مراجعه‌کننده جهت ارزیابی تشخیصی",
                "authentication": "تعاریف استاندارد تشخیصی و معیارهای بالینی مرجع بر پایه راهنمای بین‌المللی STARD 2015",
                "sampling_strategy": "نمونه‌گیری متوالی (Consecutive Sampling) از بیماران مشکوک واجد شرایط بالینی",
                "target_population": "افراد مشکوک به بیماری پیش از انجام آزمون استاندارد طلایی تشخیصی",
                "governance": "انطباق با بیانیه هلسینکی، اخذ رضایت‌آگاهانه کتبی و کد مصوب کمیته اخلاق زیست‌پزشکی"
            }
            exposure_regimen = {
                "index_test": f"آزمون تشخیصی مورد ارزیابی: {'سنجش بیومارکر یا کیت تشخیصی' if is_wetlab_diag else 'مدل/مقیاس/ابزار تشخیصی'} ({agt1})",
                "reference_standard": f"آزمون استاندارد طلایی مرجع (Gold Standard): {agt2 or 'تشخیص قطعی مرجع بالینی/پاراکلینیک'}",
                "blinding_protocol": "ارزیابی کاملاً مستقل و کورسازی‌شده آزمون شاخص و استاندارد مرجع بدون اطلاع ارزیابان از نتایج یکدیگر"
            }
            assays_and_controls = {
                "diagnostic_kits": {
                    "name": "کیت‌های استاندارد تشخیصی با کد کاتالوگ و مجوز IVD" if is_wetlab_diag else f"ابزار/الگوریتم تشخیصی استاندارد ({agt1}) با پروتکل ثابت ارزیابی",
                    "validation": "کالیبراسیون دوره‌ای و ارزیابی تکرارپذیری روی نمونه‌های مرجع" if is_wetlab_diag else "اعتبارسنجی داخلی/خارجی و پایش پایداری خروجی‌های مدل/مقیاس"
                },
                "bias_mitigation": {
                    "spectrum_bias": "مهار سوگیری طیف با ورود متوالی کلیه افراد مشکوک با شدت‌های مختلف علائم",
                    "verification_bias": "مهار سوگیری راستی‌آزمایی با اجرای آزمون استاندارد طلایی مرجع روی تمام شرکت‌کنندگان بدون استثناء"
                }
            }
            gene_expression_miqe = {
                "guideline": "بیانیه بین‌المللی STARD 2015 برای گزارش‌دهی مطالعات دقت تشخیصی",
                "contingency_table": "ترسیم جدول توافقی ۲ در ۲ (True Positive, False Positive, True Negative, False Negative)",
                "cut_off_optimization": "بهینه‌سازی نقطه برش بر مبنای شاخص یودن (Youden's J Index)"
            }
            stat_ctx = (context or {}).get("statistical_parameters", {}) if isinstance(context, dict) else {}
            bud_res = compute_buderer_sample_size(
                expected_sensitivity=stat_ctx.get("expected_sensitivity", stat_ctx.get("sensitivity")),
                expected_specificity=stat_ctx.get("expected_specificity", stat_ctx.get("specificity")),
                prevalence=stat_ctx.get("prevalence"),
                precision_d=stat_ctx.get("precision_d", stat_ctx.get("d")),
                alpha=float(stat_ctx.get("alpha", 0.05)),
                dropout=float(stat_ctx.get("dropout", 0.0)),
            )
            if bud_res["status"] == "COMPUTED":
                diag_derivation = (
                    f"بر مبنای فرمول بودرر با حساسیت {bud_res['sensitivity']}، ویژگی {bud_res['specificity']}، "
                    f"شیوع {bud_res['prevalence']} و دقت {bud_res['precision_d']}، حجم نمونه نهایی برابر با $N = {bud_res['n_final']}$ تعیین می‌گردد."
                )
                diag_n_label = f"$n = {bud_res['n_final']}$"
            else:
                diag_derivation = (
                    "وضعیت محاسبه حجم نمونه: `SAMPLE_SIZE_REQUIRES_INPUT` — محاسبه فرمول بودرر نیازمند ثبت حساسیت مورد انتظار، "
                    "ویژگی مورد انتظار، شیوع بیماری و دقت برآورد ($d$) از گیت اول یا شواهد مستند است."
                )
                diag_n_label = "`SAMPLE_SIZE_REQUIRES_INPUT`"

            diag_bsl = (context or {}).get("biosafety_level") if isinstance(context, dict) else None
            diag_age_criterion = (context or {}).get("age_range") if isinstance(context, dict) else None
            sample_size_biostatistics = {
                "replicate_structure": "نمونه‌های بالینی مستقل با خوانش موازی آزمون شاخص و استاندارد مرجع",
                "experimental_unit": "هر بیمار مشکوک به عنوان یک واحد تشخیصی مستقل",
                "sample_size_formula_name": "فرمول حجم نمونه بودرر برای مطالعات دقت تشخیصی (Buderer's Formula)",
                "buderer_equation": r"""$$n_{sens} = \frac{Z_{1-\alpha/2}^2 \cdot S_N (1 - S_N)}{L^2 \cdot Prev}$$""",
                "derivation": diag_derivation,
                "computed_result": bud_res,
                "statistical_test": "تحلیل جدول توافقی ۲×۲، استخراج حساسیت، ویژگی، PPV، NPV، نسبت‌های احتمال (LR+/LR-)، منحنی ROC و سطح زیر منحنی (AUC) با ۹۵٪ CI"
            }
            combination_index_rules = {
                "software": "نرم‌افزار آماری MedCalc v20 / SPSS v27 / R v4.3 با پکیج pROC",
                "roc_interpretation": "AUC > 0.90 عالی، 0.80-0.90 خوب، 0.70-0.80 متوسط و < 0.70 ضعیف",
                "youden_index": "نقطه برش بهینه بر مبنای بیشینه مقدار J = Sensitivity + Specificity - 1"
            }
            formatted_sections = {
                13: (
                    f"مطالعه حاضر به صورت مقطعی آینده‌نگر جهت ارزیابی دقت آزمون تشخیصی (Prospective Cross-Sectional Diagnostic Accuracy Study) "
                    f"بر روی {model_specs['model_name']} منطبق با بیانیه بین‌المللی STARD 2015 طراحی شده است. "
                    f"در این پژوهش، ارزش تشخیصی {exposure_regimen['index_test']} در مقایسه با {exposure_regimen['reference_standard']} ارزیابی می‌شود."
                ),
                14: (
                    "مطالعه حاضر یک پژوهش مقطعی آینده‌نگر ارزیابی دقت تشخیصی و بیومارکر (Prospective Cross-Sectional Diagnostic Accuracy Study) "
                    "است که منطبق بر بیانیه بین‌المللی STARD 2015 طراحی گردیده است."
                ),
                15: (
                    f"جامعه پژوهش شامل کلیه بیماران مشکوک به {target_model} مراجعه‌کننده به بیمارستان‌ها و مراکز تشخیصی منتخب می‌باشند.\n\n"
                    f"▪ **چارچوب ساختارمند متدولوژی (STARD Framework):**\n\n"
                    f"| مؤلفه ساختاری | شرح عملیاتی در مطالعه حاضر |\n"
                    f"| :--- | :--- |\n"
                    f"| **جامعه مشکوک (Suspected Patients)** | بیماران با علائم و نشانه‌های بالینی اولیه پیش از اثبات تشخیصی |\n"
                    f"| **آزمون شاخص (Index Test)** | {agt1} (کیت یا بیومارکر مورد ارزیابی با نقطه برش مشخص) |\n"
                    f"| **استاندارد مرجع (Reference Standard)** | {agt2 or 'استاندارد طلایی مرجع بالینی/پاراکلینیک'} (آزمون استاندارد طلایی قطعی نظیر پاتولوژی، بیوپسی یا تصویربرداری) |\n"
                    f"| **پیامدهای تشخیصی (Diagnostic Endpoints)** | حساسیت، ویژگی، ارزش اخباری مثبت و منفی، نسبت‌های احتمال، سطح زیر منحنی ROC |\n\n"
                    f"نمونه‌گیری به روش متوالی (Consecutive) از میان کلیه مراجعین مشکوک انجام می‌پذیرد."
                ),
                16: (
                    "مراکز جامع خدمات سلامت، آزمایشگاه‌های تشخیصی تخصصی، و درمانگاه‌های سرپایی و بستری بیمارستان‌های منتخب وابسته به دانشگاه علوم پزشکی."
                ),
                17: (
                    f"- وجود علائم یا نشانه‌های بالینی و آزمایشگاهی منطبق بر ظن اولیه به {target_model}.\n"
                    "- عدم آغاز درمان اختصاصی پیش از نمونه‌گیری آزمون شاخص.\n"
                    + (f"- محدوده سنی واجد شرایط ({diag_age_criterion}) و اعلام رضایت آگاهانه کتبی." if diag_age_criterion else "- اعلام رضایت آگاهانه کتبی جهت شرکت در طرح مطابق محدوده سنی بیماری هدف.")
                ),
                18: (
                    ("- ناکافی یا مخدوش بودن نمونه‌های بیولوژیک (همولیز شدید، لخته، یا حجم ناکافی).\n" if is_wetlab_diag else "- نقص یا کیفیت ناکافی داده‌های تصویربرداری/بالینی مانع از ارزیابی آزمون شاخص.\n")
                    + "- عدم امکان اجرای آزمون استاندارد طلایی مرجع به هر علت.\n"
                    "- انصراف بیمار از تکمیل مراحل ارزیابی تشخیصی."
                ),
                19: (
                    (
                        "- کیت‌های تشخیصی استاندارد معتبر دارای تاییدیه CE-IVD یا مرجع غذا و دارو جهت سنجش آزمون شاخص.\n"
                        "- تجهیزات آزمایشگاهی کالیبره‌شده و استاندارد طلایی مرجع.\n"
                        if is_wetlab_diag
                        else f"- سامانه/ابزار ارزیابی آزمون شاخص ({agt1}) و زیرساخت اجرای استاندارد طلایی مرجع ({agt2 or 'تشخیص قطعی'}).\n"
                    )
                    + "- نرم‌افزارهای تخصصی تحلیل آماری تشخیصی MedCalc نسخه ۲۰، SPSS نسخه ۲۷ و پکیج pROC در R."
                ),
                20: (
                    "- اجرای آزمون شاخص و استاندارد مرجع توسط دو تیم آزمایشگاهی کاملاً مستقل و با کورسازی دوطرفه (Blinded Reading).\n"
                    "- کالیبراسیون استاندارد دستگاه‌ها با مواد مرجع تاییدشده (Certified Reference Materials).\n"
                    "- پایش پایداری آنالیت‌ها در فواصل زمانی مختلف پس از نمونه‌برداری و فریز-دیفریز."
                ),
                21: (
                    "- محاسبه ضرایب تغییرات درون‌آزمونی (Intra-assay CV) و بین‌آزمونی (Inter-assay CV) با پذیرش مقادیر زیر ۱۰ درصد.\n"
                    "- محاسبه ضریب توافق کاپای کوهن (Cohen's Kappa >= 0.85) بین ارزیابان مستقل در قرائت نتایج کیفی.\n"
                    "- تکرار آزمون بر روی ۱۰ درصد نمونه‌ها به صورت تصادفی جهت تایید تکرارپذیری آزمون-بازآزمون."
                ),
                22: (
                    "محاسبه حجم نمونه بر مبنای استاندارد بین‌المللی فرمول بودرر (Buderer's Formula) برای مطالعات ارزیابی دقت تشخیصی صورت پذیرفته است:\n\n"
                    f"{sample_size_biostatistics['buderer_equation']}\n\n"
                    f"{sample_size_biostatistics['derivation']}"
                ),
                23: (
                    "- تدوین جدول توافقی ۲×۲ و محاسبه حساسیت (Sensitivity) و ویژگی (Specificity) به همراه فاصله اطمینان ۹۵٪.\n"
                    "- برآورد ارزش اخباری مثبت (PPV) و ارزش اخباری منفی (NPV) و نسبت‌های احتمال مثبت و منفی (LR+ و LR-).\n"
                    "- رسم منحنی مشخصه عملکرد تشخیصی (ROC Curve) و محاسبه سطح زیر منحنی (AUC) با خطای استاندارد و فاصله اطمینان ۹۵٪.\n"
                    "- تعیین نقطه برش بهینه (Optimal Cut-off Point) بر مبنای شاخص یودن (Youden's J = Sensitivity + Specificity - 1).\n"
                    "- مقایسه سطوح زیر منحنی با روش ناپارامتری DeLong در سطح معنی‌داری p < 0.05."
                ),
                24: (
                    "- اخذ کد مصوب از کمیته منطقه‌ای اخلاق در پژوهش‌های زیست‌پزشکی دانشگاه علوم پزشکی.\n"
                    "- اخذ رضایت‌آگاهانه کتبی از کلیه بیماران پیش از نمونه‌گیری یا استفاده از باقیمانده نمونه‌های آزمایشگاهی بالینی.\n"
                    "- کدگذاری محرمانه و بی‌نام نمونه‌ها جهت حفظ حریم خصوصی بیماران.\n"
                    "- انطباق کامل با دستورالعمل‌های بیانیه هلسینکی."
                ),
                25: (
                    (f"- رعایت الزامات ایمنی زیستی ({diag_bsl}) در مواجهه با نمونه‌های بیولوژیک و دفع استاندارد پسماندها." if diag_bsl else "- رعایت پروتکل‌های استاندارد حفاظت داده‌های تشخیصی و ایمنی محیطی متناسب با ماهیت آزمون شاخص (تصویربرداری/داده‌محور/آزمایشگاهی).")
                ),
                26: (
                    "- سوگیری طیف (Spectrum Bias): مهار از طریق ورود متوالی کلیه مراجعین مشکوک با طیف‌های مختلف علائم بالینی.\n"
                    "- سوگیری راستی‌آزمایی (Verification Bias): مهار از طریق الزام به اجرای استاندارد طلایی مرجع روی تمام شرکت‌کنندگان.\n"
                    "- خطاهای پیش‌تحلیلی در جمع‌آوری و نگهداری نمونه‌ها: مهار با دستورالعمل مدون یکپارچه پیش‌آزمایشی (SOP)."
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی مطالعه دقت تشخیصی (Step-by-Step Cohesive Protocol)\n\n"
                    "**گام ۱: تدوین پروتکل و اخذ مجوزها:** طراحی پروتکل منطبق با بیانیه STARD 2015 و اخذ تاییدیه کمیته اخلاق زیست‌پزشکی.\n\n"
                    f"**گام ۲: نمونه‌گیری متوالی از مراجعین مشکوک:** ورود پیوسته و بدون سوگیری بیماران مشکوک واجد شرایط به مطالعه تا سقف حجم نمونه مصوب ({diag_n_label}).\n\n"
                    "**گام ۳: اجرای کورسازی‌شده آزمون شاخص و استاندارد مرجع:** گردآوری داده‌ها/نمونه‌ها با کدگذاری بی‌نام و اجرای مستقل هر دو آزمون توسط ارزیابان بدون اطلاع از نتایج یکدیگر.\n\n"
                    "**گام ۴: ممیزی کیفیت داده‌ها و راستی‌آزمایی:** کنترل کیفی خروجی‌ها و تطبیق کامل با استاندارد مرجع.\n\n"
                    "**گام ۵: ممیزی داده‌ها و کدگشایی:** ثبت نتایج در پایگاه داده دوگانه، رفع مغایرت‌ها و قفل کردن پایگاه داده جهت تحلیل آماری.\n\n"
                    "**گام ۶: تحلیل آماری دقت تشخیصی:** تدوین جدول توافقی ۲×۲، محاسبه حساسیت، ویژگی، PPV، NPV، رسم منحنی ROC و تعیین نقطه برش بهینه بر مبنای شاخص یودن."
                )
            }

        # =====================================================================
        # ARCHETYPE 7: SCOPING REVIEW & EVIDENCE SYNTHESIS (PRISMA-ScR & JBI)
        # =====================================================================
        elif archetype == "SCOPING_REVIEW_AND_EVIDENCE_SYNTHESIS":
            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "پیکره شواهد علمی و مطالعات اولیه منتشرشده در پایگاه‌های معتبر بین‌المللی",
                "authentication": "پروتکل استاندارد PRISMA-ScR (Tricco 2018) و راهنمای نگاشت شواهد موسسه JBI (Peters 2020)",
                "sampling_strategy": "جستجوی جامع چندپایگاهی و غربالگری دوفردی مستقل تا رسیدن به اشباع کامل شواهد (Search Saturation)",
                "target_population": "تمامی مقالات داوری‌شده واجد معیارهای چارچوب PCC (جمعیت، مفهوم، بافتار)",
            }
            exposure_regimen = {
                "screening_protocol": f"ارزیابی و نگاشت شواهد پیرامون {agents_joined} با رویکرد دوفردی کور در نرم‌افزار Rayyan/Covidence",
                "appraisal_policy": "مطابق بند ۱۲ راهنمای رسمی PRISMA-ScR، ارزیابی کمی ریسک سوگیری فردی (RoB-2) به دلیل ماهیت نگاشت شواهد الزامی نیست.",
            }
            assays_and_controls = {
                "primary_extraction": "فرم ساختارمند استخراج داده JBI مبتنی بر ابعاد PCC و شاخص‌های کمی پیامد",
                "reliability_control": "محاسبه ضریب توافق بین داوران (Cohen's Kappa >= 0.80) و حل اختلاف با داور سوم",
            }
            gene_expression_miqe = {
                "guideline": "دستورالعمل بین‌المللی PRISMA-ScR و روش‌شناسی موسسه Joanna Briggs (JBI Manual)",
                "registration": "ثبت پیشینی پروتکل مرور دامنه‌ای در پایگاه Open Science Framework (OSF)",
            }
            sample_size_biostatistics = {
                "replicate_structure": "واحد تحلیل، هر مقاله یا سند علمی واجد شرایط است",
                "sample_size_formula_name": "چارچوب جامعیت جستجوی چندپایگاهی و اشباع شواهد (PRISMA-ScR & JBI Evidence Saturation)",
                "derivation": (
                    "مطابق استانداردهای بین‌المللی PRISMA-ScR و JBI، در مطالعات مرور دامنه‌ای محاسبه حجم نمونه استنباطی با فرمول کوکران، "
                    "تعیین سطح خطای نوع اول یا توان آماری موضوعیت ندارد؛ بلکه جستجوی جامع در حداقل چهار پایگاه داده (PubMed، Scopus، Embase و Web of Science) "
                    "تا دستیابی به اشباع شواهد و غربالگری کلیه رکوردهای منطبق با PCC اجرا می‌گردد."
                ),
                "statistical_test": "ترسیم فلوچارت جریان PRISMA-ScR، سنجش توافق دو داور با ضریب کاپای کوهن و ICC، تحلیل فراوانی و نگاشت مضمونی.",
            }
            combination_index_rules = {
                "software": "Rayyan / Covidence برای غربالگری و نرم‌افزار R (بسته‌های irr و meta) برای خلاصه‌سازی توصیفی",
            }
            formatted_sections = {
                13: (
                    f"طرح حاضر یک مطالعه مرور دامنه‌ای (Scoping Review) و سنتز ساختاریافته شواهد مبتنی بر چک‌لیست استاندارد PRISMA-ScR "
                    f"و چارچوب روش‌شناختی موسسه JBI پیرامون {model_specs['model_name']} است. "
                    f"جستجوی جامع بدون محدودیت تک‌پایگاهی در پایگاه‌های PubMed، Scopus، Web of Science و Embase انجام شده و غربالگری عنوان، چکیده و متن کامل به صورت مستقل توسط دو پژوهشگر صورت می‌پذیرد."
                ),
                14: (
                    "مطالعه ثانویه از نوع مرور دامنه‌ای نظام‌مند و سنتز شواهد (Scoping Review & Evidence Mapping) "
                    "منطبق بر راهنمای رسمی PRISMA-ScR و چارچوب PCC موسسه JBI."
                ),
                15: (
                    f"جامعه پژوهش شامل کلیه مطالعات اولیه علمی و بالینی منتشرشده مرتبط با {model_specs['model_name']} است که از طریق چارچوب جمعیت–مفهوم–بافتار (PCC) دسته‌بندی می‌گردند."
                ),
                16: (
                    "پایگاه‌های الکترونیک نمایه‌سازی علمی بین‌المللی (PubMed/MEDLINE، Embase، Scopus، Web of Science و جستجوی مکمل منابع خاکستری) در مرکز تحقیقات دانشگاه علوم پزشکی."
                ),
                17: (
                    "- انتشار پژوهش‌های اصیل منطبق بر چارچوب سه‌گانه PCC (جمعیت هدف، مفهوم مداخله/ارزیابی، و بافتار مرتبط).\n"
                    "- دسترسی به متن کامل مقاله یا داده‌های کمی کافی جهت پر کردن ماتریس استخراج JBI."
                ),
                18: (
                    "- نامه‌های به سردبیر بدون داده اولیه، سرمقاله‌ها، خلاصه همایش‌های فاقد متن کامل معتبر و مطالعات تکراری همپوشان."
                ),
                19: (
                    "- چک‌لیست ۲۲ گانه رسمی PRISMA-ScR و کاربرگ استاندارد استخراج داده موسسه JBI.\n"
                    "- سامانه غربالگری آنلاین Rayyan یا Covidence و نرم‌افزار مدیریت منابع EndNote.\n"
                    "- نرم‌افزار R جهت محاسبه شاخص توافق بین ارزیاب‌ها (Cohen's Kappa و ICC) و ترسیم نمودارهای نگاشت شواهد."
                ),
                20: (
                    "- اعتبارسنجی استراتژی جستجوی بولین MeSH توسط کتابدار پزشکی و متخصص اپیدمیولوژی بر اساس معیار PRESS.\n"
                    "- آزمون آزمایشی (Pilot Calibration) فرم استخراج JBI بر روی ۱۰ درصد تصادفی از مقالات پیش از استخراج کامل."
                ),
                21: (
                    "- تضمین پایایی غربالگری و استخراج داده‌ها از طریق ارزیابی مستقل توسط دو داور همزمان و دستیابی به ضریب توافق کاپای کوهن بالای ۰.۸۰."
                ),
                22: (
                    "در طراحی مرورهای دامنه‌ای مطابق راهنمای موسسه Joanna Briggs (JBI) و چک‌لیست رسمی PRISMA-ScR، مفهوم حجم نمونه استنباطی یا فرمول کوکران، توان آماری و خطای نوع اول مصداق ندارد. "
                    "معیار کفایت داده در این پژوهش، **اشباع شواهد و جامعیت جستجو (PRISMA-ScR Search Saturation)** در حداقل چهار پایگاه علمی معتبر به صورت همزمان تا بازیابی کامل شواهد مرتبط با PCC است."
                ),
                23: (
                    "تحلیل داده‌ها شامل گزارش جریان انتخاب مقالات با نمودار PRISMA-ScR، سنجش قابلیت اعتماد بین داوران با ضریب کاپای کوهن (Cohen's Kappa) و ضریب همبستگی درون‌طبقه‌ای (ICC)، "
                    "و جدول‌بندی توصیفی و نگاشت مضمونی ویژگی‌های مطالعات در محیط نرم‌افزار R انجام می‌شود."
                ),
                24: (
                    "- ثبت پیشینی پروتکل مرور دامنه‌ای در پایگاه Open Science Framework (OSF)، استناد دقیق و بی‌طرفانه به تمامی مطالعات و اعلام صریح عدم وجود تعارض منافع (بدون مداخله مستقیم بر آزمودنی انسانی یا حیوانی)."
                ),
                25: (
                    "- حفظ امنیت و یکپارچگی پایگاه داده‌های کتاب‌شناختی با پشتیبان‌گیری رمزنگاری‌شده منظم؛ به دلیل ماهیت ثانویه و بدون مداخله بیولوژیک پژوهش، الزامات ایمنی زیستی آزمایشگاهی (BSL) موضوعیت ندارد."
                ),
                26: (
                    "- ناهمگونی تعاریف پیامد در مطالعات اولیه و احتمال سوگیری انتشار (Publication Bias): مهار با جستجوی دامنه‌ای منابع خاکستری، جداسازی گزارش شواهد مستقیم از موازی و ثبت شفاف محدودیت‌های نگاشت."
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی مرور دامنه‌ای (PRISMA-ScR & JBI Protocol)\n\n"
                    "**گام ۱: ثبت پروتکل و طراحی استراتژی جستجو:** نهایی‌سازی چارچوب PCC و تدوین عبارت‌های بولین استانداردشده در پایگاه‌های PubMed، Scopus، Embase و Web of Science.\n\n"
                    "**گام ۲: غربالگری دوفردی کور عنوان و چکیده:** انتقال رکوردها، حذف موارد تکراری و غربالگری مستقل توسط دو پژوهشگر در بستر Rayyan.\n\n"
                    "**گام ۳: ارزیابی متن کامل و سنجش توافق:** بررسی متون کامل منطبق با معیارهای ورود و خروج و محاسبه ضریب توافق کاپای کوهن (Cohen's Kappa >= 0.80).\n\n"
                    "**گام ۴: استخراج ساختاریافته داده‌ها (JBI Data Charting):** کالیبراسیون ماتریس استخراج بر روی ۱۰ درصد تصادفی از مقالات و تکمیل استخراج اطلاعات جمعیت، مداخله، روش‌شناسی و پیامدها.\n\n"
                    "**گام ۵: سنتز توصیفی و تدوین گزارش PRISMA-ScR:** تحلیل شکاف‌های دانشی، ترسیم جداول نگاشت و تدوین فلوچارت نهایی استاندارد."
                ),
            }

        # =====================================================================
        # ARCHETYPE 8: USABILITY & DIGITAL HEALTH (NIELSEN-LANDAUER & SUS)
        # =====================================================================
        elif archetype == "USABILITY_AND_DIGITAL_HEALTH":
            u_L = stat_ctx.get("discovery_rate_L", proto_params.get("discovery_rate_L"))
            u_evals = stat_ctx.get("evaluators_n", proto_params.get("evaluators_n"))
            u_sus_n = stat_ctx.get("sus_sample_n", proto_params.get("sus_sample_n"))
            u_cronbach = proto_params.get("cronbach_min")
            u_sus_thresh = proto_params.get("sus_threshold")
            for k, v in [
                ("statistical_parameters.discovery_rate_L", u_L),
                ("statistical_parameters.evaluators_n", u_evals),
                ("statistical_parameters.sus_sample_n", u_sus_n),
            ]:
                if v is None:
                    missing_protocol_inputs.append(k)

            has_nielsen_params = (u_L is not None and u_evals is not None)
            if has_nielsen_params:
                p_n = round((1.0 - (1.0 - float(u_L)) ** int(u_evals)) * 100.0, 1)
                nielsen_eq = rf"$$P(n) = 1 - (1 - L)^n \quad (L = {u_L} \implies P({u_evals}) = {p_n}\%)$$"
                nielsen_deriv = (
                    f"بر مبنای مدل کشف خطای کاربردپذیری نیلسن-لاندائر با نرخ کشف L = {u_L} به ازای هر کاربر، تعداد {u_evals} ارزیاب تخصصی حدود {p_n} درصد اشکالات رابط کاربری را شناسایی می‌نمایند."
                    + (f" همچنین برای سنجش کمی پرسشنامه SUS تعداد {u_sus_n} کاربر نهایی وارد مطالعه می‌شوند." if u_sus_n else " تعداد نمونه کمی SUS نیازمند ثبت در گیت اول است.")
                )
            else:
                nielsen_eq = r"$$P(n) = 1 - (1 - L)^n$$"
                nielsen_deriv = (
                    "وضعیت محاسبه حجم نمونه: `SAMPLE_SIZE_REQUIRES_INPUT` — تعیین تعداد ارزیاب‌های اکتشافی ($n$)، نرخ کشف ($L$) و حجم نمونه کمی پرسشنامه SUS نیازمند ثبت در گیت اول است."
                )

            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "کاربران نهایی و متخصصان سلامت دیجیتال استفاده‌کننده از سامانه",
                "authentication": "ارزیابی اکتشافی نیلسن (Nielsen Heuristics) و نسخه فارسی معتبرشده مقیاس کاربردپذیری سیستم (SUS)",
                "sampling_strategy": "نمونه‌گیری هدفمند از کاربران بالینی و کارشناسان رابط کاربری برای آزمون کشف خطا و تکمیل تکالیف استاندارد",
                "target_population": "کاربران هدف سامانه دیجیتال سلامت و متخصصان ارزیابی رابط کاربری",
            }
            exposure_regimen = {
                "intervention_platform": f"ارزیابی نسخه تعاملی سامانه/ابزار {agt1} تحت سناریوهای استاندارد بالینی",
            }
            assays_and_controls = {
                "primary_metric": "نمره کلی System Usability Scale (SUS 0-100)، نرخ تکمیل موفق تکلیف و تعداد خطاهای اکتشافی",
            }
            gene_expression_miqe = {
                "guideline": "استاندارد بین‌المللی ISO 9241-11 و مدل کشف خطای نیلسن-لاندائر",
            }
            sample_size_biostatistics = {
                "replicate_structure": "هر شرکت‌کننده ارزیابی‌شده به عنوان واحد مشاهده مستقل",
                "sample_size_formula_name": "مدل ریاضی نیلسن-لاندائر P(n) = 1 - (1 - L)^n و نمونه کمی SUS",
                "chow_equation": nielsen_eq,
                "derivation": nielsen_deriv,
                "statistical_test": "آمار توصیفی میانگین و انحراف معیار نمره SUS، درصد تکمیل تکالیف، زمان انجام تکلیف و رتبه‌بندی شدت اشکالات اکتشافی.",
            }
            combination_index_rules = {"software": "SPSS / R Statistical Environment"}
            eval_label = f"{u_evals} خبره" if u_evals is not None else "تعداد ارزیاب مصوب گیت اول"
            sus_label = f"{u_sus_n} کاربر هدف" if u_sus_n is not None else "تعداد کاربران مصوب گیت اول"
            cronbach_label = f"آلفای کرونباخ بالاتر از {u_cronbach}" if u_cronbach is not None else "ضریب آلفای کرونباخ مطابق پروتکل مصوب"
            sus_thresh_label = f"آستانه پذیرش {u_sus_thresh}" if u_sus_thresh is not None else "آستانه پذیرش مصوب"
            formatted_sections = {
                13: (
                    f"پژوهش حاضر یک مطالعه کاربردی-ارزیابی کاربردپذیری و سلامت دیجیتال (Usability & Digital Health Evaluation Study) پیرامون {model_specs['model_name']} است که با رویکرد ترکیبی کشف اشکالات رابط کاربری نیلسن و سنجش کمی مقیاس استاندارد SUS اجرا می‌شود."
                ),
                14: "مطالعه ارزیابی کاربردپذیری و طراحی کاربرمحور (Usability Evaluation Study — ISO 9241-11 / Nielsen-Landauer & SUS).",
                15: f"جامعه پژوهش شامل کاربران هدف و کارشناسان استفاده از {model_specs['model_name']} در مراکز درمانی و آموزشی منتخب است.",
                16: "بخش‌های بالینی و آزمایشگاه انفورماتیک پزشکی دانشگاه علوم پزشکی.",
                17: "- کاربران فعال واجد تجربه کار با سامانه‌های سلامت دیجیتال و امضای رضایت‌نامه آگاهانه.",
                18: "- عدم تکمیل سناریوهای آزمون تکلیف‌محور مطابق حد آستانه پروتکل یا انصراف داوطلبانه.",
                19: "- چک‌لیست ۱۰ اصل اکتشافی نیلسن، کاربرگ ثبت زمان/نرخ موفقیت تکالیف (Think-Aloud Protocol) و پرسشنامه استاندارد ۱۰ ماده‌ای SUS.",
                20: "- روایی محتوایی و ترجمه بومی‌سازی‌شده سناریوهای کاربردپذیری و پرسشنامه SUS با تایید خبرگان انفورماتیک پزشکی.",
                21: f"- پایایی همسانی درونی پرسشنامه SUS با {cronbach_label} و همسویی ارزیاب‌های اکتشافی.",
                22: f"{nielsen_eq}\n\n{nielsen_deriv}",
                23: (
                    f"تحلیل داده‌ها شامل محاسبه میانگین نمره SUS در مقیاس ۰ تا ۱۰۰ ({sus_thresh_label})، درصد تکمیل موفق تکلیف (Task Completion Rate)، "
                    "زمان میانگین اجرا، و دسته‌بندی شدت خطاهای اکتشافی نیلسن از ۰ تا ۴ در محیط نرم‌افزار SPSS/R انجام می‌گردد."
                ),
                24: "- اخذ رضایت آگاهانه از کاربران، حفظ محرمانگی تله‌متری تعامل و حذف کامل اطلاعات هویتی بیماران از محیط آزمون.",
                25: "- پیاده‌سازی استانداردهای امنیت سایبری و رمزنگاری داده‌های تله‌متری آزمون بر روی سرور امن دانشگاهی.",
                26: "- احتمال سوگیری آشنایی قبلی کاربران با ابزارهای مشابه: مهار با تخصیص وظایف استاندارد هم‌تراز و ارائه آموزش اولیه یکسان.",
                27: (
                    "### پروتکل گام‌به‌گام ارزیابی کاربردپذیری (Nielsen-Landauer & SUS)\n\n"
                    f"**گام ۱: طراحی سناریوهای بالینی و آزمون اکتشافی:** ارزیابی محیط سامانه بر مبنای ۱۰ اصل نیلسن توسط {eval_label}.\n\n"
                    f"**گام ۲: اجرای آزمون تکلیف‌محور با کاربران نهایی (Think-Aloud):** ثبت دقیق زمان تکمیل، نرخ خطا و نرخ موفقیت در {sus_label}.\n\n"
                    "**گام ۳: تکمیل مقیاس SUS و تحلیل آمار توصیفی:** محاسبه نمره نهایی کاربردپذیری و اولویت‌بندی اصلاحات رابط کاربری."
                ),
            }

        # =====================================================================
        # FALLBACK FOR UNKNOWN / GENERAL ARCHETYPE (NO CELL-CULTURE CONTAMINATION)
        # =====================================================================
        elif archetype == "UNKNOWN_STUDY_ARCHETYPE":
            model_specs = {"model_name": target_model, "authentication": "شیوه‌نامه پژوهشیار دانشگاه علوم پزشکی"}
            exposure_regimen = {"protocol": f"ارزیابی مداخله یا متغیر {agt1} با روش‌شناسی استاندارد"}
            assays_and_controls = {"control": "تعبیه گروه شاهد یا مقایسه متناسب با نوع مطالعه"}
            gene_expression_miqe = {"guideline": "اصول گزارش‌دهی استاندارد متناسب با طراحی مطالعه"}
            sample_size_biostatistics = {"sample_size_formula_name": "نیاز به تعیین صریح نوع مطالعه جهت انتخاب فرمول حجم نمونه", "derivation": "فرمول حجم نمونه بر اساس طراحی نهایی تاییدشده در گیت اول تعیین می‌گردد.", "statistical_test": "تحلیل توصیفی و استنباطی متناسب با مقیاس متغیرها"}
            combination_index_rules = {"software": "R / SPSS"}
            formatted_sections = {}

        # =====================================================================
        # ARCHETYPE 8B: NARRATIVE REVIEW (SANRA 2019)
        # =====================================================================
        elif archetype == "NARRATIVE_REVIEW_SANRA":
            model_specs = {
                "model_name": target_model if target_model != "Standard Biological / Cellular Model" else "پیکره مقالات علمی و مرورهای بالینی مرتبط در پایگاه‌های معتبر",
                "authentication": "مقیاس استاندارد ارزیابی کیفیت مرورهای روایتی (SANRA 2019)",
                "sampling_strategy": "جستجوی هدفمند و شفاف در پایگاه‌های PubMed، Scopus، Embase و Web of Science تا اشباع مفهومی ادبیات",
                "target_population": "مقالات اصیل و مرورهای مرجع مرتبط با پرسش پژوهش",
            }
            exposure_regimen = {
                "search_strategy": f"استراتژی جستجوی بولین و کلیدواژه‌های MeSH پیرامون {agents_joined} با ثبت بازه زمانی و معیارهای ورود/خروج مقالات",
                "synthesis_framework": "چارچوب سنتز کیفی و ماتریس مقایسه تطبیقی مطالعات منطبق بر ۶ محور SANRA",
            }
            assays_and_controls = {
                "bias_control": "پرهیز از سوگیری انتخاب مقاله، پوشش متوازن دیدگاه‌های متعارض و شفافیت معیارهای گزینش متون",
            }
            gene_expression_miqe = {
                "guideline": "استاندارد بین‌المللی SANRA (Scale for the Assessment of Narrative Review Articles)",
            }
            sample_size_biostatistics = {
                "replicate_structure": "واحد تحلیل، هر مقاله یا سند علمی واجد شرایط است",
                "sample_size_formula_name": "استراتژی انتخاب شواهد و اشباع مفهومی ادبیات (SANRA Literature Saturation)",
                "derivation": (
                    "در مطالعات مرور روایتی (Narrative Review)، محاسبه حجم نمونه آماری (کوکران، مید یا توان آزمون) موضوعیت ندارد؛ "
                    "کفایت شواهد بر اساس استراتژی شفاف انتخاب متون و دستیابی به اشباع مفهومی دیدگاه‌های همسو و متعارض تعیین می‌شود."
                ),
                "statistical_test": "سنتز نقلی، جدول‌بندی تطبیقی یافته‌ها و ماتریس مقایسه مطالعات (Study Comparison Matrix)",
            }
            combination_index_rules = {"software": "EndNote / Rayyan برای مدیریت منابع و ماتریس مقایسه متون"}
            formatted_sections = {
                13: f"طرح حاضر یک مطالعه مرور روایتی علمی (Narrative Review) مبتنی بر استاندارد SANRA پیرامون {model_specs['model_name']} است.",
                14: "مطالعه ثانویه از نوع مرور روایتی (Narrative Review — SANRA 2019 Guideline).",
                15: f"پیکره مطالعات علمی منتشرشده در پایگاه‌های PubMed، Scopus و Web of Science مرتبط با {model_specs['model_name']}.",
                16: "پایگاه‌های نمایه‌سازی بین‌المللی در مرکز تحقیقات دانشگاه علوم پزشکی.",
                17: "- مقالات داوری‌شده اصیل و مرجع مرتبط با کلیدواژه‌های MeSH پژوهش در بازه زمانی تعریف‌شده.",
                18: "- مقالات فاقد داده قابل اتکا، سرمقاله‌های بدون شواهد و متون تکراری.",
                19: "- کاربرگ ساختارمند استخراج داده، ماتریس مقایسه مطالعات و چک‌لیست ۶ گانه SANRA.",
                20: "- ارزیابی اعتبار جستجو و شفافیت معیارهای ورود متون توسط دو پژوهشگر مستقل.",
                21: "- مستندسازی کامل استراتژی جستجو و ثبت دلایل شمول یا حذف مقالات جهت تکرارپذیری.",
                22: "در مطالعات مرور روایتی مطابق استاندارد SANRA، فرمول‌های حجم نمونه انسانی، حیوانی یا سلولی کاربرد ندارد؛ معیار کفایت داده، استراتژی انتخاب شواهد و اشباع مفهومی ادبیات در پایگاه‌های علمی مرجع است.",
                23: "روش سنتز نقلی و ماتریس مقایسه مطالعات (Study Comparison Matrix) با تفکیک شواهد همسو و متعارض بدون تحمیل آزمون‌های پارامتری نامرتبط.",
                24: "- استناد دقیق، پرهیز از تحریف یافته‌ها و اعلام شفاف نبود تعارض منافع.",
                25: "- حفاظت از پایگاه داده کتاب‌شناختی با پشتیبان‌گیری رمزنگاری‌شده (بدون مداخله زیستی/آزمایشگاهی).",
                26: "- سوگیری انتخاب مقاله، سوگیری انتشار، عدم شفافیت استراتژی جستجو و پوشش ناقص دیدگاه‌های متعارض: مهار با گزارش کامل رشته‌های جستجو و چک‌لیست SANRA.",
                27: "### پروتکل گام‌به‌گام مرور روایتی (SANRA)\n\n**گام ۱:** تدوین پرسش پژوهش و کلیدواژه‌های MeSH.\n\n**گام ۲:** جستجوی شفاف در PubMed/Scopus/WoS.\n\n**گام ۳:** غربالگری و تشکیل ماتریس مقایسه مطالعات.\n\n**گام ۴:** سنتز نقلی متوازن دیدگاه‌های همسو و متعارض مطابق چک‌لیست SANRA.",
            }

        # =====================================================================
        # ARCHETYPE 6: IN VITRO MOLECULAR & CELLULAR COMBINATION
        # =====================================================================
        elif archetype == "IN_VITRO_CELLULAR_COMBINATION":
            resolved_medium = resolve_cell_line_medium(target_model)
            passage_range = str(proto_params.get("passage_range") or ctx_dict.get("passage_range") or "پاساژهای ۳ تا ۱۰")
            # 1. Target Model & Culture Specs (GCCP-compliant)
            medium_verified = (resolved_medium != "REQUIRES_VERIFIED_CULTURE_MEDIUM")
            if not medium_verified:
                missing_protocol_inputs.append("culture_medium")
            model_specs = {
                "model_name": target_model,
                "authentication": "احراز هویت ژنتیکی پروفایل STR (Short Tandem Repeat) و غربالگری منفی مایکوپلاسما با PCR",
                "medium": (
                    f"محیط کشت {resolved_medium} غنی‌شده با ۱۰٪ سرم جنین گاوی (FBS غیرفعال‌شده با حرارت) و ۱٪ پنی‌سیلین-استرپتومایسین"
                    if medium_verified
                    else "محیط کشت استاندارد اختصاصی رده سلولی (نیازمند تایید و درج نام دقیق محیط پایه از شناسنامه ATCC)"
                ),
                "culture_medium_warning": None if medium_verified else "UNREGISTERED_CELL_LINE_MEDIUM",
                "incubation": "دمای ۳۷ درجه سانتی‌گراد، اتمسفر مرطوب با رطوبت نسبی >۹۵٪ و ۵٪ دی‌اکسید کربن (CO2)",
                "passaging": f"استفاده از سلول‌ها در فاز رشد لگاریتمی ({passage_range}) با تراکم تلاقی (Confluency) زیر ۸۰ درصد"
            }

            raw_num_groups = ctx_dict.get("num_groups") or stat_ctx.get("num_groups") or stat_ctx.get("groups")
            raw_n_bio = stat_ctx.get("n_bio") or stat_ctx.get("replicates")
            if raw_num_groups is None:
                missing_protocol_inputs.append("statistical_parameters.num_groups")
            if raw_n_bio is None:
                missing_protocol_inputs.append("statistical_parameters.n_bio")
            spec_num_groups = int(raw_num_groups) if raw_num_groups is not None else None

            # 2. Exposure Regimen & Dosing Matrix
            groups_label = f"{spec_num_groups} گروه آزمایشی" if spec_num_groups is not None else "گروه‌های آزمایشی مصوب گیت اول"
            exposure_regimen = {
                "num_groups": spec_num_groups,
                "monotherapy_screening": "غربالگری تک‌دارویی در دامنه لگاریتمی برای تعیین غلظت مهار ۵۰٪ رشد (IC50) در بازه‌های زمانی ۲۴، ۴۸ و ۷۲ ساعت",
                "combination_matrix": f"طراحی فاکتوریل با {groups_label} (شامل کنترل حلال، سطوح تک‌دارویی و غلظت‌های ترکیبی بر مبنای مضارب IC50)",
                "vehicle_control": "غلظت نهایی حلال ناقل (DMSO یا آب مقطر استریل) اکیداً کمتر از ۰.۱ درصد حجمی (v/v)"
            }

            # 3. Assays & Assay Interference Controls (GCCP & Biphasic Redox)
            assays_and_controls = {
                "viability_assay": {
                    "name": "سنجش زیست‌پذیری سلولی بر پایه MTT / CCK-8",
                    "seeding_density": "۵۰۰۰ الی ۱۰۰۰۰ سلول در هر چاهک پلیت ۹۶ خانه‌ای",
                    "spectrophotometry": "قرائت جذب نوری در طول موج ۵۷۰ نانومتر با کسر طول موج مرجع ۶۳۰ نانومتر (Differential Wavelength)",
                    "interference_control": "تعبیه کنترل بلانک بدون سلول (Cell-Free Blank) حاوی ماده و محیط کشت بدون سلول جهت حذف احیای شیمیایی مستقیم تترازولیوم"
                },
                "apoptosis_assay": {
                    "name": "فلوسایتومتری آپوپتوز با رنگ‌آمیزی دوگانه Annexin V-FITC / PI",
                    "instrument": "دستگاه فلوسایتومتر با لیزر ۴۸۸ نانومتر و آنالیز حداقل ۱۰،۰۰۰ رخداد سلولی در هر نمونه",
                    "differentiation": "تفکیک سلول‌های زنده (Annexin-/PI-)، آپوپتوز اولیه (Annexin+/PI-)، آپوپتوز پیشرفته (Annexin+/PI+) و نکروز (Annexin-/PI+)"
                },
                "clonogenic_assay": {
                    "name": "آزمون تشکیل کلونی (Colony Formation Assay)",
                    "seeding_density": "۵۰۰ تا ۱۰۰۰ سلول در هر چاهک پلیت ۶ خانه‌ای به مدت ۱۰ تا ۱۴ روز",
                    "fixation_staining": "تثبیت با متانول و رنگ‌آمیزی با کریستال ویوله ۰.۵٪؛ شمارش کلونی‌های واجد بیش از ۵۰ سلول"
                }
            }

            # 4. Gene Expression Rigor (MIQE Guidelines)
            gene_expression_miqe = {
                "guideline": "دستورالعمل بین‌المللی MIQE برای سنجش‌های Real-Time RT-qPCR",
                "rna_quality": "استخراج RNA با کیت ستونی استاندارد، سنجش نسبت A260/A280 در بازه ۱.۸ الی ۲.۰ و شاخص یکپارچگی RNA (RIN >= 7.0)",
                "dnase_treatment": "تیمار با DNase I عاری از RNase جهت حذف DNA ژنومی باقیمانده",
                "controls": "تعبیه کنترل عدم رونویسی معکوس (No-RT Control) و کنترل منفی بدون الگو (No-Template Control: NTC)",
                "dual_reference_genes": "استفاده همزمان از دو ژن مرجع داخلی پایدار (GAPDH و ACTB) با اعتبارسنجی پایداری بیان در تیمارها",
                "quantification_method": "کمی‌سازی نسبی بیان با روش ۲ به توان منفی دلتا دلتا Ct ($2^{-\\Delta\\Delta C_t}$)"
            }

            # 5. Sample Size & Biostatistical Rigor (Mead's Resource Equation + Real ANOVA Power)
            n_bio = int(raw_n_bio) if raw_n_bio is not None else None
            effect_size_f = stat_ctx.get("effect_size_f")
            if spec_num_groups is not None and n_bio is not None:
                total_units = spec_num_groups * n_bio
                block_df = int(stat_ctx.get("block_df", max(0, n_bio - 1)))
                mead_res = compute_mead_error_df(total_units=total_units, num_treatments=spec_num_groups, block_df=block_df)
                anova_res = compute_anova_power_and_n(
                    num_groups=spec_num_groups,
                    effect_size_f=float(effect_size_f) if effect_size_f is not None else None,
                    alpha=float(stat_ctx.get("alpha", 0.05)),
                    target_power=float(stat_ctx.get("power", 0.80)),
                    n_total=total_units,
                )
            else:
                total_units = None
                block_df = None
                mead_res = {"status": "SAMPLE_SIZE_REQUIRES_INPUT", "error_df": None, "formula": "SAMPLE_SIZE_REQUIRES_INPUT"}
                anova_res = {"status": "SAMPLE_SIZE_REQUIRES_INPUT"}

            biostats_num_groups = spec_num_groups
            assert exposure_regimen["num_groups"] == biostats_num_groups, (
                f"Group count mismatch: exposure_regimen={exposure_regimen['num_groups']} vs biostats={biostats_num_groups}"
            )
            if anova_res.get("status") == "COMPUTED":
                power_pct = round(anova_res["achieved_power"] * 100.0, 2)
                power_text = (
                    f"تحلیل واقعی توان آماری آنالیز واریانس یک‌طرفه (F-test ANOVA) برای $k = {spec_num_groups}$ گروه و $N = {total_units}$ واحد تجربی "
                    f"با اندازه اثر $f = {effect_size_f}$ در سطح $\\alpha = {anova_res['alpha']}$، توان محقق‌شده برابر با **{power_pct}%** "
                    f"(حداقل N مورد نیاز برای توان ۸۰٪: {anova_res['required_n_for_target_power']}) محاسبه گردید."
                )
            else:
                power_text = (
                    "وضعیت محاسبه توان آماری: `SAMPLE_SIZE_REQUIRES_INPUT` — محاسبه دقیق توان آزمون مستلزم ثبت تعداد گروه‌ها، تعداد تکرارهای بیولوژیکی و اندازه اثر ($f$) "
                    "در گیت اول است."
                )

            n_bio_label = f"{n_bio}" if n_bio is not None else "مصوب گیت اول"
            mead_derivation_text = (
                "وضعیت محاسبه معادله مید: `SAMPLE_SIZE_REQUIRES_INPUT` — نیازمند ثبت تعداد گروه‌ها و تکرارهای بیولوژیکی در گیت اول."
                if total_units is None
                else (
                    (
                        f"در این رابطه $N = {spec_num_groups} \\times {n_bio} = {total_units}$ کل واحدهای تجربی مستقل، "
                        f"$B = {block_df}$ درجات آزادی اثر بلوک‌بندی و $T - 1 = {spec_num_groups - 1}$ درجات آزادی تیمارها است. "
                        f"در نتیجه درجات آزادی خطای آزمون برابر با ${mead_res['formula']}$ محاسبه می‌شود ({mead_res['status']})."
                    )
                    if (mead_res.get("error_df") or 0) <= 20
                    else (
                        f"به دلیل تعدد گروه‌های دوز-پاسخ ($k = {spec_num_groups}$، $N = {total_units}$، $E = {mead_res['error_df']} > 20$)، "
                        f"تعیین کفایت حجم نمونه بر مبنای تحلیل توان آنالیز واریانس فاکتوریل (ANOVA Power Analysis) انجام می‌شود."
                    )
                )
            )
            sample_size_biostatistics = {
                "num_groups": biostats_num_groups,
                "replicate_structure": f"{n_bio_label} تکرار بیولوژیکی مستقل در روزها و پاساژهای سلولی مجزا (n = {n_bio_label} Biological Replicates)، هر یک با ۳ تکرار تکنیکی درون‌پلیتی",
                "experimental_unit": "میانگین تکرارهای تکنیکی درون‌پلیتی به عنوان ۱ واحد تجربی مستقل در تحلیل آماری وارد می‌شود (اجتناب از خطای شبه‌تکرار Pseudo-Replication Fallacy)",
                "sample_size_formula_name": "معادله تخصیص منابع مید (Mead's Resource Equation) و محاسبه توان آنالیز واریانس",
                "mead_equation": r"$$E = (N - 1) - B - (T - 1)$$",
                "mead_derivation": mead_derivation_text,
                "factorial_power_calculation": power_text,
                "mead_result": mead_res,
                "anova_result": anova_res,
                "statistical_test": "آنالیز واریانس دوطرفه فاکتوریل (Two-Way Factorial ANOVA with interaction) همراه با آزمون تعقیبی توکی (Tukey HSD)"
            }

            # 6. Harmonized Combination Index Rules (Chou-Talalay 2006)
            combination_index_rules = {
                "software": "نرم‌افزار رسمی CompuSyn / CalcuSyn بر پایه قضیه میانه-اثر چو",
                "synergism": "CI < 0.9 (هم‌افزایی فارماکولوژیک معنادار)",
                "additive": "0.9 <= CI <= 1.1 (اثر تجمعی یا جمع‌پذیر)",
                "antagonism": "CI > 1.1 (تضاد یا اثر آنتاگونیستی)"
            }

            # Formatted Persian texts for canonical sections
            formatted_sections = {
                13: (
                    f"مطالعه حاضر به صورت تجربی-آزمایشگاهی (In Vitro) بر روی رده سلولی {target_model} طراحی شده است. "
                    f"پس از احراز هویت سلولی و کشت در {model_specs['medium']}، سلول‌ها با غلظت‌های لگاریتمی "
                    f"مداخلات ({agents_joined}) به صورت منفرد و ترکیبی در فواصل زمانی ۲۴، ۴۸ و ۷۲ ساعت مواجهه داده می‌شوند. "
                    f"زیست‌پذیری سلولی با سنجش MTT، مرگ برنامه‌ریزی‌شده با فلوسایتومتری Annexin V/PI، پتانسیل کلونوژنیک با آزمون تشکیل کلونی "
                    f"و بیان نشانگرهای آپوپتوزی با RT-qPCR ارزیابی خواهد شد."
                ),
                14: (
                    "مطالعه تجربی آزمایشگاهی در شرایط برون‌تن (In Vitro Experimental Study) منطبق با اصول راهنمای عملکرد خوب کشت سلولی (OECD GCCP) و استانداردهای بازتولیدپذیری ToxRTool."
                ),
                15: (
                    f"مدل سلولی هدف شامل {target_model} و رده سلولی نرمال کنترلی هم‌بافت جهت محاسبه شاخص انتخاب‌پذیری (Selectivity Index: SI) می‌باشد.\n\n"
                    f"▪ **چارچوب ساختارمند متدولوژی (In Vitro PECO Framework):**\n\n"
                    f"| مؤلفه ساختاری | شرح عملیاتی در مطالعه حاضر |\n"
                    f"| :--- | :--- |\n"
                    f"| **P (Population/Model)** | {target_model} تهیه شده از بانک‌های معتبر زیستی با احراز هویت ژنتیکی (STR profiling) |\n"
                    f"| **E (Exposure)** | مواجهه غلظت‌سنجی‌شده و زمان‌بندی‌شده با {agents_joined} با خلوص تحلیلی بالای ۹۸٪ |\n"
                    f"| **C (Comparator)** | گروه دست‌نخورده، کنترل منفی حلال ناقل (DMSO < 0.1%) و کنترل بدون سلول (Cell-Free Blank) |\n"
                    f"| **O (Outcomes)** | درصد زیست‌پذیری سلولی (IC50){'، شاخص ترکیب (CI)' if len(interventions) >= 2 else ''}، درصد آپوپتوز و بیان نسبی ژن‌های تنظیمی |\n\n"
                    f"سلول‌ها پس از احراز سلامت و عاری بودن از آلودگی مایکوپلاسما در {passage_range} وارد آزمایش‌ها می‌گردند."
                ),
                16: (
                    "آزمایشگاه تحقیقات سلولی و مولکولی و آزمایشگاه جامع تحقیقاتی دانشکده علوم پزشکی."
                ),
                17: (
                    "- احراز هویت ژنتیکی رده سلولی بر مبنای پروفایل STR مطابق شناسنامه استاندارد بانک سلولی.\n"
                    "- عدم وجود هرگونه آلودگی باکتریایی، قارچی و آلودگی نهفته با مایکوپلاسما (تایید با تست PCR اختصاصی).\n"
                    f"- محدوده پاساژ سلولی استاندارد ({passage_range} پس از یخ‌گشایی).\n"
                    "- زیست‌پذیری اولیه بالای ۹۰ درصد در زمان پاساژ و شروع تیمار."
                ),
                18: (
                    "- شناسایی آلودگی مایکوپلاسما یا عفونت‌های میکروبی در هر مرحله از کشت.\n"
                    f"- خروج از محدوده پاساژ مجاز ({passage_range}) یا بروز رانش ژنتیکی و تغییرات مورفولوژیک محسوس.\n"
                    "- زیست‌پذیری اولیه سلول‌ها کمتر از ۹۰ درصد پیش از شروع مواجهه با داروها.\n"
                    "- انحراف دمایی یا قطعی CO2 انکوباتور بیش از بازه زمانی مجاز استاندارد."
                ),
                19: (
                    "- دستگاه الایزا ریدر (Microplate Spectrophotometer) با قابلیت قرائت طول موج ۵۷۰ و ۶۳۰ نانومتر.\n"
                    "- دستگاه فلوسایتومتر مجهز به لیزر ۴۸۸ نانومتر جهت تفکیک مراحل آپوپتوز.\n"
                    "- سیستم Real-Time PCR جهت کمی‌سازی بیان ژن‌ها.\n"
                    "- انکوباتور CO2 با کنترل دقیق رطوبت و دما و هود لامینار کلاس II.\n"
                    + (
                        "- نرم‌افزارهای تحلیلی CompuSyn (جهت محاسبه CI) و GraphPad Prism / SPSS (جهت آزمون‌های آماری)."
                        if len(interventions) >= 2
                        else "- نرم‌افزارهای تحلیلی GraphPad Prism / SPSS جهت آزمون‌های آماری و رسم منحنی دوز-پاسخ."
                    )
                ),
                20: (
                    "- کالیبراسیون دوره‌ای دستگاه الایزا ریدر با فیلترهای استاندارد مرجع فتومتریک.\n"
                    "- تنظیم ولتاژ و جبران‌سازی طیفی (Color Compensation) فلوسایتومتر با کنترل‌های تک‌رنگ Annexin V و PI.\n"
                    "- ارزیابی راندمان واکنش PCR (Amplification Efficiency) با رسم منحنی استاندارد و پذیرش راندمان بین ۹۰ تا ۱۱۰ درصد.\n"
                    "- تطابق با دستورالعمل‌های بین‌المللی OECD GCCP و استانداردهای MIQE."
                ),
                21: (
                    f"- انجام کلیه آزمون‌ها در {n_bio_label} تکرار بیولوژیکی مستقل در روزها و پاساژهای سلولی مجزا.\n"
                    "- لحاظ نمودن تکرارهای تکنیکی درون هر پلیت به منظور به حداقل رساندن خطای پیپتینگ.\n"
                    "- پایش ضریب تغییرات درون‌آزمونی (Intra-assay CV) و بین‌آزمونی (Inter-assay CV) و پذیرش نتایج صرفاً با CV کمتر از ۱۰٪."
                ),
                22: (
                    "تعیین حجم نمونه بر اساس استانداردهای بین‌المللی تکرارهای زیستی مستقل، معادله تخصیص منابع فستینگ و مید "
                    "(Mead's Resource Equation; Festing, 2006) و محاسبه توان آنالیز واریانس صورت پذیرفته است:\n\n"
                    f"{sample_size_biostatistics['mead_equation']}\n\n"
                    f"{sample_size_biostatistics['mead_derivation']}\n\n"
                    f"{sample_size_biostatistics['factorial_power_calculation']}\n\n"
                    "کلیه تکرارهای تکنیکی درون‌پلیتی (Technical Triplicates) جهت ممانعت از خطای شبه‌تکرار (Pseudo-Replication Fallacy) "
                    "به صورت میانگین یک واحد تجربی لحاظ می‌شوند."
                ),
                23: (
                    "- ارزیابی پیش‌فرض نرمال بودن توزیع با آزمون Shapiro-Wilk و همگنی واریانس‌ها با آزمون Levene.\n"
                    + (
                        "- مقایسه میانگین گروه‌ها و ارزیابی اثر متقابل غلظت‌ها با آنالیز واریانس دوطرفه فاکتوریل (Two-Way Factorial ANOVA with interaction).\n"
                        "- انجام آزمون تعقیبی توکی (Tukey's HSD) جهت مقایسه‌های زوجی بین بازوهای آزمایشی.\n"
                        if len(interventions) >= 2
                        else "- مقایسه میانگین گروه‌ها در غلظت‌های مختلف با آنالیز واریانس یک‌طرفه (One-Way ANOVA) و در صورت عدم برقراری پیش‌فرض نرمال بودن با آزمون ناپارامتریک Kruskal-Wallis.\n"
                        "- انجام آزمون تعقیبی توکی (Tukey's HSD) یا Dunn جهت مقایسه‌های زوجی بین سطوح غلظت و گروه کنترل.\n"
                    )
                    + (
                        f"- کمی‌سازی نسبی بیان ژن‌ها مطابق فرمول $2^{{-\\Delta\\Delta C_t}}$ با نرمال‌سازی نسبت به دو ژن مرجع GAPDH و ACTB.\n"
                        if (
                            len(interventions) >= 2
                            or any(
                                kw in " ".join(
                                    str(ctx_dict.get(k, "") or proto_params.get(k, ""))
                                    for k in ("primary_outcomes", "secondary_outcomes", "outcomes", "methods", "assays", "target_genes", "topic", "title")
                                ).lower()
                                for kw in ("rt-qpcr", "qpcr", "mrna", "gene expression", "بیان ژن", "بیان نسبی", "ژن", "مولکولی", "molecular")
                            )
                        )
                        else ""
                    )
                    + (
                        f"- محاسبه شاخص ترکیب (CI) با نرم‌افزار CompuSyn بر مبنای معیارهای استاندارد واحد:\n"
                        f"  * {combination_index_rules['synergism']}\n"
                        f"  * {combination_index_rules['additive']}\n"
                        f"  * {combination_index_rules['antagonism']}\n"
                        if len(interventions) >= 2
                        else "- تحلیل منحنی دوز-پاسخ و محاسبه IC50 با رگرسیون غیرخطی در GraphPad Prism.\n"
                    )
                    + "- سطح معنی‌داری آماری در تمام آزمون‌ها p < 0.05 تعیین گردیده است."
                ),
                24: (
                    "- اخذ کد مصوب از کمیته اخلاق در پژوهش‌های زیست‌پزشکی دانشگاه علوم پزشکی.\n"
                    "- استفاده انحصاری از رده‌های سلولی استاندارد ثبت‌شده در بانک‌های زیستی ملی و بین‌المللی بدون نیاز به اخذ نمونه مستقیم از بیمار.\n"
                    "- انطباق با دستورالعمل‌های بین‌المللی اخلاق پژوهش‌های آزمایشگاهی زیست‌پزشکی."
                ),
                25: (
                    "- انجام کلیه آزمایش‌های کشت سلولی و مواجهه‌های شیمیایی در آزمایشگاه سطح ایمنی زیستی ۲ (BSL-2) و منحصراً زیر هود لامینار کلاس II.\n"
                    "- استفاده الزامی کلیه پژوهشگران از تجهیزات حفاظت فردی کامل (PPE شامل روپوش آزمایشگاهی، دستکش نیتریل، ماسک و عینک محافظ).\n"
                    "- اتوکلاو نمودن کلیه ظروف پلاستیکی و پسماندهای عفونی و بی‌خطرسازی پساب‌ها پیش از دفع نهایی با پروتکل‌های استاندارد ایمنی زیستی دانشگاه."
                ),
                26: (
                    "- ناپایداری یا رسوب احتمالی ترکیبات در محیط آبی: مهار با کنترل دقیق غلظت حلال ناقل (DMSO کمتر از ۰.۱٪) و سونیکاسیون استاندارد.\n"
                    f"- نوسانات حساسیت رده سلولی در پاساژهای مکرر: مهار با محدود نمودن پاساژها به {passage_range} و تجدید دوره‌ای ویال‌های فریز اول.\n"
                    "- تداخلات فتومتریک ترکیبات رنگی با سنجش MTT: مهار با تعبیه کنترل بلانک بدون سلول (Cell-Free Blank) و شستشوی دقیق با بافر PBS پیش از افزودن معرف.\n"
                    "- محدودیت ذاتی مدل برون‌تن در بازتاب پیچیدگی‌های فارماکوکینتیک درون‌تنی: بیان شفاف ضرورت مطالعات حیوانی و بالینی آینده در تفسیر نتایج."
                ),
                27: (
                    "### پروتکل گام‌به‌گام اجرایی طرح پژوهشی (Step-by-Step Cohesive Protocol)\n\n"
                    f"**گام ۱: آماده‌سازی و کشت سلولی:** سلول‌های {target_model} در محیط {model_specs['medium']} در انکوباتور با ۵٪ CO2 کشت داده شده و پس از رسیدن به تراکم ۷۰-۸۰٪ پاساژ داده می‌شوند.\n\n"
                    f"**گام ۲: تیمار با غلظت‌های منفرد و تعیین IC50:** سلول‌ها در پلیت‌های ۹۶ خانه‌ای با غلظت‌های فزاینده {agents_joined} به مدت ۲۴، ۴۸ و ۷۲ ساعت انکوبه شده و با افزودن معرف MTT و قرائت جذب ۵۷۰ نانومتر (کسر طول موج مرجع ۶۳۰ نانومتر)، مقدار IC50 هر ماده تعیین می‌گردد. کنترل بلانک بدون سلول (Cell-Free Blank) در کنار کنترل‌های حلال تعبیه می‌شود.\n\n"
                    + (
                        "**گام ۳: تیمار ترکیبی و ارزیابی هم‌افزایی (CompuSyn):** سلول‌ها تحت مواجهه با ماتریس ترکیبی از دوزهای کسری و چندبرابری IC50 قرار گرفته و شاخص ترکیب (CI) محاسبه می‌شود.\n\n"
                        if len(interventions) >= 2
                        else "**گام ۳: ارزیابی وابسته به زمان و غلظت مداخله منفرد:** پایداری اثر مهاری و پنجره درمانی در بازه‌های ۲۴، ۴۸ و ۷۲ ساعت در برابر کنترل حلال بررسی می‌گردد.\n\n"
                    )
                    + "**گام ۴: تایید ارتوگونال آپوپتوز با فلوسایتومتری:** سلول‌های تیمارشده با بافر انکسین شستشو داده شده و پس از رنگ‌آمیزی با Annexin V-FITC و PI، با دستگاه فلوسایتومتر آنالیز می‌گردند.\n\n"
                    "**گام ۵: سنجش کلونوژنیک:** بقای طولانی‌مدت سلول‌ها با کاشت تراکم پایین (۵۰۰ سلول) در پلیت ۶ خانه‌ای و رنگ‌آمیزی با کریستال ویوله ارزیابی می‌شود.\n\n"
                    "**گام ۶: ارزیابی مولکولی بیان ژن (RT-qPCR):** پس از استخراج RNA با کیفیت بالا (RIN >= 7.0) و سنتز cDNA، بیان ژن‌های هدف با پرایمرهای اختصاصی و نرمال‌سازی همزمان نسبت به دو ژن مرجع پایدار GAPDH و ACTB سنجش می‌گردد."
                )
            }
        else:
            raise ValueError(f"Unsupported archetype: {archetype}")

        return CohesiveProtocolResult(
            archetype=archetype,
            target_model_specs=model_specs,
            culture_conditions=model_specs,
            exposure_regimen=exposure_regimen,
            assays_and_controls=assays_and_controls,
            gene_expression_miqe=gene_expression_miqe,
            sample_size_biostatistics=sample_size_biostatistics,
            combination_index_rules=combination_index_rules,
            formatted_sections_fa=formatted_sections,
            coherence_score=1.0,
            detected_inconsistencies=[],
            missing_protocol_inputs=missing_protocol_inputs,
        )

    @classmethod
    def audit_chimera_inconsistencies(cls, protocol_text: str) -> Dict[str, Any]:
        """Audits proposal methodology text for frankenstein/chimera protocol contradictions."""
        protocol_text = str(protocol_text or "").translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
        text_lower = protocol_text.lower()
        findings: List[str] = []
        severity = "PASS"

        # 1. Check for two-sample t-test formula contradicting factorial multi-arm / n=3
        has_ttest_formula = bool(re.search(r'\\frac\{2\(z', text_lower) or re.search(r'2\(z_\{?1-\\alpha', text_lower))
        claims_n3 = bool(re.search(r'n\s*=\s*3', text_lower) or "۳ تکرار" in protocol_text or "3 biological" in text_lower)
        has_mead_or_factorial = bool("mead" in text_lower or "resource equation" in text_lower or "factorial" in text_lower or "واریانس دوطرفه" in protocol_text)

        if has_ttest_formula and claims_n3 and not has_mead_or_factorial:
            findings.append("BIOSTATISTICAL_CONTRADICTION: استفاده همزمان از فرمول مقایسه دو میانگین مستقل (که n~7 می‌دهد) با ادعای n=3 بدون درج معادله مید یا تحلیل توان فاکتوریل.")
            severity = "CRITICAL_FLAW"

        # 2. Check for MTT assay missing Cell-Free Blank
        if ("mtt" in text_lower or "cck-8" in text_lower) and not any(k in text_lower for k in ["cell-free blank", "بلانک بدون سلول", "کنترل بلانک"]):
            findings.append("ASSAY_INTERFERENCE_DEFECT: عدم تعریف کنترل بلانک بدون سلول (Cell-Free Blank) در سنجش تترازولیوم برای حذف احیای شیمیایی مستقیم.")
            severity = "CRITICAL_FLAW" if severity != "CRITICAL_FLAW" else severity

        # 3. Check for qPCR missing dual reference genes (MIQE defect)
        if any(k in text_lower for k in ["qpcr", "rt-pcr", "real-time", "بیان ژن"]):
            mentions_gapdh = "gapdh" in text_lower
            mentions_actb = "actb" in text_lower or "actin" in text_lower or "اکتین" in protocol_text
            mentions_dual = any(k in protocol_text for k in ["دو ژن مرجع", "ژن‌های مرجع", "حداقل دو ژن"])
            if not (mentions_dual or (mentions_gapdh and mentions_actb)):
                findings.append("MIQE_COMPLIANCE_DEFECT: استفاده از تک‌ژن مرجع در qPCR بدون اعتبارسنجی دوگانه (الزام استفاده از حداقل دو ژن پایدار مانند GAPDH و ACTB طبق MIQE).")

        # 4. Check for Differential Wavelength in Spectrophotometry
        if "mtt" in text_lower and not any(w in text_lower for w in ["630", "650", "مرجع", "افتراقی", "differential"]):
            findings.append("PHOTOMETRIC_PRECISION_DEFECT: عدم ثبت طول موج مرجع (مانند ۶۳۰ یا ۶۵۰ نانومتر) برای حذف کدورت و پراکندگی نور در میکروپلیت ریدر.")

        # 5. Check for Cell culture medium specification
        if any(c in text_lower for c in ["سلول", "cell line", "کشت سلولی", "رده سلولی"]) and not any(m in text_lower for m in ["rpmi", "f-12k", "dmem", "fbs", "محیط کشت"]):
            findings.append("CULTURE_MEDIUM_UNSPECIFIED: عدم تعیین دقیق محیط کشت اختصاصی رده سلولی (مطابق بانک سلولی ATCC).")

        return {
            "severity": severity,
            "findings_count": len(findings),
            "findings": findings,
            "is_cohesive": len(findings) == 0
        }


if __name__ == "__main__":
    print("MethodologyResearchSubagent loaded successfully.")
