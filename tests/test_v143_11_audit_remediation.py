#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v143_11_audit_remediation.py - Regression Suite for Verified P0/P1/P2 Fixes (Round 11)

Covers all 10 code remediation items:
1. context_slicer: no [:160] [TRUNCATED_FOR_BUDGET] on audited sections, chunking, DOI fallback
2. citation_tracker: Persian digit normalization in detect_uncited_factual_claims & audit_vancouver_6_author_format
3. numeric_entailment_gate: %/درصد CI95, p<= / p< semantics, UNMAPPED_CITATION_IN_MAP, tight rounding tolerance
4. deterministic_proposal_gate: آپوپتوز exemption for diagnostic/epidemiological, DOI trailing punct, MISSING_BIOSTATS_REPORT
5. mock_grant_review_panel: ASSAY_INTERFERENCE_DEFECT strict blank control (not bare "کنترل")
6. mesh_query_expander: diabetes_mellitus vs diabetes, word-boundary matching in audit_boolean_set_inclusion
7. methodology_research_subagent: single-intervention gating for IN_VITRO_CELLULAR_COMBINATION (Sec 15 & Sec 23)
8. persian_medical_typography_linter: software/version digit protection, broadened defined_acronyms
9. biological_mechanism_adversarial_verifier: inhibitory vs activating polarity verification
10. native_omml_math_engine: n-ary body atom subscript/superscript wrapped inside <m:e>
"""

import sys
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


class TestV14311AuditRemediation(unittest.TestCase):
    def test_01_p0_context_slicer_no_160_truncation_and_doi_fallback(self):
        from context_slicer import build_critic_slices, build_patch_slice

        long_sec_text = "این بخش شامل شواهد بالینی و آزمایشگاهی است. " * 900  # ~39k chars -> >16k tokens
        sections = {
            "1": "عنوان آزمایشی",
            "2": long_sec_text,
            "3": long_sec_text,
            "4": "اهمیت پژوهش",
            "22": "حجم نمونه با فرمول کوکران برابر ۱۲۰ بیمار محاسبه شد.",
            "27": "پروتکل اجرایی کامل بدون برش.",
            "28": "[1] Smith A. Test. 2024; doi: 10.1000/xyz999",
        }
        cards = [
            {
                "card_id": f"C{i}",
                "pmid": "",
                "doi": f"10.1000/xyz{i:03d}" if i != 999 else "10.1000/xyz999",
                "title": "Sample study " * 20,
                "abstract": "Patients showed 42% response (p = 0.01). " * 10,
                "key_findings": ["42% response"],
                "extra_unused_blob": "Z" * 500,
            }
            for i in range(1, 15)
        ] + [{"card_id": "C999", "pmid": "", "doi": "10.1000/xyz999", "title": "DOI Only Card"}]

        slices = build_critic_slices(
            sections=sections,
            evidence_cards={"cards": cards},
            biostats={"status": "COMPUTED", "sample_size": 120},
        )
        ev_slice = slices["evidence_slice"]
        meth_slice = slices["methodology_slice"]

        # Must never contain destructive [:160] truncation marker
        self.assertNotIn("[TRUNCATED_FOR_BUDGET]", str(ev_slice))
        self.assertNotIn("[TRUNCATED_FOR_BUDGET]", str(meth_slice))
        self.assertIn("chunks", ev_slice)
        self.assertTrue(len(ev_slice["chunks"]) >= 1)
        self.assertIn("budget_overflow", ev_slice)

        # DOI-only fallback matching in build_patch_slice
        patch_slice = build_patch_slice(
            sections=sections,
            patch_plan={"sections_to_patch": ["28"], "defects": []},
            evidence_cards={"cards": cards},
        )
        matched_ids = [c.get("card_id") for c in patch_slice.get("relevant_evidence_cards", [])]
        self.assertIn("C999", matched_ids)

    def test_02_p1_citation_tracker_persian_digits(self):
        from citation_tracker import detect_uncited_factual_claims, audit_vancouver_6_author_format

        sections = {
            2: "میزان شیوع دیابت نوع ۲ در بزرگسالان ۱۴.۵ درصد گزارش شده است و ۴۵ بیمار در گروه مداخله بررسی شدند.",
        }
        uncited = detect_uncited_factual_claims(sections)
        self.assertTrue(len(uncited) >= 1, f"Expected uncited Persian-digit claim, got: {uncited}")

        # Entry [۱] with only 3 authors before 'و همکاران' must be caught after Persian digit normalization
        proposal_sec28 = (
            "## 28. منابعی که استفاده شد (انگلیسی یا فارسی)\n"
            "[۱] احمدی م، رضایی ح، کریمی س و همکاران. مطالعه دیابت. مجله پزشکی ۱۴۰۲؛۱۰(۲):۱۲-۲۰.\n"
        )
        van_res = audit_vancouver_6_author_format(proposal_sec28)
        self.assertFalse(van_res.get("is_compliant", True))
        self.assertEqual(van_res.get("violations_count", 0), 1)

    def test_03_p1_numeric_entailment_gate_ci_pval_and_unmapped_cit(self):
        from numeric_entailment_gate import run_numeric_entailment_gate

        cards = [
            {
                "cite_id": "R01",
                "pmid": "12345678",
                "title": "Test",
                "verified_quantitative_findings": ["Response was 35% (95% CI: 28%-42%, p = 0.05)."],
            }
        ]
        citation_map = {"1": "R01"}

        secs_ok = {
            2: "میزان پاسخ درمانی ۳۵ درصد (95% CI: ۲۸٪–۴۲٪، p <= 0.05) گزارش شد [1]."
        }
        res_ok = run_numeric_entailment_gate(secs_ok, {"cards": cards}, citation_map=citation_map)
        codes_ok = [d.get("code") for d in res_ok.get("defects", [])]
        self.assertNotIn("UNMAPPED_CITATION_IN_MAP", codes_ok)
        self.assertNotIn("UNVERIFIED_QUANTITATIVE_CLAIM", codes_ok)

        secs_strict_lt = {
            2: "میزان پاسخ درمانی ۳۵ درصد (p < 0.05) گزارش شد [1] و در مطالعه دیگر ۲۰ درصد بود [99]."
        }
        res_bad = run_numeric_entailment_gate(secs_strict_lt, {"cards": cards}, citation_map=citation_map)
        codes_bad = [d.get("code") for d in res_bad.get("defects", [])]
        self.assertIn("UNMAPPED_CITATION_IN_MAP", codes_bad)
        self.assertIn("UNVERIFIED_QUANTITATIVE_CLAIM", codes_bad)

    def test_04_p1_deterministic_gate_hard04_doi_and_biostats(self):
        from deterministic_proposal_gate import run_deterministic_gate

        secs = {i: f"محتوای استاندارد بخش {i} با توضیحات کافی برای ارزیابی." for i in range(1, 28)}
        secs[2] = "نشانگر آپوپتوز در بیماران با دقت تشخیصی بالا [1] بررسی شد."
        secs[28] = "[1] Doe J. Diagnostic marker. J Med. 2024; doi: 10.1016/j.jmed.2024.01.001."

        res = run_deterministic_gate(
            secs,
            proposal_spec={"archetype": "diagnostic"},
            biostats_report=None,
        )
        codes = [b.get("code") for b in res.get("defects", [])]
        self.assertNotIn("HARD-04", codes)
        self.assertIn("MISSING_BIOSTATS_REPORT", codes)

    def test_05_p1_mock_panel_assay_interference_strict_blank(self):
        from mock_grant_review_panel import MockGrantReviewPanel

        secs_no_blank = {
            13: "سنجش MTT روی سلول‌ها انجام می‌شود.",
            27: "در این آزمایش گروه کنترل مثبت و کنترل حلال وجود دارد.",
        }
        r2_fail, _ = MockGrantReviewPanel.evaluate_reviewer_2_methodology_and_alignment(
            secs_no_blank, context={"archetype": "in_vitro"}
        )
        self.assertIn("ASSAY_INTERFERENCE_DEFECT", " ".join(r2_fail.critical_flaws))

        secs_with_blank = {
            13: "سنجش MTT روی سلول‌ها انجام می‌شود.",
            27: "در این آزمایش کنترل بدون سلول (Cell-Free Blank) جهت حذف تداخل سنجش لحاظ شده است.",
        }
        r2_pass, _ = MockGrantReviewPanel.evaluate_reviewer_2_methodology_and_alignment(
            secs_with_blank, context={"archetype": "in_vitro"}
        )
        self.assertNotIn("ASSAY_INTERFERENCE_DEFECT", " ".join(r2_pass.critical_flaws))

    def test_06_p2_mesh_query_expander_diabetes_and_word_boundary(self):
        from mesh_query_expander import MeSHQueryExpander

        ents_gen = MeSHQueryExpander.extract_mesh_entities("بررسی دیابت و عوارض کلیوی")
        meshes_gen = [e.get("mesh") for e in ents_gen]
        self.assertIn("Diabetes Mellitus", meshes_gen)
        self.assertNotIn("Diabetes Mellitus, Type 2", meshes_gen)

        ents_t2 = MeSHQueryExpander.extract_mesh_entities("بررسی دیابت نوع ۲ و متفورمین")
        meshes_t2 = [e.get("mesh") for e in ents_t2]
        self.assertIn("Diabetes Mellitus, Type 2", meshes_t2)

        # "ai" must not match "pain" in audit_boolean_set_inclusion
        audit_res = MeSHQueryExpander.audit_boolean_set_inclusion(
            primary_query='("ai"[tiab])',
            foundational_papers=[{"pmid": "1", "title": "Chronic pain management", "abstract": "Pain relief"}],
        )
        self.assertEqual(audit_res.get("included_count", 0), 0)

    def test_07_p2_methodology_subagent_single_intervention_gating(self):
        from methodology_research_subagent import MethodologyResearchSubagent

        res = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="بررسی اثر سمیت سلولی کورکومین بر رده سلولی MCF-7",
            context={
                "archetype": "IN_VITRO_CELLULAR_COMBINATION",
                "interventions": ["Curcumin"],
                "target_model": "MCF-7",
                "primary_outcomes": ["Cell viability (IC50)"],
                "num_groups": 5,
                "n_bio": 3,
            },
        )
        secs = res.formatted_sections_fa
        self.assertNotIn("شاخص ترکیب (CI)", secs.get(15, ""))
        self.assertNotIn("Two-Way Factorial ANOVA", secs.get(23, ""))
        self.assertIn("One-Way ANOVA", secs.get(23, ""))
        self.assertNotIn("GAPDH و ACTB", secs.get(23, ""))

    def test_08_p2_typography_linter_software_versions_and_acronyms(self):
        from persian_medical_typography_linter import PersianMedicalTypographyLinter, lint_section11_variable_table

        linter = PersianMedicalTypographyLinter()
        out = linter.lint("تحلیل داده‌ها با نرم‌افزار SPSS 27 و GraphPad Prism 9.5 و ابزار v14.3.9 انجام شد.")
        linted = out.formatted_text
        self.assertIn("SPSS 27", linted)
        self.assertIn("GraphPad Prism 9.5", linted)
        self.assertIn("v14.3.9", linted)

        proposal_md = (
            "## 2. بیان مسئله\n"
            "**NLR**: نسبت نوتروفیل به لنفوسیت و سطح لیپوپروتئین با چگالی بالا (Full Name, HDL) "
            "و نسبت آلبومین (ACR) و NLR — شاخص التهابی.\n\n"
            "## 11. جدول متغیرها\n"
            "| نام متغیر | نوع متغیر | نقش | واحد |\n"
            "| :--- | :--- | :--- | :--- |\n"
            "| NLR | کمی پیوسته | مستقل | نسبت |\n"
            "| HDL | کمی پیوسته | مخدوش‌گر | mg/dL |\n"
            "| ACR | کمی پیوسته | وابسته | mg/g |\n"
        )
        tbl_res = lint_section11_variable_table(proposal_md)
        self.assertTrue(tbl_res["is_consistent"], f"Unexpected acronym violations: {tbl_res}")

    def test_09_p2_biological_mechanism_polarity(self):
        from biological_mechanism_adversarial_verifier import BiologicalMechanismAdversarialVerifier

        records_act = [
            {
                "pmid": "111",
                "title": "Curcumin activates Caspase-3 in MCF-7 cells.",
                "abstract": "Treatment with Curcumin significantly activated Caspase-3.",
            }
        ]
        res_mismatch = BiologicalMechanismAdversarialVerifier.verify_mechanistic_chain(
            agent="Curcumin",
            target="Caspase-3",
            cellular_process="Apoptosis",
            evidence_records=records_act,
            expected_direction="inhibit",
        )
        self.assertEqual(res_mismatch.edges[0].evidence_status, "POLARITY_MISMATCH")

        records_conflict = records_act + [
            {
                "pmid": "222",
                "title": "Curcumin inhibits Caspase-3.",
                "abstract": "Curcumin suppressed Caspase-3 activity.",
            }
        ]
        res_conflict = BiologicalMechanismAdversarialVerifier.verify_mechanistic_chain(
            agent="Curcumin",
            target="Caspase-3",
            cellular_process="Apoptosis",
            evidence_records=records_conflict,
        )
        self.assertEqual(res_conflict.edges[0].evidence_status, "POLARITY_CONFLICT")

    def test_10_p2_native_omml_nary_body_scripts(self):
        from native_omml_math_engine import NativeOmmlMathEngine

        omml = NativeOmmlMathEngine._convert_latex_to_omml_body_native(r"\sum_{i=1}^n x_i^2")
        self.assertIn("<m:nary>", omml)
        self.assertIn("<m:e><m:sSubSup>", omml)
        self.assertTrue(omml.endswith("</m:e></m:nary>"))


if __name__ == "__main__":
    unittest.main()
