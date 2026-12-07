#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v143_10_full_audit_remediation.py - Regression Suite for Full Repo Audit (P0, P1, P2)

Locks all fixes identified during the line-by-line repository audit across:
- P0: generic_study_relationships, dynamic_protocol_designer, citation_graph_engine, context_slicer
- P1: verify_biostatistics, run_research_pipeline, generic_reference_auditor,
      pre_emptive_risk_of_bias_mitigator, proposal_readiness_gate, egm_study_section_subagents,
      proposal_structure_validator, docx_builder, numeric_entailment_gate,
      deterministic_proposal_gate, citation_tracker, core_policies
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


class TestV14310FullAuditRemediation(unittest.TestCase):
    def test_01_p0_generic_study_relationships_dir_a_dir_b(self):
        from generic_study_relationships import GenericStudyRelationshipEngine

        studies = [
            {
                "study_id": "S1",
                "model_system": "MCF-7",
                "intervention_agent": "Metformin",
                "outcome_measures": "Apoptosis",
                "study_design": "IN_VITRO_EXPERIMENTAL",
                "primary_findings": "Increases apoptosis",
                "effect_direction": "positive",
                "year": 2022,
            },
            {
                "study_id": "S2",
                "model_system": "MCF-7",
                "intervention_agent": "Metformin",
                "outcome_measures": "Apoptosis",
                "study_design": "IN_VITRO_EXPERIMENTAL",
                "primary_findings": "Increases apoptosis",
                "effect_direction": "positive",
                "year": 2024,
            },
        ]
        graph = GenericStudyRelationshipEngine.build_relationship_graph(studies)
        self.assertGreaterEqual(graph["total_edges"], 1)
        rel_types = {e["relationship_type"] for e in graph["edges"]}
        self.assertIn("DIRECT_REPLICATION", rel_types)

    def test_02_p0_dynamic_protocol_designer_narrative_ethics_returns_str(self):
        from dynamic_protocol_designer import DynamicProtocolDesigner

        model = {"framework": "NARRATIVE_REVIEW_SANRA", "target_condition": {"name_fa": "دیابت"}}
        ethics = DynamicProtocolDesigner.generate_dynamic_ethics_subsections(model)
        self.assertIsInstance(ethics, str)
        self.assertIn("SANRA 2019", ethics)

        stat_plan = DynamicProtocolDesigner.generate_statistical_plan(model)
        self.assertIsInstance(stat_plan, dict)
        self.assertIn("primary_analysis", stat_plan)

    def test_03_p0_citation_graph_engine_add_seed_paper_re(self):
        from citation_graph_engine import CitationGraphEngine

        engine = CitationGraphEngine(offline_mode=True)
        # Should not raise NameError for missing `import re`
        nid = engine.add_seed_paper(
            "https://doi.org/10.1000/example.2024.1",
            metadata={"title": "Seed Paper", "doi": "10.1000/example.2024.1", "year": 2024},
        )
        self.assertIsNotNone(nid)
        self.assertIn(nid, engine.seed_ids)

    def test_04_p0_context_slicer_allows_large_persian_sections_forbids_ledger(self):
        from context_slicer import _load_safe_json

        with tempfile.TemporaryDirectory() as tmpdir:
            large_sec_path = os.path.join(tmpdir, "proposal_sections.json")
            payload = {"2": "پیشنهاد پژوهشی " * 4000}
            with open(large_sec_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False)
            self.assertGreater(os.path.getsize(large_sec_path), 50_000)

            loaded = _load_safe_json(large_sec_path)
            self.assertIn("2", loaded)

            ledger_path = os.path.join(tmpdir, "EVIDENCE_LEDGER.json")
            with open(ledger_path, "w", encoding="utf-8") as f:
                json.dump({}, f)
            with self.assertRaises(PermissionError):
                _load_safe_json(ledger_path)

    def test_05_p1_verify_biostatistics_dropout_rate_and_attrition_rate(self):
        from verify_biostatistics import SampleSizeCalculator

        res_base = SampleSizeCalculator.compute("health_systems", {"p": 0.30, "d": 0.05, "alpha": 0.05})
        res_drop = SampleSizeCalculator.compute(
            "health_systems", {"p": 0.30, "d": 0.05, "alpha": 0.05, "dropout_rate": 0.15}
        )
        res_attr = SampleSizeCalculator.compute(
            "health_systems", {"p": 0.30, "d": 0.05, "alpha": 0.05, "attrition_rate": 0.15}
        )
        self.assertGreater(res_drop.total_n, res_base.total_n)
        self.assertEqual(res_drop.total_n, res_attr.total_n)

    def test_06_p1_generic_reference_auditor_chou_author_not_overwritten(self):
        from generic_reference_auditor import EvidenceDrivenParagraphBuilder

        study = {
            "pmid": "99887766",
            "title": "Epidemiology of diabetes complications in primary care",
            "authors": ["Chou W", "Lee K"],
            "year": 2024,
            "journal": "Diabetes Care",
            "abstract": "Prevalence of retinopathy was 18.4% among 420 patients.",
            "citation_number": 1,
        }
        para = EvidenceDrivenParagraphBuilder.build_literature_paragraph(study, 1)
        self.assertNotIn("اثر میانه", para)
        self.assertNotIn("Combination Index", para)

    def test_07_p1_pre_emptive_rob_no_epistemic_inflation(self):
        from pre_emptive_risk_of_bias_mitigator import BaselinePaperQualityAuditor

        eval_res = BaselinePaperQualityAuditor.evaluate_paper(
            {
                "pmid": "12345678",
                "title": "Cancer prevalence observational survey",
                "abstract": "Observational survey of cancer incidence in clinics.",
                "verified": True,
            }
        )
        self.assertEqual(eval_res["domains"]["d1_randomization"], "UNCLEAR_RISK")

        table = BaselinePaperQualityAuditor.render_markdown_table(
            [
                {
                    "title": "Study A",
                    "pmid": "1",
                    "overall_rob": "HIGH_RISK",
                    "domains": {
                        "d1_randomization": "UNCLEAR_RISK",
                        "d2_blinding": "UNCLEAR_RISK",
                        "d3_controls_rigor": "HIGH_RISK",
                        "d4_replication_reporting": "UNCLEAR_RISK",
                    },
                }
            ],
            framework="in_vitro",
        )
        self.assertIn("⚪ گزارش‌نشده در چکیده", table)
        self.assertIn("🔴 نامعتبر / پرریسک (Cat 3)", table)
        self.assertNotIn("🟢 استاندارد نمایه", table)

    def test_08_p1_egm_subagents_blocker_count_dash_and_narrative(self):
        from egm_study_section_subagents import (
            EGMStudySectionCoordinator,
            build_final_audit_report_json,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write("## ۱. عنوان\nمرور روایتی SANRA 2019\n## ۲۸. منابع\n[1] Smith J. 2024;10:12–18.\n")
            det_path = os.path.join(tmpdir, "DETERMINISTIC_GATE_REPORT.json")
            with open(det_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "passed": False,
                        "blocker_count": 2,
                        "defects": [
                            {"sec": 2, "sev": "Blocker", "code": "UNVERIFIED_QUANTITATIVE_CLAIM", "issue": "x", "fix": "y"},
                            {"sec": 22, "sev": "Blocker", "code": "BIOSTATS_N_MISMATCH", "issue": "x", "fix": "y"},
                        ],
                    },
                    f,
                )
            out_json = os.path.join(tmpdir, "AUDIT_REPORT.json")
            rep = build_final_audit_report_json(md_path, out_json)
            self.assertGreaterEqual(rep["blocker_count"], 2)
            self.assertFalse(rep["hard_constraints"]["HARD-02"])
            self.assertFalse(rep["hard_constraints"]["HARD-03"])

        # Academic style should ignore page ranges (12–18) and Sec 28 en-dashes
        style_res = EGMStudySectionCoordinator.evaluate_academic_style_and_voice(
            {2: "در بازه 12–18 سال مطالعه شد. در بخش دوم بررسی شد. در گام سوم تحلیل شد. در پایان نتیجه ثبت گردید. جمله پنجم کوتاه است.", 28: "[1] A. 2024;1:10–20. — [2] B. 2024;2:30–40."},
            {},
        )
        self.assertNotIn("EXCESSIVE_EM_DASH_USAGE", [f.issue_name for f in style_res.findings])

        # Methodology should not flag narrative_review with UNSPECIFIED_CONTROL_GROUPS_OR_CONFOUNDERS
        meth_res = EGMStudySectionCoordinator.evaluate_methodology_and_biostatistics(
            {11: "جدول متغیرها", 22: "مرور روایتی SANRA 2019", 23: "سنتز روایی SANRA", 27: "جستجوی نظام‌مند و نقد منابع و سوگیری انتخاب"},
            {"study_family": "narrative_review"},
        )
        self.assertNotIn("UNSPECIFIED_CONTROL_GROUPS_OR_CONFOUNDERS", [f.issue_name for f in meth_res.findings])

    def test_09_p1_structure_validator_numbered_vancouver_and_docx_builder_currency(self):
        from proposal_structure_validator import ProposalStructureValidator
        from docx_builder import add_formatted_bidi_text
        from docx import Document

        secs = "\n".join(f"## {i}. بخش {i}\nمتن نمونه" for i in range(1, 28))
        refs = "\n".join(f"{i}. Author{i} A. Title {i}. Journal. 2024." for i in range(1, 17))
        full_md = f"{secs}\n## ۲۸. منابع\n{refs}\n"
        val = ProposalStructureValidator.validate_28_section_text(full_md)
        self.assertTrue(val.get("reference_count_valid"))
        self.assertIsNone(val.get("reference_ceiling_violation"))
        self.assertEqual(val.get("reference_count"), 16)

        doc = Document()
        p = doc.add_paragraph()
        add_formatted_bidi_text(p, "هزینه معادل $10k/QALY and $20k/QALY برآورد شد.")
        joined = "".join(r.text for r in p.runs)
        self.assertIn("10k/QALY", joined)
        self.assertIn("20k/QALY", joined)

    def test_10_p1_part1_gates_numeric_hard04_citation_and_core_policies(self):
        from numeric_entailment_gate import run_numeric_entailment_gate
        from deterministic_proposal_gate import run_deterministic_gate
        from citation_tracker import CitationTracker
        from core_policies import classify_study_archetype

        # Numeric gate: ignore non-empirical Persian qualifiers, PMID/DOI, and allow rounding
        cards = {"cards": [{"cite_id": "R01", "verified_quantitative_findings": [{"value": "42.34%"}]}]}
        res_num = run_numeric_entailment_gate(
            {2: "در بیماران دیابت نوع ۲ در فاز ۲ پس از ۴۸ ساعت، میزان بهبودی 42.3% بود (PMID: 39123456, DOI: 10.1000/abc.2024) [1]."},
            cards,
        )
        self.assertTrue(res_num["passed"], f"Unexpected blocker: {res_num}")

        # Deterministic gate: scoping_review oncology topic in Sec 1-4 should NOT trigger HARD_04_DOMAIN_CONTAMINATION
        md_scoping = "## ۱. عنوان\nمرور دامنه‌ای PRISMA-ScR رده سلولی MCF-7\n## ۲. بیان مسئله\nمطالعات سلولی\n## ۱۳. روش\nجستجو در پایگاه‌ها\n"
        gate_res = run_deterministic_gate(md_scoping, proposal_spec={"study_family": "scoping_review"})
        hard04 = [d for d in gate_res["defects"] if d["code"] == "HARD_04_DOMAIN_CONTAMINATION"]
        self.assertEqual(hard04, [])

        # CitationTracker: en-dash range [1–3] reindexed cleanly
        tracker = CitationTracker()
        for i in range(1, 4):
            tracker.register_reference(str(i), {"title": f"Paper {i}", "authors": ["A"], "year": 2024, "pmid": str(100 + i)})
        reidx = tracker.reindex_document("متن [1–3].", bibliography=tracker._registered_references)
        self.assertEqual(reidx.orphan_citations_count, 0)
        self.assertIn("[1-3]", reidx.rewritten_text)

        # core_policies: scoping_review takes priority over narrative mention
        arch = classify_study_archetype({"topic": "مرور دامنه‌ای PRISMA-ScR (برخلاف مرور روایتی)"})
        self.assertEqual(arch, "scoping_review")

    def test_11_p0_numeric_gate_pval_direction_and_thousands_sep(self):
        from numeric_entailment_gate import run_numeric_entailment_gate

        # p > 0.05 in card MUST NOT validate p < 0.05 in text
        cards_ns = {"cards": [{"cite_id": "R01", "verified_quantitative_findings": [{"verbatim_quote": "no significant difference (p > 0.05), OR = 1.1"}]}]}
        res_fake_sig = run_numeric_entailment_gate({2: "کاهش معنی‌دار (p < 0.05) مشاهده شد [1]."}, cards_ns)
        self.assertFalse(res_fake_sig["passed"])

        # p = 0.001 in card MUST validate p < 0.01 in text, while fake OR = 0.05 in same sentence MUST fail
        cards_sig = {"cards": [{"cite_id": "R01", "verified_quantitative_findings": [{"verbatim_quote": "OR = 2.4, p = 0.001, 2480301 cases"}]}]}
        res_valid = run_numeric_entailment_gate({2: "تعداد ۲٬۴۸۰٬۳۰۱ مورد با p < 0.01 گزارش شد [1]."}, cards_sig)
        self.assertTrue(res_valid["passed"], f"Unexpected blocker: {res_valid}")
        res_sneaky_or = run_numeric_entailment_gate({2: "مقدار OR = 0.05 و p < 0.05 گزارش شد [1]."}, cards_sig)
        self.assertFalse(res_sneaky_or["passed"])

    def test_12_p1_qa_gate_narrative_sanra_and_role_range_expansion(self):
        from multi_dimensional_qa_gate import MultiDimensionalQAGate
        from citation_tracker import EvidenceRoleClaimBindingGate

        qa = MultiDimensionalQAGate.execute_scientific_release_gate(
            research_model={"framework": "NARRATIVE_REVIEW_SANRA", "interventions_or_exposures": [{"name": "A"}], "primary_outcomes": [{"name": "B"}]},
            reference_audit={"total_verified": 10},
            claim_audit={"passed": True},
            methodology_audit={"passed": True},
            output_artifacts={"passed": True},
        )
        self.assertEqual(qa["gates"]["GATE_1_RESEARCH"]["status"], "PASS")

        bib = {str(i): {"evidence_role": "IN_VITRO_PRECLINICAL", "pmid": str(100 + i)} for i in range(1, 4)}
        role_res = EvidenceRoleClaimBindingGate.audit_document_sections(
            {13: "متن روش با [MeSH Terms] و استناد [1-3]."},
            bib,
        )
        self.assertEqual(role_res["violations"], [])

    def test_13_p0_validate_blueprint_pval_direction_and_sro_blockers(self):
        from validate_blueprint import validate_blueprint
        from egm_study_section_subagents import build_final_audit_report_json

        cards = {"cards": [{"cite_id": "R01", "verified_quantitative_findings": [{"verbatim_quote": "no effect (p > 0.05)"}]}]}
        bp_bad = {
            "aim_variable_matrix": [{"aim": "Reduce mortality", "variable": "Mortality", "role": "dependent", "instrument": "EHR", "stat_test": "Log-rank"}],
            "claim_evidence_matrix": [{"claim": "Significant reduction", "cite_id": "R01", "exact_number": "p < 0.05"}],
        }
        bp_res = validate_blueprint(bp_bad, cards)
        self.assertFalse(bp_res["passed"])
        self.assertTrue(any("NUMBER_NOT_IN_CARD" in e for e in bp_res["errors"]), f"Expected NUMBER_NOT_IN_CARD, got {bp_res['errors']}")

        cards_sig = {"cards": [{"cite_id": "R01", "verified_quantitative_findings": [{"verbatim_quote": "OR = 2.1, p = 0.001"}]}]}
        bp_ok = {
            "aim_variable_matrix": [{"aim": "Reduce mortality", "variable": "Mortality", "role": "dependent", "instrument": "EHR", "stat_test": "Log-rank"}],
            "claim_evidence_matrix": [{"claim": "Significant reduction", "cite_id": "R01", "exact_number": "p < 0.05"}],
        }
        self.assertTrue(validate_blueprint(bp_ok, cards_sig)["passed"])

        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write("## ۱. عنوان\nطرح\n## ۲۸. منابع\n[1] Smith J. 2024.\n")
            det_path = os.path.join(tmpdir, "DETERMINISTIC_GATE_REPORT.json")
            with open(det_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "passed": False,
                        "blocker_count": 1,
                        "defects": [{"sec": 22, "sev": "Blocker", "code": "BIOSTATS_UNVERIFIED_OR_INCOMPLETE", "issue": "x", "fix": "y"}],
                    },
                    f,
                )
            rep = build_final_audit_report_json(md_path, os.path.join(tmpdir, "AUDIT_REPORT.json"), sro_score=1.4, sro_verdict="APPROVED_FUNDABLE")
            self.assertFalse(rep["approved"])
            self.assertFalse(rep["can_deliver_gate_2"])
            self.assertFalse(rep["hard_constraints"]["HARD-03"])

    def test_14_p1_protocol_designer_norm_synthesis_directions_and_claimed_n(self):
        from dynamic_protocol_designer import DynamicProtocolDesigner
        from generic_evidence_synthesis import GenericEvidenceSynthesizer
        from verify_biostatistics import BiostatisticalValidator

        # DynamicProtocolDesigner normalizes NARRATIVE_REVIEW_SANRA and fails closed on empty health_systems
        nar_plan = DynamicProtocolDesigner.calculate_sample_size_plan("NARRATIVE_REVIEW_SANRA")
        self.assertEqual(nar_plan["design_type"], "NARRATIVE_REVIEW")
        hs_plan = DynamicProtocolDesigner.calculate_sample_size_plan("health_systems", {})
        self.assertEqual(hs_plan["status"], "SAMPLE_SIZE_REQUIRES_INPUT")

        # GenericEvidenceSynthesizer detects INCREASED vs DECREASED
        synth = GenericEvidenceSynthesizer.build_thematic_comparative_synthesis(
            {"topic": "Test"},
            [
                {"pmid": "1", "effect_direction": "INCREASED"},
                {"pmid": "2", "effect_direction": "DECREASED"},
            ],
        )
        self.assertEqual(len(synth["divergent_findings_resolved"]), 1)

        # BiostatisticalValidator.extract_claimed_n prioritizes total N over per-arm n
        self.assertEqual(BiostatisticalValidator.extract_claimed_n("حجم نمونه نهایی ۱۲۸ نفر (n = 64 در هر بازو)"), 128)


if __name__ == "__main__":
    unittest.main()
