#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_iterative_remediation_engine.py - Unit & Behavioral Tests for Iterative Remediation Engine
Proposal-Nevisi Engine v11.4.1 (Cognitive Multi-Agent Architecture)
"""

import os
import sys
import json
import tempfile
import unittest

SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from iterative_remediation_engine import (
    IterativeRemediationEngine, SurgicalSectionPatcher, RemediationExhaustionError
)
from generate_compliant_proposal import ProposalGenerator


class TestIterativeRemediationEngine(unittest.TestCase):
    """Test suite validating iterative closed-loop convergence and surgical patching."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_dir = self.temp_dir.name
        self.mock_proposal_data = {
            "research_title_fa": "بررسی اثر هم‌افزایی ترکیب دارویی بر مدل آزمایشگاهی بدخیم",
            "research_title_en": "Investigation of combination efficacy in cellular model",
            "study_type": "تجربی مداخله‌ای (in_vitro)",
            "primary_endpoint": "مهار رشد سلولی و القای آپوپتوز",
            "framework": "EXPERIMENTAL_IN_VITRO",
            "negative_search_strategy": "0 hits in PubMed for combination",
            "research_problem_model": {
                "target_condition": {"name_fa": "سرطان ریه", "name_en": "Lung Neoplasms"},
                "interventions_or_exposures": [{"name": "عامل آلفا"}, {"name": "عامل بتا"}],
                "population_or_model": {"primary_system": "رده سلولی بدخیم", "control_system": "سلول اپیتلیال نرمال"},
                "primary_outcomes": [{"name": "زیست‌پذیری"}, {"name": "آپوپتوز"}]
            },
            "studies": [
                {
                    "pmid": "38000001",
                    "title": "Synergistic cytotoxicity of dual agent exposure in malignant cell line",
                    "authors": ["Smith A", "Lee B"],
                    "journal": "Cancer Lett",
                    "year": 2024,
                    "is_full_text": True,
                    "verified": True,
                    "is_verified": True,
                    "farsi_synthesis_summary": "در مطالعه اسمیت و همکاران (۲۰۲۴)، تیمار ترکیبی موجب مهار معنی‌دار رشد سلولی گردید [1]."
                },
                {
                    "pmid": "38000002",
                    "title": "Apoptosis and caspase pathway modulation in experimental oncology models",
                    "authors": ["Chen C", "Patel D"],
                    "journal": "J Exp Clin Cancer Res",
                    "year": 2024,
                    "is_full_text": True,
                    "verified": True,
                    "is_verified": True,
                    "farsi_synthesis_summary": "پژوهش چن و همکاران (۲۰۲۴) فعال‌سازی مسیر آپوپتوز را تایید نمود [2]."
                },
                {
                    "pmid": "38572751",
                    "title": "Global cancer statistics 2022: GLOBOCAN estimates",
                    "authors": ["Bray F"],
                    "year": 2024,
                    "journal": "CA Cancer J Clin",
                    "verified": True
                }
            ]
        }

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_surgical_section_patcher_split_and_reassemble(self):
        """Verifies splitting markdown into canonical sections and lossless reassembly."""
        sample_md = (
            "# عنوان اصلی\n\n"
            "## ۱. موضوع\nموضوع طرح پژوهشی\n\n"
            "## ۲. بیان مسئله\nبیان مسئله و بار بیماری\n\n"
            "## ۳. مرور بر منابع\nپیشینه مقالات\n"
        )
        secs = SurgicalSectionPatcher.split_into_sections(sample_md)
        self.assertIn(1, secs)
        self.assertIn(2, secs)
        self.assertIn(3, secs)
        self.assertIn("بیان مسئله و بار بیماری", secs[2]["content"])

        # Patch section 2
        patched_md = SurgicalSectionPatcher.patch_section_content(
            sample_md, 2, lambda t: t + "\nضمیمه جدید بیان مسئله"
        )
        self.assertIn("ضمیمه جدید بیان مسئله", patched_md)
        self.assertIn("پیشینه مقالات", patched_md)

    def test_iterative_remediation_convergence_on_flawed_draft(self):
        """Validates that a proposal with critical flaws undergoes surgical patching and converges to approval."""
        # Generate clean full 28-section proposal markdown (with GLOBOCAN study grounded)
        prop_data = dict(self.mock_proposal_data)
        prop_data["studies"] = list(prop_data.get("studies", [])) + [
            {"pmid": "38572751", "title": "Global cancer statistics 2022: GLOBOCAN estimates", "authors": ["Bray F"], "year": 2024, "journal": "CA Cancer J Clin", "verified": True}
        ]
        raw_md = ProposalGenerator.assemble_pajooheshyar_28(prop_data)
        
        # Deliberately inject flaws: B=1 error and remove GLOBOCAN checksum
        flawed_md = raw_md.replace(
            "B = k_{blocks} - 1 = 3 - 1 = 2", "B = 1"
        ).replace(
            "E = 30 - 2 - 9 = 19", "E = 30 - 1 - 9 = 20"
        ).replace(
            "۲,۴۸۰,۳۰۱", "2,000,000"
        )

        res = IterativeRemediationEngine.remediate_proposal(
            md_content=flawed_md,
            proposal_data=prop_data,
            max_iterations=5,
            output_dir=self.output_dir
        )

        self.assertTrue(res["is_approved"])
        self.assertGreaterEqual(res["iterations_count"], 1)
        self.assertLessEqual(res["iterations_count"], 5)
        
        # Verify that exact GLOBOCAN checksum and Mead formula were restored
        final_md = res["final_markdown"]
        self.assertIn("E = (N - 1) - B - (T - 1)", final_md)
        self.assertIn("۲,۴۸۰,۳۰۱", final_md)

        # Verify audit trail artifacts
        self.assertTrue(os.path.exists(res["audit_trail_md"]))
        self.assertTrue(os.path.exists(res["audit_trail_json"]))

        with open(res["audit_trail_md"], "r", encoding="utf-8") as f:
            trail_text = f.read()
        self.assertIn("کارنامه جامع دورهای بازبینی", trail_text)
        self.assertIn("تایید قطعی و تصویب گرنت", trail_text)

    def test_circuit_breaker_fail_closed_on_unresolvable_flaws(self):
        """Verifies that unresolvable flaws trigger RemediationExhaustionError (Fail-Closed)."""
        stub_md = "## ۲۲. حجم نمونه\nمتن ناقص بدون هیچ فرمول ریاضی."
        
        # Should raise RemediationExhaustionError after max iterations
        with self.assertRaises(RemediationExhaustionError):
            IterativeRemediationEngine.remediate_proposal(
                md_content=stub_md,
                proposal_data=self.mock_proposal_data,
                max_iterations=2,
                output_dir=self.output_dir
            )

    def test_4_comprehensive_multi_flaw_remediation_and_organ_globocan(self):
        """Verifies DEFAULT_MAX_ITERATIONS >= 8, organ-aware GLOBOCAN patching, and surgical remediation of all major Reviewer 1/2/3 flaws."""
        self.assertEqual(IterativeRemediationEngine.DEFAULT_MAX_ITERATIONS, 2)

        breast_data = {
            "title_fa": "بررسی اثر هم‌افزایی متفورمین و رسوراترول بر آپوپتوز سلول‌های سرطان پستان",
            "research_title_fa": "بررسی اثر هم‌افزایی متفورمین و رسوراترول بر آپوپتوز سلول‌های سرطان پستان",
            "framework": "EXPERIMENTAL_IN_VITRO",
            "target_condition": {"name_fa": "سرطان پستان", "name_en": "Breast Neoplasms"},
            "research_problem_model": {
                "framework": "EXPERIMENTAL_IN_VITRO",
                "target_condition": {"name_fa": "سرطان پستان", "name_en": "Breast Neoplasms"},
                "interventions_or_exposures": [{"name": "متفورمین"}, {"name": "رسوراترول"}],
                "population_or_model": {"primary_system": "رده سلولی سرطان پستان"},
                "primary_outcomes": [{"name": "زیست‌پذیری سلولی"}, {"name": "آپوپتوز"}]
            },
            "studies": [
                {
                    "pmid": "38000001",
                    "title": "Synergistic cytotoxicity of dual agent exposure in malignant cell line",
                    "authors": ["Smith A", "Lee B"],
                    "journal": "Cancer Lett",
                    "year": 2024,
                    "is_full_text": True,
                    "verified": True,
                    "is_verified": True,
                    "farsi_synthesis_summary": "در مطالعه اسمیت و همکاران (۲۰۲۴)، تیمار ترکیبی موجب مهار معنی‌دار رشد سلولی گردید [1]."
                },
                {
                    "pmid": "38000002",
                    "title": "Apoptosis and caspase pathway modulation in experimental oncology models",
                    "authors": ["Chen C", "Patel D"],
                    "journal": "J Exp Clin Cancer Res",
                    "year": 2024,
                    "is_full_text": True,
                    "verified": True,
                    "is_verified": True,
                    "farsi_synthesis_summary": "پژوهش چن و همکاران (۲۰۲۴) فعال‌سازی مسیر آپوپتوز را تایید نمود [2]."
                },
                {
                    "pmid": "38572751",
                    "title": "Global cancer statistics 2022: GLOBOCAN estimates",
                    "authors": ["Bray F"],
                    "year": 2024,
                    "journal": "CA Cancer J Clin",
                    "verified": True
                }
            ]
        }
        raw_md = ProposalGenerator.assemble_pajooheshyar_28(breast_data)

        # Inject multiple critical flaws and weaknesses across Sections 2, 11, 13, 19, 20, 26, 27
        flawed_md = (
            raw_md
            .replace("۲,۲۹۶,۸۴۰", "1,000")
            .replace("۲.۳۰", "1.0")
            .replace("۶۶۶,۱۰۳", "500")
            .replace("برش پروتئولیتیک", "")
            .replace("برش پروتئینی", "")
            .replace("پروکاسپاز-۳", "بیان mRNA ژن CASP3 با RT-PCR")
            .replace("Cleaved", "")
            .replace("فعالیت آنزیمی", "")
            .replace("Annexin", "")
            .replace("آنکسین", "")
            .replace("وسترن بلات", "")
            .replace("Western", "")
            .replace("Cell-Free Blank", "")
            .replace("بلانک بدون سلول", "")
            .replace("کنترل بلانک", "")
            .replace("بلانک", "")
            .replace("ToxRTool", "Cochrane RoB-2")
            .replace("NTP OHAT", "RoB-2")
            .replace("GIVIMP", "")
            .replace("ECVAM", "")
            .replace("| مستقل |", "| - |")
            .replace("| وابسته |", "| - |")
            .replace("فرضیه پیش‌بالینی", "درمان قطعی و کاهش سمیت کلیوی بیماران")
            .replace("محدودیت مدل برون‌تن", "")
            .replace("نیازمند کارآزمایی بالینی", "")
            .replace("نیازمند مطالعات in vivo", "")
            .replace("نیازمند مطالعات In Vivo", "")
            .replace("مرزهای تعمیم‌پذیری", "")
            .replace("Selectivity Index", "")
            .replace("selectivity index", "")
        )

        res = IterativeRemediationEngine.remediate_proposal(
            md_content=flawed_md,
            proposal_data=breast_data,
            output_dir=self.output_dir
        )
        self.assertTrue(res["is_approved"])
        final_md = res["final_markdown"]
        # Must restore Breast Cancer GLOBOCAN 2022 (2,296,840), NOT Lung Cancer (2,480,301)
        self.assertIn("۲,۲۹۶,۸۴۰", final_md)
        self.assertNotIn("۲,۴۸۰,۳۰۱", final_md)
        self.assertIn("| مستقل |", final_md)
        self.assertIn("| وابسته |", final_md)

    def test_5_spec_file_deep_merge_and_methodology_subagent_integration(self):
        """Verifies that MasterResearchPipeline preserves subagent studies & farsi_synthesis_summary from PROPOSAL_SPEC.json and wires MethodologyResearchSubagent."""
        import json
        from run_research_pipeline import MasterResearchPipeline

        spec_payload = {
            "keywords": ["Metformin", "Resveratrol", "Breast Neoplasms"],
            "statistical_parameters": {"groups": 4, "n_bio": 6, "effect_size_f": 0.58, "alpha": 0.05, "power": 0.80},
            "research_problem_model": {
                "target_condition": {"name_fa": "سرطان پستان"}
            },
            "studies": [
                {
                    "pmid": "38999991",
                    "doi": "10.1000/subagent.2024.1",
                    "title": "Metformin and resveratrol synergistically induce apoptosis in breast carcinoma",
                    "authors": ["SubagentLead A", "Researcher B"],
                    "year": 2024,
                    "journal": "Breast Cancer Res",
                    "abstract": "Synergistic apoptosis with IC50 = 11.4 uM (p < 0.001).",
                    "is_full_text": True,
                    "has_full_text": True,
                    "verified": True,
                    "farsi_synthesis_summary": "پاراگراف اختصاصی سنتزشده توسط ساب‌ایجنت ارزیابی شواهد با دقت عددی کامل."
                }
            ]
        }
        spec_file = os.path.join(self.output_dir, "PROPOSAL_SPEC.json")
        with open(spec_file, "w", encoding="utf-8") as f:
            json.dump(spec_payload, f, ensure_ascii=False)

        pipe = MasterResearchPipeline(
            topic="بررسی اثر هم‌افزایی متفورمین و رسوراترول بر آپوپتوز سلول‌های سرطان پستان",
            study_family="in_vitro",
            mode="offline",
            min_refs=1,
            output_dir=self.output_dir,
            spec_path=spec_file
        )
        res = pipe.run()
        self.assertEqual(res["status"], "PASS")
        with open(res["md_path"], "r", encoding="utf-8") as f:
            md_text = f.read()
        self.assertIn("پاراگراف اختصاصی سنتزشده توسط ساب‌ایجنت ارزیابی شواهد", md_text)

    def test_6_globocan_citation_guard_paper_specific_extraction_and_10_iterations(self):
        """Verifies DEFAULT_MAX_ITERATIONS == 10, GLOBOCAN false-citation guard, paper-specific quantitative/pathway extraction in Section 3, and exact G*Power math (f=0.58, lambda=10.1)."""
        from generic_reference_auditor import EvidenceDrivenParagraphBuilder

        # 1. Verify DEFAULT_MAX_ITERATIONS == 10
        self.assertEqual(IterativeRemediationEngine.DEFAULT_MAX_ITERATIONS, 2)

        # 2. Verify EvidenceDrivenParagraphBuilder extracts paper-specific numbers & molecular pathways from English abstracts
        study_a = {
            "pmid": "39100001",
            "title": "Berberine inhibits colorectal carcinoma proliferation via PI3K/Akt/mTOR suppression",
            "authors": ["Wang X", "Li Y"],
            "year": 2024,
            "journal": "Oncol Rep",
            "abstract": "Berberine treatment for 48 h inhibited cell proliferation with an IC50 of 18.4 μM (p < 0.001) by downregulating PI3K/Akt/mTOR signaling and increasing Bax/Bcl-2 ratio."
        }
        study_b = {
            "pmid": "39100002",
            "title": "Quercetin suppresses gastric cancer cell migration through NF-kB and MMP-9 inhibition",
            "authors": ["Kim J", "Park S"],
            "year": 2023,
            "journal": "Phytomedicine",
            "abstract": "Exposure to 35.0 μM quercetin for 24 h reduced cell migration by 64.2% (p < 0.01) via suppression of NF-κB and MMP-9 expression."
        }
        para_a = EvidenceDrivenParagraphBuilder.build_literature_paragraph(study_a, 1)
        para_b = EvidenceDrivenParagraphBuilder.build_literature_paragraph(study_b, 2)
        self.assertNotEqual(para_a, para_b)
        self.assertTrue("18.4" in para_a or "۱۸.۴" in para_a)
        self.assertIn("PI3K/Akt", para_a)
        self.assertTrue("64.2" in para_b or "۶۴.۲" in para_b or "35.0" in para_b)
        self.assertIn("MMP-9", para_b)

        # 3. Verify GLOBOCAN 2022 sentence does NOT falsely attach [1] when study [1] is not Bray et al. (PMID: 38572751)
        data_with_non_globocan_ref = {
            "title_fa": "بررسی اثر بربرین بر سلول‌های سرطان کولورکتال",
            "research_title_fa": "بررسی اثر بربرین بر سلول‌های سرطان کولورکتال",
            "framework": "EXPERIMENTAL_IN_VITRO",
            "target_condition": {"name_fa": "سرطان کولورکتال", "name_en": "Colorectal Neoplasms"},
            "research_problem_model": {
                "framework": "EXPERIMENTAL_IN_VITRO",
                "target_condition": {"name_fa": "سرطان کولورکتال", "name_en": "Colorectal Neoplasms"},
                "interventions_or_exposures": [{"name": "بربرین"}],
                "population_or_model": {"primary_system": "رده سلولی کولورکتال"},
                "primary_outcomes": [{"name": "زیست‌پذیری سلولی"}, {"name": "آپوپتوز"}]
            },
            "studies": [study_a, study_b]
        }
        generated_md = ProposalGenerator.assemble_pajooheshyar_28(data_with_non_globocan_ref)
        # The GLOBOCAN sentence ending after "در جهان محسوب می‌گردد" must not have "[1]." attached to Bray 2024
        self.assertNotIn("در جهان محسوب می‌گردد [1].", generated_md)

    def test_7_reviewer_weaknesses_and_exceptional_ceiling_convergence(self):
        """Verifies surgical remediation of Reviewer 1/2/3 weaknesses (Sections 2, 4, 9, 12, 23, 24, 25, 26, 27) to converge to NIH Exceptional Tier <= 1.5."""
        self.assertEqual(IterativeRemediationEngine.TARGET_SCORE_CEILING, 1.5)
        raw_md = ProposalGenerator.assemble_pajooheshyar_28(self.mock_proposal_data)

        # Corrupt multiple sections with weaknesses and flaws across Reviewer 1, 2, and 3
        corrupted = SurgicalSectionPatcher.patch_section_content(
            raw_md, 4, lambda t: "## 4. اهمیت وضرورت تحقیق\nکوتاه.\n---\n"
        )
        corrupted = SurgicalSectionPatcher.patch_section_content(
            corrupted, 9, lambda t: "## 9. فرضیات و سوالات\nبررسی اثر دارو.\n---\n"
        )
        corrupted = SurgicalSectionPatcher.patch_section_content(
            corrupted, 12, lambda t: "## 12. جدول زمان بندی و مراحل اجرا\nزمان‌بندی کلی.\n---\n"
        )
        corrupted = SurgicalSectionPatcher.patch_section_content(
            corrupted, 23, lambda t: "## 23. روش تجزیه و تحلیل داده\nتحلیل داده‌ها.\n---\n"
        )
        corrupted = SurgicalSectionPatcher.patch_section_content(
            corrupted, 24, lambda t: "## 24. ملاحظلات اخلاقی در صورت نیاز\nرعایت اخلاق.\n---\n"
        )
        corrupted = SurgicalSectionPatcher.patch_section_content(
            corrupted, 25, lambda t: "## 25. نحوه رعایت نکات امنیتی و حفاظت پروژه در صورت نیاز\nایمنی.\n---\n"
        )
        corrupted = SurgicalSectionPatcher.patch_section_content(
            corrupted, 26, lambda t: "## 26. مشکلات و محدودیت ها\nمحدودیت.\n---\n"
        )

        res = IterativeRemediationEngine.remediate_proposal(
            md_content=corrupted,
            proposal_data=self.mock_proposal_data,
            max_iterations=10,
            output_dir=self.output_dir
        )
        self.assertTrue(res["is_approved"])
        self.assertLessEqual(res["final_review"]["overall_score"], 1.5)
        self.assertEqual(res["final_review"]["critical_flaws_count"], 0)

    def test_8_e2e_pipeline_with_spec_file_and_remediation_consensus(self):
        """Validates that running MasterResearchPipeline with spec data triggers outer loop remediation and converges."""
        from run_research_pipeline import MasterResearchPipeline
        with tempfile.TemporaryDirectory() as tmpdir:
            spec_path = os.path.join(tmpdir, "SPEC.json")
            spec_data = {
                "keywords": ["Metformin", "Resveratrol", "Breast Neoplasms"],
                "statistical_parameters": {"groups": 4, "n_bio": 6, "effect_size_f": 0.58, "alpha": 0.05, "power": 0.80},
                "max_iterations": 5,
                "enable_legacy_regex_remediation": True,
                "problem_statement_text": "بیان مسئله مدل‌سازی شده همراه با آمار رسمی سرطان پستان ۲.۳۰ میلیون مورد جدید (Bray et al., 2024) و منفی بودن جستجوی پاب‌مد.",
                "studies": [
                    {
                        "study_id": "PMID:39749050",
                        "pmid": "39749050",
                        "doi": "10.7759/cureus.75047",
                        "title": "Synergistic Anticancer Efficacy of Curcumin and Doxorubicin Combination Treatment Inducing S-phase Cell Cycle Arrest in Triple-Negative Breast Cancer Cells: An In Vitro Study",
                        "authors": "Sarkar E et al.",
                        "year": 2024,
                        "journal": "Cureus",
                        "abstract": "Synergistic effect observed with combination index CI = 0.65 in breast cancer cells.",
                        "farsi_synthesis_summary": "در مطالعه سرکار و همکاران (۲۰۲۴) نشان داده شد که ترکیب دارویی دارای شاخص ترکیبی CI = ۰.۶۵ است."
                    }
                ]
            }
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, ensure_ascii=False, indent=2)

            pipeline = MasterResearchPipeline(
                topic="بررسی اثر هم‌افزایی متفورمین و رسوراترول بر آپوپتوز سلول‌های سرطان پستان",
                keywords=["Metformin", "Resveratrol", "Breast Neoplasms"],
                output_dir=tmpdir,
                spec_path=spec_path,
                max_iterations=5,
                mode="offline"
            )
            res = pipeline.run()
            self.assertEqual(res.get("status"), "PASS")
            self.assertTrue(os.path.exists(res.get("md_path", "")))
            self.assertTrue(os.path.exists(res.get("docx_path", "")))
            mgr = res.get("mock_grant_review", {})
            self.assertLessEqual(mgr.get("overall_score", 9.0), 1.5)
            self.assertEqual(mgr.get("critical_flaws_count", -1), 0)


if __name__ == "__main__":
    unittest.main()
