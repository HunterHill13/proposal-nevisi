#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v143_forensic_scientific_hardening.py - Comprehensive v14.3.0 Scientific & Architectural Regression Suite
"""

import json
import os
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(TESTS_DIR)
SCRIPTS_DIR = os.path.join(SKILL_ROOT, "scripts")
SCHEMAS_DIR = os.path.join(SKILL_ROOT, "schemas")

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from core_policies import (
    NIH_APPROVAL_SCORE_CEILING,
    NIH_EXCEPTIONAL_SCORE_CEILING,
    NIH_REVISION_SCORE_CEILING,
    PROSE_BURSTINESS_MIN_SD,
    SECTION_CONTENT_EXPECTATIONS,
    LEGACY_14_SECTION_CONTENT_EXPECTATIONS,
    ArchetypeUnresolvedError,
    UnmappedTopicKeywordsError,
    classify_study_archetype,
    normalize_proposal_spec,
    split_proposal_sections_with_spans,
)
from schema_validator import SchemaValidator
from verify_biostatistics import SampleSizeCalculator, BiostatisticalValidator
from mesh_query_expander import MeSHQueryExpander
from generic_search_planner import EuropePMCAdapter
from scientific_search_adapter import LiveReferenceVerificationGate, FullTextRetrievalEngine
from native_omml_math_engine import NativeOmmlMathEngine
from docx_builder import build_proposal_docx, DocxBuilder
from scientific_academic_humanizer import DataInvariantGate, BurstinessEngine
from persian_medical_typography_linter import PersianMedicalTypographyLinter
from egm_study_section_subagents import EGMStudySectionCoordinator, GoldfishReviewerResult, GoldfishFinding, build_final_audit_report_json


class TestV143ForensicScientificHardening(unittest.TestCase):
    def test_01_core_policies_constants_and_archetypes(self):
        self.assertEqual(NIH_EXCEPTIONAL_SCORE_CEILING, 1.5)
        self.assertEqual(NIH_APPROVAL_SCORE_CEILING, 2.0)
        self.assertEqual(NIH_REVISION_SCORE_CEILING, 4.0)
        self.assertEqual(PROSE_BURSTINESS_MIN_SD, 8.0)
        self.assertEqual(len(SECTION_CONTENT_EXPECTATIONS), 28)
        self.assertEqual(len(LEGACY_14_SECTION_CONTENT_EXPECTATIONS), 14)

        spec = normalize_proposal_spec({"title_fa": "عنوان فارسی", "title_en": "English Title", "study_framework": "CLINICAL_RCT"})
        self.assertEqual(spec["study_family"], "clinical_rct")
        self.assertEqual(spec["template_sections_count"], 28)

        self.assertEqual(classify_study_archetype("Randomized controlled trial of a telemedicine intervention"), "clinical_rct")
        self.assertNotEqual(classify_study_archetype("Pharmacokinetic AUC and Cmax in Wistar rats"), "diagnostic")

        pre, recs = split_proposal_sections_with_spans("# Title\n\n## 1. موضوع\nمتن\n### 1-1 زیربخش\nادامه\n## 28. منابع\n[1] Ref")
        self.assertEqual(len(recs), 2)
        self.assertEqual(recs[0]["section_num"], 1)
        self.assertEqual(recs[1]["section_num"], 28)

    def test_02_sample_size_calculator_all_eight_archetypes(self):
        # Missing params must fail closed with SAMPLE_SIZE_REQUIRES_INPUT
        diag_req = SampleSizeCalculator.compute("diagnostic")
        self.assertIsNone(diag_req.total_n)
        self.assertEqual(diag_req.formula_id, "SAMPLE_SIZE_REQUIRES_INPUT")

        # Explicit params compute exact Buderer sample size
        diag = SampleSizeCalculator.compute("diagnostic", {"sensitivity": 0.85, "specificity": 0.85, "prevalence": 0.30, "d": 0.05, "dropout": 0.10})
        self.assertEqual(diag.parameters_used["n_sens"], 654)
        self.assertEqual(diag.total_n, 727)

        hs = SampleSizeCalculator.compute("health_systems", {"prevalence": 0.50, "d": 0.05, "deff": 1.5, "dropout": 0.10})
        self.assertEqual(hs.parameters_used["n_cochran_deff"] if "n_cochran_deff" in hs.parameters_used else hs.parameters_used["n_deff"], 577)
        self.assertEqual(hs.total_n, 642)

        rct_prop = SampleSizeCalculator.compute("clinical_rct", {"p1": 0.65, "p2": 0.40})
        self.assertGreater(rct_prop.total_n, 0)
        self.assertEqual(rct_prop.formula_id, "CLINICAL_RCT_TWO_PROPORTIONS")

        rct_surv = SampleSizeCalculator.compute("clinical_rct", {"hr": 0.65, "event_rate": 0.70})
        self.assertEqual(rct_surv.formula_id, "CLINICAL_RCT_SURVIVAL_LOGRANK")

        vivo = SampleSizeCalculator.compute("in_vivo", {"groups": 4, "n_per_group": 6, "block_df": 1})
        self.assertEqual(vivo.parameters_used["E"], 19)

        vitro = SampleSizeCalculator.compute("in_vitro", {"groups": 4, "n_bio": 3})
        self.assertGreaterEqual(vitro.per_arm_n, 3)

        usab = SampleSizeCalculator.compute("usability", {"n_formative": 10, "n_sus": 30})
        self.assertEqual(usab.total_n, 40)

        scop = SampleSizeCalculator.compute("scoping_review")
        self.assertIsNone(scop.total_n)

        with self.assertRaises(ArchetypeUnresolvedError):
            SampleSizeCalculator.compute("unknown_mythical_design")

    def test_03_mesh_phrase_first_and_europe_pmc_translation(self):
        ents_ir = MeSHQueryExpander.extract_mesh_entities("insulin resistance in type 2 diabetes")
        meshes_ir = {e["mesh"] for e in ents_ir}
        self.assertIn("Insulin Resistance", meshes_ir)
        self.assertNotIn("Drug Resistance, Neoplasm", meshes_ir)

        ents_panc = MeSHQueryExpander.extract_mesh_entities("acute pancreatitis biomarkers")
        meshes_panc = {e["mesh"] for e in ents_panc}
        self.assertIn("Pancreatitis", meshes_panc)
        self.assertNotIn("Pancreatic Neoplasms", meshes_panc)

        with self.assertRaises(UnmappedTopicKeywordsError):
            MeSHQueryExpander.build_tier1_precision_mesh_query("یک موضوع کاملا عمومی در حوزه سلامت اجتماعی")

        epmc = EuropePMCAdapter().translate_query('"Diabetes Mellitus"[MeSH Terms] AND "Metformin"[Title/Abstract]')
        self.assertIn('(MESH:"Diabetes Mellitus" OR KW:"Diabetes Mellitus")', epmc)
        self.assertIn('(TITLE:"Metformin" OR ABS:"Metformin")', epmc)

    def test_04_verification_cache_isolation_and_xml_guard(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate = LiveReferenceVerificationGate(cache_dir=tmpdir)
            res_dummy = gate.verify_single_reference({"doi": "10.1000/182", "title": "Dummy test title for verification"}, mode="auto")
            self.assertFalse(res_dummy["is_verified"])
            self.assertEqual(res_dummy["status"], "FABRICATED_OR_DUMMY_DOI")

        self.assertEqual(FullTextRetrievalEngine.clean_jats_xml('<!DOCTYPE foo [<!ENTITY xxe "bad">]><article/>'), "")

    def test_05_omml_math_and_docx_inspection_report(self):
        omml_native = NativeOmmlMathEngine._convert_latex_to_omml_body_native(r"\sum_{i=1}^{n} \left[\frac{\sqrt[3]{x_i^2}}{y_i}\right]")
        self.assertIn("<m:nary>", omml_native)
        self.assertIn("<m:d>", omml_native)
        omml = NativeOmmlMathEngine.convert_latex_to_omml(r"$$\sum_{i=1}^{n} \left[\frac{\sqrt[3]{x_i^2}}{y_i}\right]$$", is_display=True)
        self.assertIn("<m:nary>", omml)
        self.assertIn("<m:f>", omml)
        self.assertIn("<m:rad>", omml)
        self.assertIn("<m:sSubSup>", omml)

        uni_currency = NativeOmmlMathEngine.clean_text_of_latex("Cost is $2.15 and $100 per dose.")
        self.assertIn("$2.15", uni_currency)
        self.assertIn("$100", uni_currency)

        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            docx_path = os.path.join(tmpdir, "proposal.docx")
            sections = ["# عنوان تست\n\n"]
            for idx in range(1, 29):
                if idx == 22:
                    sections.append("## ۲۲. حجم نمونه و روش محاسبه آن\n\n$$n = \\frac{1.96^2 \\times 0.5^2}{0.05^2} = 385$$\n\nبا استفاده از G*Power محاسبه شد.\n\n")
                else:
                    sections.append(f"## {idx}. بخش آزمایشی {idx}\n\nمحتوای علمی بخش {idx} با فونت استاندارد.\n\n")
            sections.append("| ستون ۱ | ستون ۲ |\n| :--- | :--- |\n| مقدار ۱ | مقدار ۲ |\n")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write("".join(sections))
            build_proposal_docx(md_path, docx_path)
            rep_path = os.path.join(tmpdir, "DOCX_INSPECTION_REPORT.json")
            self.assertTrue(os.path.exists(rep_path))
            with open(rep_path, "r", encoding="utf-8") as rf:
                rep = json.load(rf)
            self.assertTrue(rep["hard_05_pass"])
            self.assertTrue(rep["hard_07_pass"])
            self.assertEqual(SchemaValidator.validate(rep, SchemaValidator.load_schema("DOCX_INSPECTION_REPORT_SCHEMA.json")), [])

    def test_06_humanizer_multiset_and_stateless_linter(self):
        passed, _ = DataInvariantGate.verify("n = 10 and n = 20", "n = 10 and n = 10")
        self.assertFalse(passed)

        linter = PersianMedicalTypographyLinter()
        out1 = linter.format_text("می شود (IC50 = 12.5 uM) در آپوپتوز")
        out2 = linter.format_text("می شود (IC50 = 12.5 uM) در آپوپتوز")
        self.assertEqual(out1, out2)
        self.assertIn("(IC50 = 12.5 uM)", out1)

    def test_07_sro_blocker_floor_and_audit_report_schema(self):
        blocker_finding = GoldfishFinding("TEST_BLK", "Blocker", "grant-methodology-biostatistics", "Sec 22", "desc", "fix")
        r1 = GoldfishReviewerResult(
            reviewer_id="grant-methodology-biostatistics",
            name_fa="داور متدولوژی",
            name_en="Methodology Reviewer",
            egm_lens="Design",
            status="completed",
            nih_score=3.5,
            paraphrase_summary="summary",
            findings=[blocker_finding],
        )
        sro_res = EGMStudySectionCoordinator.synthesize_grant_study_section({"r1": r1})
        self.assertGreater(sro_res.overall_nih_score, 2.0)
        self.assertEqual(sro_res.funding_verdict, "REVISION_REQUIRED")

        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            out_json = os.path.join(tmpdir, "AUDIT_REPORT.json")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write("## 1. موضوع\nتست\n## 2. بیان مسئله\nمتن علمی [1]\n## 28. منابع\n[1] Smith A. Test. 2024.")
            payload = build_final_audit_report_json(md_path, out_json)
            self.assertEqual(SchemaValidator.validate(payload, SchemaValidator.load_schema("AUDIT_REPORT_SCHEMA.json")), [])


if __name__ == "__main__":
    unittest.main()
