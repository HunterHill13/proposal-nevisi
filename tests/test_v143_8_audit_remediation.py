#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v143_8_audit_remediation.py - Comprehensive Regression Suite for v14.3.8
Covers all P0 (8), P1 (10), and P2 (5) audit remediation tickets.
"""

import json
import os
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(TESTS_DIR, ".."))
SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from core_policies import SECTION_SPECS
from citation_graph_engine import CitationGraphEngine
from biomedical_concept_graph import BiomedicalConceptGraph
from sro_aggregator import aggregate_study_section
from deterministic_proposal_gate import run_deterministic_gate
from docx_builder import DocxBuilder, build_proposal_docx
from verify_biostatistics import (
    BiostatisticalValidator,
    SampleSizeCalculator,
    _ncf_power,
    compute_buderer_sample_size,
    compute_health_systems_sample_size,
    generate_biostats_report,
)
from relevance_screener import (
    extract_scoped_quantitative_findings,
    screen_paper_relevance,
)
from pre_emptive_risk_of_bias_mitigator import PreEmptiveRiskOfBiasMitigator
from multi_dimensional_qa_gate import MultiDimensionalQAGate
from mock_grant_review_panel import MockGrantReviewPanel
from generic_study_family_detector import StudyFamilyDetector
from graph_entailment_gate import GraphEntailmentGate
from build_evidence_cards import assert_llm_input_safe, build_evidence_cards
from persian_medical_typography_linter import (
    PersianMedicalTypographyLinter,
    lint_section11_variable_table,
)
from project_organizer import FILE_ROUTING_MAP
from section_patcher import apply_section_patches
from biological_mechanism_adversarial_verifier import BiologicalMechanismAdversarialVerifier
from mesh_query_expander import MeSHQueryExpander
from citation_tracker import CitationTracker, detect_uncited_factual_claims


def _make_28_sections(overrides=None):
    secs = {}
    for sid in sorted(SECTION_SPECS.keys()):
        secs[sid] = f"متن علمی بخش {sid} برای بررسی آزمایشی."
    secs[2] = "مطالعات قبلی نشان داده‌اند [1] و همچنین یافته‌های دیگر [2-4] و [5] تایید شده‌اند."
    secs[22] = "حجم نمونه نهایی برابر با n = 24 است. E = (24 - 1) - 0 - (4 - 1) = 20 در بازه [10, 20]."
    secs[28] = (
        "1. Smith J.A., Doe R.B. Study one. J Med. 2024;10(1):1-5. PMID: 12345678.\n"
        "2. Lee K., Kim H. Study two. J Med. 2024.\n"
        "3. Park S., Chen M. Study three. J Med. 2024.\n"
        "4. Wang L., Liu Y. Study four. J Med. 2024.\n"
        "5. Patel R., Shah N. Study five. J Med. 2024."
    )
    if overrides:
        secs.update(overrides)
    return "\n\n".join(f"## {sid}. {SECTION_SPECS[sid].fa_title}\n{secs[sid]}" for sid in sorted(secs.keys()))


class TestV1438AuditRemediation(unittest.TestCase):
    def test_01_citation_graph_none_quarantine_safety(self):
        engine = CitationGraphEngine(topic_query="test")
        n1 = engine._ingest_openalex_work(
            {
                "id": "https://openalex.org/W1",
                "title": None,
                "publication_year": None,
                "primary_location": None,
                "locations": [],
                "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/99887766"},
                "authorships": [],
                "referenced_works": ["https://openalex.org/W2"],
            },
            is_seed=True,
        )
        n2 = engine._ingest_openalex_work(
            {
                "id": "https://openalex.org/W2",
                "title": None,
                "publication_year": None,
                "primary_location": {"source": None},
                "locations": [],
                "ids": {},
                "authorships": [],
                "referenced_works": [],
            },
            is_seed=False,
        )
        self.assertEqual(engine.nodes[n1]["pmid"], "99887766")
        self.assertIsInstance(engine.compute_hummon_doreian_main_path(), list)
        ranked = engine.rank_frontier_candidates()
        self.assertEqual(len(ranked), 1)
        with tempfile.TemporaryDirectory() as tmpdir:
            html_path = os.path.join(tmpdir, "graph.html")
            engine.generate_cytoscape_html(html_path)
            self.assertTrue(os.path.exists(html_path))
            with open(html_path, "r", encoding="utf-8") as f:
                self.assertIn("if (!cy) return;", f.read())

    def test_02_biomedical_concept_graph_negation_preservation(self):
        g = BiomedicalConceptGraph()
        e1 = g.register_entity("INTERVENTION", "Drug A")
        e2 = g.register_entity("GENE_OR_PROTEIN", "Target B")
        claims = g.ingest_paper_abstract(
            "P1",
            "Negation Test",
            "Drug A did not inhibit Target B in this assay.",
            known_entities={"INTERVENTION": ["Drug A"], "GENE_OR_PROTEIN": ["Target B"]},
        )
        self.assertTrue(claims)
        self.assertTrue(all((c.get("relation") or c.get("relation_type")) == "NO_EFFECT_OR_NEGATED" for c in claims))
        paths = g.find_mechanistic_paths(e1, e2)
        self.assertEqual(paths, [])

    def test_03_sro_aggregator_fail_closed_and_severity(self):
        empty_plan = aggregate_study_section([])
        self.assertFalse(empty_plan["approved"])
        self.assertEqual(empty_plan["stop_reason"], "CRITICS_PENDING_OR_MISSING")

        det_plan = aggregate_study_section([], {"defects": []}, deterministic_only=True)
        self.assertFalse(det_plan["approved"])
        self.assertEqual(det_plan["stop_reason"], "DETERMINISTIC_GATE_PASSED_PENDING_CRITICS")

        mixed_plan = aggregate_study_section(
            [
                {
                    "score": 1.4,
                    "defects": [
                        {"sec": None, "sev": "Minor", "code": "C1", "quote": "q1", "issue": "i1", "fix": "f1"},
                        {"sec": "22-23", "sev": "blocker", "code": "C1", "quote": "q1", "issue": "i1", "fix": "f1"},
                        {"sec": 22, "sev": "Major", "code": "C1", "quote": "q2", "issue": "i2", "fix": "f2"},
                    ],
                }
            ]
        )
        self.assertEqual(mixed_plan["blocker_count"], 1)
        self.assertFalse(mixed_plan["approved"])
        # Distinct quotes preserved, duplicate collision upgraded to Blocker
        c1_22 = [d for d in mixed_plan["defects"] if d["code"] == "C1" and d["sec"] == 22]
        self.assertEqual(len(c1_22), 2)
        self.assertTrue(any(d["sev"] == "Blocker" for d in c1_22))

    def test_04_deterministic_proposal_gate_comprehensive(self):
        md_ok = _make_28_sections()
        bio = generate_biostats_report("in_vivo", {"total_n": 24, "final_n": 24}, {"groups": 4, "n_per_group": 6})
        rep_ok = run_deterministic_gate(md_ok, biostats_report=bio, proposal_spec={"study_family": "in_vivo"})
        codes_ok = {d["code"] for d in rep_ok["defects"]}
        self.assertNotIn("NON_MONOTONIC_CITATIONS", codes_ok)
        self.assertNotIn("ORPHAN_IN_TEXT_CITATION", codes_ok)
        self.assertNotIn("BIOSTATS_N_MISMATCH", codes_ok)

        # Premature et al. (<6), >6 without et al., "24 ساعت", ZWNJ, AI cliche, HARD-04, unbalanced $
        md_bad = _make_28_sections(
            {
                2: "شایان ذکر است که این روش می شود بررسی [1]. میزان $x + 1 نامتعادل است.",
                19: "سنجش MTT انجام شد.",
                22: "مدت پیگیری 24 ساعت است.",
                28: (
                    "1. Smith A., Doe B., et al. Premature. J Med. 2024.\n"
                    "2. A1, A2, A3, A4, A5, A6, A7. Too many. J Med. 2024."
                ),
            }
        )
        rep_bad = run_deterministic_gate(md_bad, biostats_report=bio, proposal_spec={"study_family": "clinical_rct"})
        codes_bad = {d["code"] for d in rep_bad["defects"]}
        self.assertIn("VANCOUVER_PREMATURE_ET_AL", codes_bad)
        self.assertIn("VANCOUVER_SIX_AUTHOR_RULE", codes_bad)
        self.assertIn("BIOSTATS_N_MISMATCH", codes_bad)
        self.assertIn("PERSIAN_ZWNJ_MISSING", codes_bad)
        self.assertIn("AI_CLICHE_DETECTED", codes_bad)
        self.assertIn("HARD_04_DOMAIN_CONTAMINATION", codes_bad)
        self.assertIn("UNBALANCED_INLINE_MATH", codes_bad)

    def test_05_docx_builder_multiline_math_and_inspector(self):
        md_text = _make_28_sections(
            {
                22: "فرمول:\n$$\nE = (N - 1) - B - (T - 1)\n$$\nحجم نمونه 24 است.",
            }
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "prop.md")
            docx_path = os.path.join(tmpdir, "prop.docx")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_text)
            build_proposal_docx(md_path, docx_path)
            insp = DocxBuilder.inspect_docx_file(docx_path, source_md_path=md_path)
            self.assertEqual(insp["leaked_latex_tokens"], [])
            self.assertTrue(insp["cover_page_present"])
            self.assertTrue(insp["all_tables_have_tblHeader"])
            self.assertTrue(insp["all_rows_have_cantSplit"])

            # Leak ** in prose and LaTeX inside a table cell
            from docx import Document
            doc = Document(docx_path)
            doc.add_paragraph("**leaked bold**")
            tbl = doc.add_table(rows=1, cols=1)
            tbl.cell(0, 0).text = r"\frac{1}{2}"
            bad_docx = os.path.join(tmpdir, "bad.docx")
            doc.save(bad_docx)
            bad_insp = DocxBuilder.inspect_docx_file(bad_docx)
            self.assertFalse(bad_insp["hard_07_pass"])
            self.assertTrue(len(bad_insp["leaked_latex_tokens"]) > 0)

    def test_06_verify_biostatistics_catch22_mead_and_stability(self):
        res_vivo = BiostatisticalValidator.verify_sample_size(
            "معادله مید: E = (24 - 1) - 0 - (4 - 1) = 20 و N = 24", study_family="in_vivo"
        )
        self.assertEqual(res_vivo["coherence_status"], "PASS")
        res_vivo2 = BiostatisticalValidator.verify_sample_size(
            "معادله مید: E = 23 - 0 - 3 = 20 و N = 24", study_family="in_vivo"
        )
        self.assertEqual(res_vivo2["coherence_status"], "PASS")
        res_diag = BiostatisticalValidator.verify_sample_size(
            "فرمول بودرر با حساسیت مورد انتظار 0.85 و ویژگی 0.90 و شیوع 0.20 و alpha = 0.05 و n = 200",
            study_family="diagnostic",
        )
        self.assertEqual(res_diag["coherence_status"], "PASS")
        res_hs = BiostatisticalValidator.verify_sample_size(
            "فرمول کوکران با alpha = 0.05 و دقت 0.05 و n = 385", study_family="health_systems"
        )
        self.assertEqual(res_hs["coherence_status"], "PASS")

        # _ncf_power at ncp=1500
        pwr = _ncf_power(3.0, 60.0, 1500.0, 0.05)
        self.assertGreater(pwr, 0.99)

        # Invalid inputs raise ValueError (no ZeroDivisionError)
        with self.assertRaises(ValueError):
            compute_buderer_sample_size(0.8, 0.9, 0.0, 0.05)
        with self.assertRaises(ValueError):
            compute_health_systems_sample_size(0.5, 0.0)
        with self.assertRaises(ValueError):
            SampleSizeCalculator.compute("clinical_rct", {"p1": 0.5, "p2": 0.5})
        with self.assertRaises(ValueError):
            SampleSizeCalculator.compute("clinical_rct", {"hr": 1.0, "event_rate": 0.5})

        hs_deff1 = compute_health_systems_sample_size(0.2, 0.05, deff=1.0, num_predictors=5, event_rate=0.2)
        hs_deff15 = compute_health_systems_sample_size(0.2, 0.05, deff=1.5, num_predictors=5, event_rate=0.2)
        self.assertGreater(hs_deff15["n_multivariable"], hs_deff1["n_multivariable"])

        _, p_sens, _, has_p_sens = BiostatisticalValidator.extract_alpha_power("حساسیت 80% و ویژگی 90%")
        self.assertFalse(has_p_sens)
        _, p_val, _, has_p_val = BiostatisticalValidator.extract_alpha_power("توان آزمون 90% لحاظ شد.")
        self.assertTrue(has_p_val)
        self.assertAlmostEqual(p_val, 0.90)

    def test_07_relevance_screener_hardening(self):
        text = "Abstract\nCells showed IC50 = 12.5 μM.\n100 μg/ml streptomycin.\nReferences\nSmith 2020. 50 mg/kg."
        findings = extract_scoped_quantitative_findings(text)
        vals = [f["value"] for f in findings]
        self.assertIn("12.5 μM", vals)
        self.assertNotIn("100 μg/ml", vals)
        self.assertNotIn("50 mg/kg", vals)

        scr_marker = screen_paper_relevance(
            {"pmid": "1", "title": "CD4+ and IL-1β in asthma", "abstract": ""},
            intervention_terms=["IL-1β"],
            disease_or_model_terms=["CD4+"],
        )
        self.assertEqual(scr_marker["tier"], "A")

        scr_desc = screen_paper_relevance(
            {"pmid": "2", "title": "Diagnostic accuracy of troponin in sepsis", "abstract": "sensitivity"},
            intervention_terms=[],
            disease_or_model_terms=["troponin", "sepsis"],
        )
        self.assertEqual(scr_desc["tier"], "A")

    def test_08_rob_qa_gate_and_mock_panel(self):
        md_nar = _make_28_sections(
            {
                6: "1. هدف اول آلفا\n2. هدف دوم بتا\n3. هدف سوم گاما",
                13: "مرور روایتی ساختاریافته بر اساس SANRA با جستجوی PubMed و ارزیابی نقادانه.",
                14: "مرور روایتی (Narrative Review)",
                18: "معیارهای خروج مقالات نامرتبط و تکراری.",
                19: "چک‌لیست ارزیابی نقادانه SANRA.",
                27: "جستجوی نظام‌مند و مقایسه شواهد موافق و مخالف.",
            }
        )
        rob = PreEmptiveRiskOfBiasMitigator.audit_proposal(md_nar, context={"study_family": "narrative_review"})
        self.assertTrue(rob.is_acceptable)
        self.assertIn("SANRA", rob.domain_evaluations["PERFORMANCE_BIAS"].domain_title_en)
        qa = MultiDimensionalQAGate.execute_scientific_release_gate(
            {"framework": "NARRATIVE_REVIEW", "interventions_or_exposures": ["x"], "primary_outcomes": ["y"]},
            {"retracted_papers_count": 0, "padding_detected_count": 0, "unverified_references_count": 0},
            {"unverified_claims_count": 0},
            {"is_complete": True},
            {"docx_valid": True},
        )
        self.assertEqual(qa["gates"]["GATE_1_RESEARCH"]["status"], "PASS")

        secs = MockGrantReviewPanel.parse_proposal_sections(
            "## ۶. اهداف جزیی\n1. هدف اول الفبا\n2. هدف دوم بتا\n3. هدف سوم زتا\n"
            "## ۱۱. جدول متغیرها\nمتغیرها\n## ۱۳. روش اجرا\nالفبا و بتا\n## ۲۷. روش انجام\nالفبا و بتا"
        )
        drift = MockGrantReviewPanel.evaluate_inter_section_drift(secs)
        self.assertIn("dynamic_aim_3", drift["unaligned_aims_in_methods"])
        self.assertNotIn("dynamic_aim_1", drift["unaligned_aims_in_methods"])

    def test_09_study_family_detector_and_graph_entailment_gate(self):
        studies = [{"study_id": "S0", "title": "UK Biobank analysis", "abstract": "UK Biobank"}] + [
            {"study_id": f"S{i}", "title": f"Independent Cohort {i}", "abstract": f"Hospital {i}"}
            for i in range(1, 10)
        ]
        rep = StudyFamilyDetector.evaluate_evidence_independence(studies)
        self.assertEqual(rep["independent_evidence_streams"], 10)

        t1 = StudyFamilyDetector.extract_trial_registrations("NCT03057977")
        t2 = StudyFamilyDetector.extract_trial_registrations("nct03057977")
        self.assertEqual(t1, t2)

        gate = GraphEntailmentGate(citation_graph={"nodes": [{"pmid": "123456"}, {"pmid": "123456789"}]})
        r_pmid6 = gate.audit_sentence("Evidence from PMID: 123456 supports this.")
        r_pmid9 = gate.audit_sentence("Evidence from PMID: 123456789 supports this.")
        self.assertEqual(r_pmid6["status"], "ACCEPT")
        self.assertEqual(r_pmid9["status"], "ACCEPT")

        r_fluff = gate.audit_sentence("It is worth noting that in 2024 this plays a crucial role in biology.")
        self.assertEqual(r_fluff["status"], "REJECT")

        sec_res = gate.audit_section("Sec2", "آیا این روش موثر است؟ بله در مطالعه PMID: 123456 بررسی شد.")
        self.assertEqual(sec_res["total_sentences"], 2)

    def test_10_p2_and_p1_remaining_checks(self):
        cards = build_evidence_cards(
            [
                {
                    "pmid": "111222",
                    "doi": "10.1000/test",
                    "title": "Test Paper",
                    "authors": ["Smith A"],
                    "journal": "",
                    "year": 2024,
                    "citable": True,
                    "volume": "10",
                    "issue": "2",
                    "pages": "15-22",
                }
            ]
        )
        vref = cards["cards"][0]["vancouver_ref"]
        self.assertNotIn("..", vref)
        self.assertIn("PMID: 111222", vref)
        self.assertIn("DOI: 10.1000/test", vref)
        with self.assertRaises(PermissionError):
            assert_llm_input_safe("EVIDENCE_LEDGER.json")

        linter = PersianMedicalTypographyLinter()
        self.assertIn("2024", linter.format_text("بر اساس گزارش (Bray et al., 2024) میزان بروز افزایش یافت."))

        sec11_md = (
            "## ۵. تعریف واژه‌ها\nتعریف\n"
            "## ۱۱. جدول متغیرها\n"
            "| متغیر | ماهیت | واحد |\n| :--- | :--- | :--- |\n"
            "| سنجش MTT | کمی | درصد |\n| نرم‌افزار SPSS | کیفی | نسخه |\n| چک‌لیست PRISMA | کیفی | گزارش کیفی |"
        )
        self.assertTrue(lint_section11_variable_table(sec11_md)["is_consistent"])

        self.assertIn("EVIDENCE_CARDS.json", FILE_ROUTING_MAP["evidence"])
        self.assertIn("proposal_sections.json", FILE_ROUTING_MAP["proposal"])
        self.assertIn("RUN_TOKEN_REPORT.json", FILE_ROUTING_MAP["policies"])

        with tempfile.TemporaryDirectory() as tmpdir:
            sjson = os.path.join(tmpdir, "proposal_sections.json")
            out = apply_section_patches({"1": "A"}, {"1": "B"}, sections_json_path=sjson)
            self.assertEqual(out["1"], "B")

        c1 = BiologicalMechanismAdversarialVerifier.check("Bcl-2 does not induce apoptosis in cancer cells")
        self.assertNotEqual(c1.status, "CONTRADICTED")
        chain = BiologicalMechanismAdversarialVerifier.verify_mechanistic_chain(
            "Drug A",
            "Bcl-2",
            "apoptosis",
            evidence_records=[{"pmid": "1", "title": "", "abstract": "Drug A inhibits Bcl-2 without affecting normal cells."}],
        )
        self.assertEqual(chain.edges[0].evidence_status, "ESTABLISHED")

        q_scopus = MeSHQueryExpander.to_scopus_wos_portable_query('("Breast Neoplasms"[MeSH Terms])')
        self.assertTrue(q_scopus.startswith("TITLE-ABS-KEY("))
        q_wos = MeSHQueryExpander.to_scopus_wos_portable_query('("Breast Neoplasms"[MeSH Terms])', target_db="wos")
        self.assertTrue(q_wos.startswith("TS=("))

        unc = detect_uncited_factual_claims(
            "## ۲. بیان مسئله\nمیزان بروز در گروه مداخله در مقایسه با کنترل با p < 0.05 کاهش 25% داشت [1]."
        )
        self.assertFalse(unc["has_uncited_claims"])


if __name__ == "__main__":
    unittest.main()
