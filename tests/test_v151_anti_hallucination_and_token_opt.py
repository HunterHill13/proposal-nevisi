#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v151_anti_hallucination_and_token_opt.py
Regression suite for v15.1 Anti-Hallucination, Gate Hardening & Token Optimization.
"""

import json
import os
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(TESTS_DIR)
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from biological_mechanism_adversarial_verifier import BiologicalMechanismAdversarialVerifier
from biomedical_concept_graph import BiomedicalConceptGraph
from build_evidence_cards import build_evidence_cards
from citation_graph_engine import CitationGraphEngine
from context_slicer import METHODOLOGY_SECTIONS, build_critic_slices, build_patch_slice
from core_policies import SECTION_SPECS
from deterministic_proposal_gate import _extract_authors_and_et_al, run_deterministic_gate
from methodology_research_subagent import MethodologyResearchSubagent


class TestV151Phase1AntiHallucination(unittest.TestCase):
    def test_01_identify_study_archetype_no_generic_in_vitro_fallback(self):
        generic_topic = "بررسی تاثیر دارو و مکانیسم اثر آن در درمان"
        self.assertEqual(
            MethodologyResearchSubagent.identify_study_archetype(generic_topic),
            "UNKNOWN_STUDY_ARCHETYPE",
        )

    def test_02_methodology_no_fabricated_numbers_and_sub_archetypes(self):
        # Usability without params should not fabricate L=0.31 / 30 users / SUS 68
        res_usa = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="ارزیابی کاربردپذیری سامانه پایش سلامت دیجیتال بیماران",
            context={},
        )
        self.assertEqual(res_usa.archetype, "USABILITY_AND_DIGITAL_HEALTH")
        self.assertTrue(res_usa.missing_protocol_inputs)
        joined_usa = json.dumps(res_usa.to_dict(), ensure_ascii=False)
        self.assertNotIn("0.31", joined_usa)
        self.assertNotIn("97.6%", joined_usa)
        self.assertNotIn("حداقل ۳۰ کاربر", joined_usa)

        # Health systems service_delivery should not force CHE/OOP/Kakwani
        res_hs = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="ارزیابی کیفیت خدمات اورژانس و رضایتمندی بیماران در بیمارستان‌های منتخب",
            context={"study_family": "health_systems", "sub_archetype": "service_delivery"},
        )
        self.assertEqual(res_hs.archetype, "HEALTH_SYSTEMS_AND_HEALTH_POLICY")
        joined_hs = json.dumps(res_hs.to_dict(), ensure_ascii=False)
        self.assertNotIn("کاکوانی", joined_hs)
        self.assertNotIn("کمرشکن", joined_hs)
        self.assertNotIn("پانل ۱۰ نفره", joined_hs)
        self.assertNotIn("پایلوت روی ۳۰ خانوار", joined_hs)

        # Epidemiological cohort should not be forced to Cross-Sectional
        res_epi = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="مطالعه کوهورت آینده‌نگر بررسی عوامل خطر بیماری قلبی",
            context={"sub_archetype": "cohort"},
        )
        self.assertEqual(res_epi.archetype, "EPIDEMIOLOGICAL_OBSERVATIONAL")
        joined_epi = json.dumps(res_epi.to_dict(), ensure_ascii=False)
        self.assertNotIn("مقطعی توصیفی-تحلیلی", joined_epi)
        self.assertNotIn("پایلوت اولیه روی ۲۰ نمونه", joined_epi)

        # Clinical trial surgical should not force Placebo / Pill count
        res_rct = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="کارآزمایی بالینی تصادفی‌شده مقایسه دو روش جراحی لاپاراسکوپی و باز",
            context={"sub_archetype": "surgical"},
        )
        self.assertIn(res_rct.archetype, ("CLINICAL_TRIAL_INTERVENTIONAL", "CLINICAL_TRIAL_OR_COHORT"))
        joined_rct = json.dumps(res_rct.to_dict(), ensure_ascii=False)
        self.assertNotIn("دارونما", joined_rct)
        self.assertNotIn("Placebo", joined_rct)
        self.assertNotIn("شمارش داروها", joined_rct)

        # Diagnostic imaging_ai should not force hemolysis / biopsy / ELISA
        res_diag = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="ارزیابی دقت تشخیصی مدل هوش مصنوعی روی تصاویر MRI مغز",
            context={"sub_archetype": "imaging_ai"},
        )
        self.assertIn(res_diag.archetype, ("DIAGNOSTIC_ACCURACY_AND_BIOMARKER", "DIAGNOSTIC"))
        joined_diag = json.dumps(res_diag.to_dict(), ensure_ascii=False)
        self.assertNotIn("همولیز شدید", joined_diag)
        self.assertNotIn("الایزا", joined_diag)

        # In vitro without num_groups/n_bio should report missing_protocol_inputs and have consistent passage range
        res_vitro = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="بررسی اثر هم‌افزایی کورکومین و سیس‌پلاتین در رده سلولی A549",
            target_model="A549",
            interventions=["Curcumin", "Cisplatin"],
            context={},
        )
        self.assertEqual(res_vitro.archetype, "IN_VITRO_CELLULAR_COMBINATION")
        self.assertTrue(res_vitro.missing_protocol_inputs)
        joined_vitro = json.dumps(res_vitro.to_dict(), ensure_ascii=False)
        self.assertFalse("پاساژهای ۳ تا ۱۵" in joined_vitro and "پاساژ ۳ تا ۱۰" in joined_vitro)

        # Scoping review internal consistency & no Risk Difference
        res_scope = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="مرور دامنه‌ای (Scoping Review) کاربردهای تله‌مدیسین بر پایه PRISMA-ScR",
            context={},
        )
        joined_scope = json.dumps(res_scope.to_dict(), ensure_ascii=False)
        self.assertNotIn("حداقل سه پایگاه", joined_scope)
        self.assertNotIn("Risk Difference", joined_scope)
        self.assertFalse("۱۰ درصد تصادفی" in joined_scope and "۱۰ مقاله" in joined_scope)

    def test_03_citation_graph_and_evidence_cards_integrity(self):
        # OpenAlex parsing: preserve >6 authors & >2000 char abstract
        engine = CitationGraphEngine()
        long_abs = "Results showed IC50 = 12.5 uM. " + ("word " * 500) + "Conclusion: p = 0.001."
        oa_work = {
            "id": "https://openalex.org/W12345",
            "title": "Test Paper",
            "publication_year": 2024,
            "authorships": [{"author": {"display_name": f"Author {i}"}} for i in range(9)],
            "abstract_inverted_index": {"Results": [0], "p=0.001": [1]},
            "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/99999999/"},
        }
        nid = engine._ingest_openalex_work(oa_work, is_seed=True)
        self.assertEqual(len(engine.nodes[nid]["authors"]), 7)
        self.assertEqual(engine.nodes[nid]["total_authors_count"], 9)
        # Direct abstract_text preservation check via _normalize_openalex_work if present, or build_evidence_cards
        cards_res = build_evidence_cards(
            papers=[
                {
                    "title": "Uncitable by default",
                    "pmid": "11111111",
                    "authors": [f"Auth {i}" for i in range(8)],
                    "year": 2024,
                    "abstract": long_abs,
                    "verified_quantitative_findings": [{"metric": f"m{i}", "value": str(i), "verbatim_quote": f"q{i}"} for i in range(6)],
                }
            ]
        )
        # citable defaults to False -> 0 citable cards!
        self.assertEqual(len(cards_res["cards"]), 0)

        # Citable=True keeps up to 6 quantitative findings
        cards_res2 = build_evidence_cards(
            papers=[
                {
                    "title": "Citable paper",
                    "pmid": "11111111",
                    "citable": True,
                    "authors": [f"Auth {i}" for i in range(8)],
                    "year": 2024,
                    "abstract": long_abs,
                    "verified_quantitative_findings": [{"metric": f"m{i}", "value": str(i), "verbatim_quote": f"q{i}"} for i in range(6)],
                }
            ]
        )
        self.assertEqual(len(cards_res2["cards"]), 1)
        self.assertEqual(len(cards_res2["cards"][0]["verified_quantitative_findings"]), 6)

    def test_04_biomedical_concept_graph_no_cross_sentence_fabrication(self):
        graph = BiomedicalConceptGraph()
        # Sentence 1 has Curcumin + 40%; Sentence 2 has Cisplatin (different sentence!)
        abstract = "Curcumin was administered at 40% concentration. Cisplatin was tested separately."
        graph.ingest_paper_abstract("PMID:1001", "Test Paper", abstract)
        # Should NOT fabricate Curcumin -> Cisplatin edge with 40%
        self.assertEqual(len(graph.relationships), 0)

        # Merging two papers on same edge preserves both papers' metrics
        s_id = graph.register_entity("DRUG", "Curcumin")
        t_id = graph.register_entity("TARGET", "NF-kB")
        graph.add_relationship(s_id, "INHIBITS", t_id, "PMID:1", {"IC50": "10 uM"})
        graph.add_relationship(s_id, "INHIBITS", t_id, "PMID:2", {"IC50": "25 uM"})
        rel = graph.relationships[0]
        self.assertIn("metrics_by_paper", rel)
        self.assertEqual(len(rel["metrics_by_paper"]), 2)

    def test_05_mechanism_verifier_persian_negation_and_redox(self):
        # Persian negation should NOT be flagged as CONTRADICTED
        res_fa = BiologicalMechanismAdversarialVerifier.check("پروتئین Bcl-2 آپوپتوز را القا نمی‌کند.")
        self.assertNotEqual(res_fa.status, "CONTRADICTED")

        # Cancer ROS reduction should be WARNING_REQUIRES_CONTEXT_CHECK, not CONTRADICTED
        res_redox = BiologicalMechanismAdversarialVerifier.verify_biphasic_redox_polarity(
            "در سلول‌های سرطانی ریه، ترکیب X با اثر آنتی‌اکسیدانی باعث کاهش ROS و القای آپوپتوز شد."
        )
        self.assertIsNotNone(res_redox)
        self.assertEqual(res_redox.status, "WARNING_REQUIRES_CONTEXT_CHECK")


class TestV151Phase2GateHardening(unittest.TestCase):
    def test_06_context_slicer_sec10_bracket_expansion_citation_map_and_caching(self):
        self.assertIn("10", METHODOLOGY_SECTIONS)
        sections = {str(i): f"متن بخش {i}" for i in range(1, 29)}
        sections["2"] = "شواهد قبلی [1-3] نشان داد."
        cards = {
            "cards": [
                {"cite_id": f"R{i:02d}", "pmid": str(1000 + i), "verified_quantitative_findings": []}
                for i in range(1, 16)
            ]
        }
        citation_map = {"1": "R01", "2": "R05", "3": "R14"}

        slices = build_critic_slices(sections, spec={"topic": "Test"}, biostats={"n_final": 50}, evidence_cards=cards)
        meth_keys = list(slices["methodology_slice"].keys())
        self.assertLess(meth_keys.index("compact_spec"), meth_keys.index("sections"))
        self.assertLess(meth_keys.index("biostats_report"), meth_keys.index("sections"))
        ev_keys = list(slices["evidence_slice"].keys())
        self.assertLess(ev_keys.index("evidence_cards"), ev_keys.index("sections"))

        patch_ctx = build_patch_slice(
            sections,
            patch_plan={"sections_to_patch": ["2"], "defects": []},
            evidence_cards=cards,
            citation_map=citation_map,
        )
        got_ids = [c["cite_id"] for c in patch_ctx["relevant_evidence_cards"]]
        self.assertEqual(got_ids, ["R01", "R05", "R14"])

    def test_07_deterministic_gate_hard02_hard04_fbs_biostats_and_vancouver(self):
        # 1. Vancouver author parser with acronym/digit title start
        authors, has_et_al = _extract_authors_and_et_al(
            "Smith J, Doe A. COVID-19 outcomes in 2D echo cohorts. J Med. 2024;10:1-5."
        )
        self.assertEqual(len(authors), 2)
        self.assertFalse(has_et_al)

        # 2. FBS in diabetes proposal must NOT trigger HARD_04, while ref without PMID/DOI must trigger HARD_02
        secs = {i: f"متن استاندارد بخش {i} ({SECTION_SPECS[i].fa_title})." for i in range(1, 29)}
        secs[1] = "بررسی کنترل قند خون ناشتا (FBS) در بیماران دیابتی"
        secs[2] = "اندازه‌گیری قند خون ناشتا (FBS) در دیابت نوع ۲ [1]."
        secs[11] = "| نام متغیر | نوع | مقیاس | واحد |\n| :--- | :--- | :--- | :--- |\n| قند خون ناشتا (FBS) | کمی | نسبی | mg/dL |"
        secs[22] = "با آلفای 0.05 و توان 80%، حجم نمونه در هر گروه 32 و مجموعاً N = 64 نفر محاسبه شد."
        secs[28] = "[1] Smith J, Doe A. Diabetes FBS study. J Med. 2024;10:1-5."  # Missing BOTH PMID and DOI!
        rep = run_deterministic_gate(
            secs,
            proposal_spec={"study_family": "epidemiological"},
            biostats_report={
                "computed_values": {"n_final": 64, "n_per_arm": 30, "alpha": 0.05, "power": 0.80}
            },
        )
        codes = [d["code"] for d in rep["defects"]]
        self.assertNotIn("HARD_04_DOMAIN_CONTAMINATION", codes)
        self.assertIn("MISSING_PERSISTENT_IDENTIFIER_HARD_02", codes)
        self.assertIn("BIOSTATS_PARAM_MISMATCH", codes)

    def test_08_numeric_entailment_gate_catches_number_drift(self):
        from numeric_entailment_gate import run_numeric_entailment_gate

        secs = {
            2: "در مطالعه قبلی میزان بقای بیماران ۴۲.۵٪ گزارش شد [1].",
            3: "مداخله ایمن بود [1].",
            4: "شیوع پایه ۱۸.۳٪ بود [1].",
        }
        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "pmid": "12345678",
                    "verified_quantitative_findings": [
                        {"metric": "survival", "value": "18.3%", "verbatim_quote": "Overall survival was 18.3%."}
                    ],
                }
            ]
        }
        cmap = {"1": "R01"}
        res = run_numeric_entailment_gate(secs, cards, cmap)
        self.assertFalse(res["passed"])
        self.assertTrue(any(d["code"] == "UNVERIFIED_QUANTITATIVE_CLAIM" and "42.5" in d["issue"] for d in res["defects"]))


class TestV151Phase3TypographyMeshDocx(unittest.TestCase):
    def test_09_citation_tracker_compresses_runs_and_exempts_study_design(self):
        from citation_tracker import CitationTracker, detect_uncited_factual_claims

        bib = {
            str(i): {"pmid": str(100 + i), "title": f"Paper {i}", "authors": ["Smith J"], "year": 2024}
            for i in range(1, 5)
        }
        reindexed = CitationTracker.reindex_document("شواهد قبلی [1, 2, 3] نشان داد.", bib)
        self.assertIn("[1-3]", reindexed.rewritten_text)
        self.assertNotIn("[1, 2, 3]", reindexed.rewritten_text)

        md = "## 2. بیان مسئله\nدر این پژوهش طی ۱۲ ماه آینده بیماران بررسی می‌شوند. در مطالعه قبلی (e.g. Smith) میزان بقا ۴۵٪ بود."
        uncited = detect_uncited_factual_claims(md)
        self.assertFalse(any("۱۲ ماه" in u.get("sentence_excerpt", "") or "12" in u.get("sentence_excerpt", "") for u in uncited["uncited_claims"]))

    def test_10_persian_linter_protects_statistical_numbers(self):
        from persian_medical_typography_linter import PersianMedicalTypographyLinter

        linter = PersianMedicalTypographyLinter()
        sample = "نتایج نشان داد OR = 2.45 و HR = 1.45 و CI = 0.61 و IC50 = 42.5 و SD = 4.2 است."
        cleaned = linter.lint(sample).formatted_text
        for token in ("OR = 2.45", "HR = 1.45", "CI = 0.61", "IC50 = 42.5", "SD = 4.2"):
            self.assertIn(token, cleaned)

    def test_11_mesh_query_expander_unmapped_persian_and_gestational_diabetes(self):
        from mesh_query_expander import MeSHQueryExpander

        expander = MeSHQueryExpander()
        bundle_gd = expander.build_query_bundle("بررسی دیابت بارداری در زنان")
        self.assertIn("Diabetes, Gestational", bundle_gd.get("tier1_query", ""))

        bundle_unmapped = expander.build_query_bundle("بررسی تاثیر داروی ناشناختهفیک روی دیابت نوع ۲")
        self.assertIn("UNMAPPED_PERSIAN_CONCEPTS_REQUIRE_ENGLISH_KEYWORDS", bundle_unmapped.get("warnings", []))

    def test_12_native_omml_and_docx_protect_dollar_amounts_and_render_inline_math(self):
        from docx import Document
        from docx_builder import add_bidi_text
        from native_omml_math_engine import NativeOmmlMathEngine

        text_money = "هزینه درمان از $1,200 تا $3,500 متغیر بود."
        cleaned_money = NativeOmmlMathEngine.clean_text_of_latex(text_money)
        self.assertIn("$1,200", cleaned_money)
        self.assertIn("$3,500", cleaned_money)

        doc = Document()
        p = doc.add_paragraph()
        add_bidi_text(p, "فرمول $N = 64$ و هزینه $1,200 تا $3,500 محاسبه شد.")
        xml_str = p._element.xml
        self.assertIn("oMath", xml_str)
        plain_p = p.text.replace("\u200e", "").replace("\u200f", "")
        self.assertIn("$1,200", plain_p)
        self.assertIn("$3,500", plain_p)


class TestV151Phase4TokenOptimizationAndSchema(unittest.TestCase):
    def test_13_validate_blueprint_english_first(self):
        from validate_blueprint import validate_blueprint

        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "verified_quantitative_findings": [{"metric": "prevalence", "value": "18.3%", "verbatim_quote": "18.3%"}],
                }
            ]
        }
        good_bp = {
            "aim_variable_matrix": [
                {"aim": "Aim 1", "variable": "FBS", "instrument": "Lab assay", "stat_test": "ANCOVA"}
            ],
            "claim_evidence_matrix": [
                {"claim": "Baseline prevalence", "cite_id": "R01", "exact_number": "18.3%"}
            ],
        }
        self.assertTrue(validate_blueprint(good_bp, cards)["passed"])

        bad_bp = {
            "aim_variable_matrix": [{"aim": "Aim 1", "variable": "FBS", "instrument": "", "stat_test": "ANCOVA"}],
            "claim_evidence_matrix": [{"claim": "Bad", "cite_id": "R01", "exact_number": "99.9%"}],
        }
        res_bad = validate_blueprint(bad_bp, cards)
        self.assertFalse(res_bad["passed"])
        self.assertTrue(any("AIM_ROW_1_MISSING_INSTRUMENT" in e for e in res_bad["errors"]))
        self.assertTrue(any("NUMBER_NOT_IN_CARD" in e for e in res_bad["errors"]))

    def test_14_delta_recritique_and_slice_budget(self):
        from context_slicer import MAX_METHODOLOGY_SLICE_TOKENS
        from sro_aggregator import should_skip_critic_on_delta

        prev_ok = {"score": 1.6, "defects": [{"sec": 2, "sev": "Minor", "code": "STYLE"}]}
        self.assertTrue(should_skip_critic_on_delta(prev_ok, [11, 22], {2, 3, 4, 28}))
        self.assertFalse(should_skip_critic_on_delta(prev_ok, [2, 22], {2, 3, 4, 28}))

        huge_secs = {str(i): ("متن آزمایشی طولانی جهت بررسی سقف توکن. " * 120) for i in range(1, 28)}
        slices = build_critic_slices(huge_secs, delta_sections=["22"])
        self.assertIn("[UNCHANGED_SUMMARY]", slices["methodology_slice"]["sections"]["1"])
        self.assertLessEqual(slices["methodology_slice"]["token_estimate"], MAX_METHODOLOGY_SLICE_TOKENS)

    def test_15_audit_report_schema_locked(self):
        schema_path = os.path.join(SKILL_DIR, "schemas", "AUDIT_REPORT_SCHEMA.json")
        with open(schema_path, "r", encoding="utf-8") as f:
            schema = json.load(f)
        self.assertIs(schema.get("additionalProperties"), False)
        self.assertIs(schema["properties"]["defects"]["items"].get("additionalProperties"), False)


class TestV152PatchAudit(unittest.TestCase):
    def test_16_numeric_gate_persian_percent_decimal_float_and_card_fields(self):
        from numeric_entailment_gate import run_numeric_entailment_gate

        secs = {
            2: "در این کارآزمایی میزان پاسخ ۱۲٫۵٪ و عارضه ۳٪ و دوز 12 میلی‌گرم بود [1].",
            3: "",
            4: "",
        }
        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "pmid": "12345678",
                    "model_or_population": "Patients with 3% adverse event rate",
                    "intervention": "Drug X 12.0 mg",
                    "verified_quantitative_findings": [
                        {"metric": "response", "value": "12.5%", "verbatim_quote": "Response rate was 12.5%."}
                    ],
                }
            ]
        }
        res = run_numeric_entailment_gate(secs, cards, {"1": "R01"})
        self.assertTrue(res["passed"], f"Unexpected defects: {res['defects']}")

    def test_17_context_slicer_persian_token_estimation(self):
        secs = {str(i): ("متن علمی فارسی جهت بررسی برآورد توکن. " * 200) for i in range(1, 28)}
        slices_r0 = build_critic_slices(secs)
        self.assertLessEqual(slices_r0["methodology_slice"]["token_estimate"], 20000)
        slices_delta = build_critic_slices(secs, delta_sections=["22"])
        self.assertLessEqual(slices_delta["methodology_slice"]["token_estimate"], 9000)

    def test_18_deterministic_gate_biostats_unverified_doi_with_pmid_and_persian_hard04(self):
        secs = {i: f"متن استاندارد بخش {i} ({SECTION_SPECS[i].fa_title})." for i in range(1, 29)}
        secs[19] = "در این مطالعه کشت سلولی و آپوپتوز بررسی شد."
        secs[28] = "[1] Smith J, Doe A. Health policy study. J Med. 2024;10:1-5. PMID: 12345678. DOI: 10.9999/fake.doi"
        cards = {
            "cards": [
                {"cite_id": "R01", "pmid": "12345678", "doi": "10.1000/real.doi"}
            ]
        }
        rep = run_deterministic_gate(
            secs,
            evidence_cards=cards,
            proposal_spec={"study_family": "health_systems"},
            biostats_report={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "computed_values": {}},
        )
        codes = [d["code"] for d in rep["defects"]]
        self.assertIn("BIOSTATS_UNVERIFIED_OR_INCOMPLETE", codes)
        self.assertIn("UNREGISTERED_REFERENCE_DOI", codes)
        self.assertIn("HARD_04_DOMAIN_CONTAMINATION", codes)

    def test_19_p1_qaly_currency_concept_graph_clause_metrics_and_html_escape(self):
        from docx import Document
        from docx_builder import add_bidi_text
        from native_omml_math_engine import NativeOmmlMathEngine
        from citation_tracker import detect_uncited_factual_claims
        from persian_medical_typography_linter import lint_section11_variable_table

        qaly_txt = "Cost was between $100/QALY and $500/QALY in this model."
        self.assertIn("$100/QALY", NativeOmmlMathEngine.clean_text_of_latex(qaly_txt))
        doc = Document()
        p = doc.add_paragraph()
        add_bidi_text(p, qaly_txt)
        self.assertNotIn("oMath", p._element.xml)
        self.assertIn("$100/QALY", p.text.replace("\u200e", "").replace("\u200f", ""))

        # Clause-level metrics isolation in BiomedicalConceptGraph
        g = BiomedicalConceptGraph()
        g.ingest_paper_abstract(
            "PMID:99",
            "Test",
            "Curcumin inhibited STAT3 (IC50 = 12 uM), whereas Cisplatin did not affect STAT3.",
            known_entities={"DRUG": ["Curcumin", "Cisplatin"], "TARGET": ["STAT3"]},
        )
        neg_edges = [r for r in g.relationships if r["relation"] == "NO_EFFECT_OR_NEGATED"]
        self.assertTrue(neg_edges)
        self.assertFalse(neg_edges[0]["metrics"])

        # HTML escape in CitationGraphEngine
        cge = CitationGraphEngine(topic_query="<script>alert(1)</script>")
        with tempfile.TemporaryDirectory() as tmp:
            html_path = os.path.join(tmp, "graph.html")
            cge.generate_cytoscape_html(html_path)
            with open(html_path, "r", encoding="utf-8") as f:
                html_out = f.read()
            self.assertNotIn("<script>alert(1)</script>", html_out)

        # Acronym & study-design exemptions
        sec11_md = "## 11. متغیرها\n| نام متغیر | نوع | مقیاس | واحد |\n| :--- | :--- | :--- | :--- |\n| BMI | کمی | نسبی | kg/m2 |\n| QALY | کمی | نسبی | سال |"
        self.assertTrue(lint_section11_variable_table(sec11_md)["is_consistent"])
        uncited = detect_uncited_factual_claims("## 2. بیان مسئله\nدر این مطالعه میزان همبستگی در طرح حاضر طی ۱۲ ماه بررسی می‌شود.")
        self.assertEqual(uncited["uncited_count"], 0)


class TestV153AuditFixes(unittest.TestCase):
    def test_20_numeric_gate_hyphens_commas_abbrevs_and_negative_sign(self):
        from numeric_entailment_gate import run_numeric_entailment_gate

        secs = {
            2: "در بیماران COVID-19 و بیان IL-6 و Caspase-9 در رده MCF-7 جمعیت 2,480,301 نفر بررسی شد [1].",
            3: "طبق گزارش Fig. 2 در مطالعه Smith et al. میزان همبستگی -0.45 و نرخ بقا 88.5% بود [1].",
            4: "",
        }
        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "pmid": "12345678",
                    "title": "Population of 2,480,301 patients",
                    "verified_quantitative_findings": [
                        {"metric": "corr", "value": "+0.45", "verbatim_quote": "Correlation was +0.45 and survival 88.5%."}
                    ],
                }
            ]
        }
        res = run_numeric_entailment_gate(secs, cards, {"1": "R01"})
        # COVID-19, IL-6, Caspase-9, MCF-7, 2,480,301 should NOT fail; ONLY -0.45 vs +0.45 should fail!
        self.assertFalse(res["passed"])
        issues = " ".join(d["issue"] for d in res["defects"])
        self.assertIn("-0.45", issues)
        for ok_tok in ("19", "6", "9", "7", "2480301", "88.5"):
            self.assertNotIn(f"'{ok_tok}'", issues)

    def test_21_context_slicer_round0_preserves_realistic_persian_and_patch_uses_multilingual(self):
        # 32,000 chars across methodology sections should NOT truncate Sec 2, 13, 27 in Round 0
        secs = {str(i): ("متن علمی فارسی بخش روش‌شناسی پژوهش حاضر. " * 35) for i in range(1, 28)}
        slices = build_critic_slices(secs)
        self.assertNotIn("[TRUNCATED_FOR_BUDGET]", slices["methodology_slice"]["sections"]["27"])
        self.assertNotIn("[TRUNCATED_FOR_BUDGET]", slices["methodology_slice"]["sections"]["13"])

        patch_ctx = build_patch_slice(secs, {"sections_to_patch": ["2"], "defects": []})
        # estimate_multilingual_tokens > len/4 for Persian text
        self.assertGreater(patch_ctx["token_estimate"], len(json.dumps(patch_ctx, ensure_ascii=False)) // 3)

    def test_22_deterministic_gate_sec23_exempt_diagnostic_flow_and_unicode_alpha(self):
        secs = {i: f"متن استاندارد بخش {i} ({SECTION_SPECS[i].fa_title})." for i in range(1, 29)}
        secs[2] = "مطالعات پیش‌بالینی رده A549 و آپوپتوز را بررسی کرده‌اند [1]."
        secs[19] = "تشخیص با دستگاه فلوسایتومتری انجام می‌شود."
        secs[22] = "با در نظر گرفتن α = 0.01 حجم نمونه N = 64 نفر محاسبه شد."
        secs[28] = "[1] Smith J, Doe A. Flow study. J Med. 2024;10:1-5. PMID: 11111111"
        rep = run_deterministic_gate(
            secs,
            proposal_spec={"study_family": "diagnostic"},
            biostats_report={"status": "COMPUTED", "computed_values": {"n_final": 64, "alpha": 0.05}},
        )
        codes = [d["code"] for d in rep["defects"]]
        self.assertNotIn("HARD_04_DOMAIN_CONTAMINATION", codes)
        self.assertIn("BIOSTATS_PARAM_MISMATCH", codes)

    def test_23_p1_concept_graph_past_sec11_colon_verifier_case_c_and_single_intervention(self):
        # 1. BiomedicalConceptGraph past tense & suppresses
        g = BiomedicalConceptGraph()
        g.ingest_paper_abstract(
            "PMID:101",
            "Test",
            "Curcumin suppressed STAT3.",
            known_entities={"DRUG": ["Curcumin"], "TARGET": ["STAT3"]},
        )
        self.assertTrue(any(r["relation"] == "INHIBITS" for r in g.relationships))

        # 2. lint_section11_variable_table recognizes (Adjusted Odds Ratio: AOR)
        from persian_medical_typography_linter import lint_section11_variable_table
        sec11_md = (
            "## 5. اهداف\nبرآورد نسبت شانس تعدیل‌شده (Adjusted Odds Ratio: AOR).\n"
            "## 11. متغیرها\n| نام متغیر | نوع | مقیاس | واحد |\n| :--- | :--- | :--- | :--- |\n"
            "| پیامد | کیفی | اسمی | AOR |"
        )
        self.assertTrue(lint_section11_variable_table(sec11_md)["is_consistent"])

        # 3. BiologicalMechanismAdversarialVerifier Case C negation
        res_neg = BiologicalMechanismAdversarialVerifier.check("Bcl-2 did not inhibit apoptosis.")
        self.assertNotEqual(res_neg.status, "VERIFIED")

        # 4. Single-intervention protocol must not contain " و "
        proto = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="مطالعه کوهورت بررسی متفورمین در بیماران",
            interventions=["متفورمین"],
            context={"study_family": "epidemiological"},
        )
        dumped = json.dumps(proto.to_dict(), ensure_ascii=False)
        self.assertNotIn("متفورمین و )", dumped)
        self.assertNotIn("متفورمین و |", dumped)
        self.assertNotIn("متفورمین و  ", dumped)

    def test_24_citation_tracker_persian_digits_in_uncited_claims(self):
        from citation_tracker import detect_uncited_factual_claims
        md = "## 2. بیان مسئله\nشیوع دیابت ۴۵ درصد در این منطقه گزارش شده است."
        res = detect_uncited_factual_claims(md)
        self.assertGreater(res["uncited_count"], 0)


class TestV154KeyScriptsAudit(unittest.TestCase):
    def test_25_relevance_screener_preserves_ic50_annexin_and_normal_sentences(self):
        from relevance_screener import extract_scoped_quantitative_findings

        abstract = (
            "Cell culture experiments were conducted for 48 hours.\n"
            "MTT assay showed IC50 = 18.4 uM and Annexin V/PI showed 42.5% apoptosis (p < .001). "
            "Odds ratio was 2.3 (95%CI: 1.15-3.85)."
        )
        findings = extract_scoped_quantitative_findings(abstract)
        blob = json.dumps(findings, ensure_ascii=False)
        self.assertIn("18.4", blob)
        self.assertIn("42.5%", blob)
        self.assertIn(".001", blob)
        self.assertFalse(any(f.get("metric") == "CI" and "1.15" in str(f.get("value")) for f in findings))

    def test_26_verify_biostatistics_extractors_sd_usability_and_blocks(self):
        from verify_biostatistics import BiostatisticalValidator, SampleSizeCalculator

        self.assertEqual(BiostatisticalValidator.extract_claimed_n("حجم نمونه نهایی برابر با ۶۴ نفر است."), 64)
        self.assertIsNone(BiostatisticalValidator.extract_claimed_n("mean = 5 و in = 10"))
        self.assertEqual(BiostatisticalValidator.extract_claimed_n("n_0 = 50 و حجم نمونه نهایی برابر با 64 نفر"), 64)

        ap = BiostatisticalValidator.extract_alpha_power("با سطح معناداری برابر با 0.01 و توان 90 درصد")
        self.assertAlmostEqual(ap[0], 0.01)

        # sd = 4.2 must NOT be parsed as effect_size d = 4.2 (which would compute N=2)
        res_sd = BiostatisticalValidator.verify_sample_size("sd = 4.2 و n = 64", "clinical_rct")
        self.assertEqual(res_sd["calculated_benchmark_n"], 64)

        # usability without inputs must return SAMPLE_SIZE_REQUIRES_INPUT
        usa = SampleSizeCalculator.compute("usability", {})
        self.assertIsNone(usa.total_n)

        # in_vivo blocks=3 -> block_df=2 (not 3)
        vivo = SampleSizeCalculator.compute("in_vivo", {"groups": 4, "n_per_group": 6, "blocks": 3})
        self.assertEqual(vivo.parameters_used["E"], (24 - 1) - 2 - 3)

    def test_27_validate_blueprint_rejects_substring_false_match(self):
        from validate_blueprint import validate_blueprint

        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "title": "Cohort 2024",
                    "verified_quantitative_findings": [{"metric": "rate", "value": "18.3%", "verbatim_quote": "18.3%"}],
                }
            ]
        }
        bp = {
            "aim_variable_matrix": [{"aim": "A1", "variable": "V1", "instrument": "I1", "stat_test": "T1"}],
            "claim_evidence_matrix": [{"claim": "C1", "cite_id": "R01", "exact_number": "8.3%"}],
        }
        res = validate_blueprint(bp, cards)
        self.assertFalse(res["passed"])

    def test_28_docx_builder_inline_star_math_formula_line_and_eng_ref_italic(self):
        from docx import Document
        from docx_builder import add_formatted_bidi_text, add_ref_item

        doc = Document()
        p = doc.add_paragraph()
        add_formatted_bidi_text(p, "رابطه $a * b + c * d = 10$ برقرار است.")
        self.assertIn("oMath", p._element.xml)

        p_ref = add_ref_item(doc, "[1] Smith J, Doe A. Sample title. *J Med*. 2024;10(1):1-5. PMID: 12345678")
        self.assertNotIn("*J Med*", p_ref.text)

    def test_29_sro_aggregator_fail_closed_missing_file_and_score_bounds(self):
        from sro_aggregator import aggregate_study_section, main as sro_main, should_skip_critic_on_delta

        # Missing critic file in CLI must return non-zero
        with tempfile.TemporaryDirectory() as tmp:
            rc = sro_main(["--critics", "nonexistent_critic.json", "--round", "1", "--output", os.path.join(tmp, "out.json")])
            self.assertNotEqual(rc, 0)

        # Out-of-range score or 1.0 masking 2.9 must NOT approve
        rep = aggregate_study_section(
            critic_reports=[
                {"critic": "c1", "score": 1.0, "defects": []},
                {"critic": "c2", "score": 2.9, "defects": [{"sec": 11, "sev": "Major", "code": "M1", "quote": "", "issue": "bad", "fix": "fix"}]},
            ],
            current_round=1,
        )
        self.assertFalse(rep["approved"])

        # Global sec=0 defect prevents skipping critic
        self.assertFalse(should_skip_critic_on_delta({"score": 1.5, "defects": [{"sec": 0, "sev": "Minor"}]}, [11], {2, 3}))

    def test_30_pipeline_nonlab_english_fallback_mesh_and_fixture_offline(self):
        from run_research_pipeline import MasterResearchPipeline

        with tempfile.TemporaryDirectory() as tmpdir:
            pipe = MasterResearchPipeline(
                topic="بررسی دیابت بارداری در زنان",
                study_family="health_systems",
                output_dir=tmpdir,
                mode="fixture",
            )
            kws = pipe.extract_keywords()
            self.assertTrue(any("Diabetes" in k or "Gestational" in k for k in kws["terms"]))
            rpm = pipe.build_research_problem_model()
            self.assertNotIn("IL-6", str(rpm.get("cell_lines", [])))


class TestV155AuditFixes(unittest.TestCase):
    def test_31_screener_pure_reagent_always_blocked_and_ci_range_rejected(self):
        from relevance_screener import extract_scoped_quantitative_findings

        s = "Cells were cultured in 10% FBS and 100 ug/ml streptomycin; drug X inhibited viability by 45%, OR = 2.1 (CI: 1.15-3.85)."
        findings = extract_scoped_quantitative_findings(s)
        vals = [str(f.get("value")) for f in findings]
        self.assertIn("45%", vals)
        self.assertNotIn("10%", vals)
        self.assertNotIn("100 ug/ml", vals)
        self.assertFalse(any(f.get("metric") == "CI" for f in findings))

    def test_32_validate_blueprint_extracts_range_upper_bounds(self):
        from validate_blueprint import validate_blueprint

        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "verified_quantitative_findings": [{"metric": "OR", "value": "1.15-3.85", "verbatim_quote": "95% CI 1.15-3.85"}],
                }
            ]
        }
        bp_ok = {
            "aim_variable_matrix": [{"aim": "A1", "variable": "V1", "instrument": "I1", "stat_test": "T1"}],
            "claim_evidence_matrix": [{"claim": "Upper bound", "cite_id": "R01", "exact_number": "3.85"}],
        }
        self.assertTrue(validate_blueprint(bp_ok, cards)["passed"])

        bp_bad = {
            "aim_variable_matrix": [{"aim": "A1", "variable": "V1", "instrument": "I1", "stat_test": "T1"}],
            "claim_evidence_matrix": [{"claim": "Fake upper", "cite_id": "R01", "exact_number": "1.15-99.9"}],
        }
        self.assertFalse(validate_blueprint(bp_bad, cards)["passed"])

    def test_33_docx_star_math_without_equals_and_dollar_paren_no_false_leak(self):
        from docx import Document
        from docx_builder import DocxBuilder, add_bidi_text

        doc = Document()
        p = doc.add_paragraph()
        add_bidi_text(p, "حاصل‌ضرب $a * b$ محاسبه شد.")
        self.assertIn("oMath", p._element.xml)

        doc2 = Document()
        doc2.add_paragraph("ارز مرجع ($) در دو نوبت ($) بررسی شد.")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "dollar_paren.docx")
            doc2.save(path)
            rep = DocxBuilder.inspect_docx_file(path)
            self.assertEqual(rep["leaked_latex_tokens"], [])

    def test_34_sro_missing_critic_score_and_round_cap_on_out_of_range(self):
        from sro_aggregator import aggregate_study_section

        rep_missing = aggregate_study_section(
            critic_reports=[
                {"critic": "c1", "score": 1.5, "defects": []},
                {"critic": "c2", "defects": []},  # Missing score!
            ],
            current_round=1,
        )
        self.assertFalse(rep_missing["approved"])
        self.assertEqual(rep_missing["stop_reason"], "CRITICS_PENDING_OR_MISSING")

        rep_oor = aggregate_study_section(
            critic_reports=[{"critic": "c1", "score": 12.0, "defects": []}],
            current_round=2,
        )
        self.assertFalse(rep_oor["approved"])
        self.assertEqual(rep_oor["stop_reason"], "MAX_REVISION_ROUNDS_REACHED")

    def test_35_verify_biostats_deff_none_and_pipeline_in_vivo_il6(self):
        from verify_biostatistics import SampleSizeCalculator
        from run_research_pipeline import MasterResearchPipeline

        res = SampleSizeCalculator.compute("health_systems", {"p": 0.2, "d": 0.05, "deff": None})
        self.assertIsNotNone(res.total_n)

        with tempfile.TemporaryDirectory() as tmpdir:
            pipe = MasterResearchPipeline(
                topic="بررسی تاثیر دارو بر بیان IL-6 در موش‌های مدل التهاب",
                keywords=["Interleukin-6", "Inflammation"],
                study_family="in_vivo",
                output_dir=tmpdir,
                mode="offline",
            )
            rpm = pipe.build_research_problem_model()
            self.assertNotIn("IL-6", rpm["population_or_model"]["primary_system"])


class TestV156RemainingScriptsAudit(unittest.TestCase):
    def test_36_p2_screener_spaced_ci_and_blueprint_percent_range(self):
        from relevance_screener import extract_scoped_quantitative_findings
        from validate_blueprint import validate_blueprint

        findings = extract_scoped_quantitative_findings("OR = 2.1 (CI: 1.15 - 3.85).")
        self.assertFalse(any(f.get("metric") == "CI" for f in findings))

        cards = {"cards": [{"cite_id": "R01", "verified_quantitative_findings": [{"metric": "rate", "value": "10%-20%", "verbatim_quote": "10%-20%"}]}]}
        bp = {
            "aim_variable_matrix": [{"aim": "A1", "variable": "V1", "instrument": "I1", "stat_test": "T1"}],
            "claim_evidence_matrix": [{"claim": "Range", "cite_id": "R01", "exact_number": "20%"}],
        }
        self.assertTrue(validate_blueprint(bp, cards)["passed"])

    def test_37_generate_proposal_no_globocan_0hits_or_alpha_bel(self):
        from generate_compliant_proposal import ProposalGenerator

        md = ProposalGenerator.assemble_pajooheshyar_28({
            "title_fa": "بررسی تاثیر دارو بر سرطان پستان",
            "study_family": "clinical_rct",
            "studies": [{"pmid": "99999999", "title": "Other trial", "authors": ["Smith J"], "year": 2024, "journal": "J Med"}],
        })
        self.assertNotIn("۲,۲۹۶,۸۴۰", md)
        self.assertNotIn("0 hits", md)
        self.assertNotIn("\x07lpha", md)
        self.assertNotIn("ساختار ۲۸ بخشی مصوب", md)

    def test_38_generate_proposal_sec22_reads_biostats_report_and_separates_narrative_review(self):
        from generate_compliant_proposal import ProposalGenerator

        md_rct = ProposalGenerator.assemble_pajooheshyar_28({
            "title_fa": "کارآزمایی بالینی دیابت",
            "study_family": "clinical_rct",
            "biostats_report": {
                "status": "COMPUTED",
                "computed_values": {"n_final": 72, "n_per_arm": 36, "alpha": 0.05, "power": 0.80},
                "formula_latex": r"$$n = \frac{2(Z_{1-\alpha/2}+Z_{1-\beta})^2}{d^2}$$",
            },
        })
        self.assertIn("72", md_rct)
        self.assertIn("36", md_rct)

        md_narr = ProposalGenerator.assemble_pajooheshyar_28({
            "title_fa": "مرور روایتی (Narrative Review) درمان دیابت",
            "study_family": "narrative_review",
        })
        self.assertIn("SANRA", md_narr)
        self.assertNotIn("PRISMA-ScR", md_narr)

        md_usa = ProposalGenerator.assemble_pajooheshyar_28({
            "title_fa": "ارزیابی کاربردپذیری سامانه سلامت دیجیتال",
            "study_family": "usability",
        })
        self.assertNotIn("L = 0.31", md_usa)
        self.assertNotIn("SUS >= 68", md_usa)

    def test_39_sentence_case_preserves_biomedical_symbols_and_empty_journal(self):
        from generate_compliant_proposal import ProposalGenerator

        sc = ProposalGenerator._to_sentence_case("Role of mRNA, HbA1c, SARS-CoV-2, Bcl-2 and NF-kB in Diabetes")
        for sym in ("mRNA", "HbA1c", "SARS-CoV-2", "Bcl-2", "NF-kB"):
            self.assertIn(sym, sc)

        vref = ProposalGenerator._format_vancouver_ref(1, {"title": "Sample study", "authors": ["Smith J"], "year": 2024, "journal": "", "pmid": "11111111"})
        self.assertNotIn("*.*", vref)

    def test_40_section_patcher_none_guard_and_package_import(self):
        from scripts.section_patcher import apply_section_patches

        sections = {"1": "عنوان", "22": "متن قبلی"}
        res = apply_section_patches(sections, {"22": None})
        self.assertNotEqual(res["22"], "None")
        self.assertEqual(res["22"], "متن قبلی")

    def test_41_token_tracker_missing_cached_tokens_and_negative_clamp(self):
        from token_tracker import TokenTracker

        with tempfile.TemporaryDirectory() as tmp:
            rpt_path = os.path.join(tmp, "RUN_TOKEN_REPORT.json")
            tt = TokenTracker(budget_ceiling_tokens=120000)
            tt.events = [{"stage": "s1", "model": "m1", "input_tokens": 100, "output_tokens": 50}]
            tt.record("s2", "m1", input_tokens=-10, cached_tokens=-5, output_tokens=20)
            sm = tt.summary()
            self.assertEqual(sm["total_input_tokens"], 100)
            self.assertEqual(sm["total_cached_tokens"], 0)
            self.assertEqual(sm["total_output_tokens"], 70)
            tt.save(rpt_path)
            self.assertTrue(os.path.exists(rpt_path))

    def test_42_sec22_review_no_none_alpha_power_and_cover_meta_no_empty_overwrite(self):
        from generate_compliant_proposal import ProposalGenerator

        # 1. Review with COMPUTED biostats_report where final_n is None must NOT emit "N = None"
        md_narr = ProposalGenerator.assemble_pajooheshyar_28({
            "title_fa": "مرور روایتی دیابت",
            "study_family": "narrative_review",
            "biostats_report": {"status": "COMPUTED", "computed_values": {}},
        })
        self.assertNotIn("N = None", md_narr)
        self.assertIn("SANRA", md_narr)

        # 2. Biostats report with alpha & power must surface alpha and power in Sec 22
        md_rct = ProposalGenerator.assemble_pajooheshyar_28({
            "title_fa": "کارآزمایی بالینی دیابت",
            "study_family": "clinical_rct",
            "biostats_report": {
                "status": "COMPUTED",
                "computed_values": {"total_n": 72, "n_per_arm": 36, "alpha": 0.05, "power": 0.80},
                "formula_latex": r"$$n = \frac{2(Z_{1-\alpha/2}+Z_{1-\beta})^2}{d^2}$$",
            },
        })
        self.assertIn("0.05", md_rct)
        self.assertTrue("80%" in md_rct or "80٪" in md_rct or "0.80" in md_rct)

        # 3. _cover_meta in generate_and_save must NOT pass empty strings that overwrite PROPOSAL_SPEC.json
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            spec_path = os.path.join(tmp, "PROPOSAL_SPEC.json")
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump({"study_family": "clinical_rct", "study_location": "بیمارستان امام خمینی"}, f, ensure_ascii=False)
            captured_meta = {}

            def _fake_build_docx(md_arg, docx_arg, meta_info=None):
                captured_meta.update(meta_info or {})
                with open(docx_arg, "wb") as df:
                    df.write(b"PK")

            from types import SimpleNamespace
            fake_readiness = SimpleNamespace(
                can_proceed=True,
                error_messages=[],
                module_diagnostics={},
                to_dict=lambda: {"can_proceed": True},
            )
            with patch("generate_compliant_proposal.ProposalReadinessGate.check_all", return_value=fake_readiness), \
                 patch("generate_compliant_proposal.DocxBuilder.build_docx", side_effect=_fake_build_docx):
                ProposalGenerator.generate_and_save(
                    {
                        "title_fa": "عنوان فارسی طرح",
                        "title_en": "English Title",
                        "framework": "CLINICAL_TRIAL",
                        "studies": [{"pmid": "39000002", "title": "Metformin RCT", "authors": ["Ali M"], "year": 2024, "journal": "Diabetes Care", "verified": True}],
                        "humanize": False,
                    },
                    os.path.join(tmp, "proposal.md"),
                    os.path.join(tmp, "proposal.docx"),
                )
            self.assertEqual(captured_meta.get("fa_title"), "عنوان فارسی طرح")
            self.assertEqual(captured_meta.get("english_title"), "English Title")
            self.assertEqual(captured_meta.get("study_family"), "CLINICAL_TRIAL")
            self.assertNotIn("study_location", captured_meta)


class TestV158FullAuditFixes(unittest.TestCase):
    def test_43_p0_numeric_entailment_ranges_thresholds_and_small_ints(self):
        from numeric_entailment_gate import run_numeric_entailment_gate

        cards = {
            "cards": [
                {
                    "cite_id": "R01",
                    "verified_quantitative_findings": [
                        {"metric": "CI", "value": "1.15-3.85", "verbatim_quote": "OR = 3 (95% CI: 1.15-3.85, p = 0.002)"}
                    ],
                }
            ]
        }
        # 1. Fake upper bound in range (1.15-99.9) MUST be caught
        res_fake_range = run_numeric_entailment_gate({2: "در مطالعه پیشین مقدار (1.15-99.9) گزارش شد [1]."}, cards)
        self.assertFalse(res_fake_range["passed"], f"Expected blocker for fake range upper bound 99.9: {res_fake_range}")

        # 2. Fake small integer <= 5 (OR = 4 when card has OR = 3) MUST be caught
        res_fake_small = run_numeric_entailment_gate({2: "مقدار OR = 4 گزارش شد [1]."}, cards)
        self.assertFalse(res_fake_small["passed"], f"Expected blocker for fake small int 4: {res_fake_small}")

        # 3. Standard threshold p < 0.05 (when card has p = 0.002) and 95% CI (when card has CI) must NOT false-positive
        res_ok = run_numeric_entailment_gate({2: "تفاوت معنادار بود (p < 0.05) و فاصله اطمینان 95% گزارش شد [1]."}, cards)
        self.assertTrue(res_ok["passed"], f"Unexpected blocker on p < 0.05 / 95% CI: {res_ok}")

    def test_44_p0_citation_tracker_preserves_math_intervals_on_reindex(self):
        from citation_tracker import CitationTracker

        tracker = CitationTracker()
        for i in range(1, 12):
            tracker.register_reference(str(i), {"title": f"Study {i}", "authors": ["Smith J"], "year": 2024, "pmid": str(1000 + i)})
        text = "ابتدا [10] و سپس [1] استناد شد و بازه ریاضی $E \\in [10, 11]$ در معادله مید حفظ می‌شود."
        res = tracker.reindex_document(text, bibliography=tracker._registered_references)
        self.assertIn("$E \\in [10, 11]$", res.rewritten_text)
        self.assertEqual(res.sequence_violations_count, 0)

    def test_45_p0_docx_and_omml_single_letter_vars_and_latex_commands(self):
        from native_omml_math_engine import NativeOmmlMathEngine
        from docx import Document
        from docx_builder import add_bidi_text, add_formatted_bidi_text

        # Single-letter math variables must be cleaned/rendered without raw $
        cleaned = NativeOmmlMathEngine.clean_text_of_latex("مقادیر $p$ و $d$ و $L$ و $N$ و $B$ و $T$")
        self.assertNotIn("$", cleaned)

        doc = Document()
        p1 = doc.add_paragraph()
        add_bidi_text(p1, "سطح $p$ و توان $d$ و $N$ در فرمول")
        self.assertNotIn("$", p1.text)

        p2 = doc.add_paragraph()
        add_formatted_bidi_text(p2, "متغیر **اصلی** $p$ و $L$")
        self.assertNotIn("$", p2.text)

        # \quad, \implies, \max, \% must not leak raw backslashes into OMML
        omml = NativeOmmlMathEngine.convert_latex_to_omml(r"$$N = \max(n_1, n_2) \quad \implies \quad 80\%$$", is_display=True)
        for bad in (r"\quad", r"\implies", r"\max", r"\%"):
            self.assertNotIn(bad, omml)

    def test_46_p0_classify_archetype_two_stage_and_scoping_before_narrative(self):
        from core_policies import classify_study_archetype

        # Scoping review mentioning "narrative synthesis" in Sec 23 must stay scoping_review
        secs_scoping = {
            1: "مرور دامنه‌ای درمان دیابت",
            14: "مطالعه ثانویه از نوع مرور دامنه‌ای (Scoping Review — PRISMA-ScR).",
            23: "داده‌ها با روش narrative synthesis تحلیل می‌شوند.",
        }
        self.assertEqual(classify_study_archetype("", sections=secs_scoping), "scoping_review")

        # In vitro study mentioning mouse antibody / future mouse validation in Sec 13/27 must stay in_vitro
        secs_invitro = {
            1: "بررسی سمیت سلولی دارو در رده سلولی A549",
            14: "مطالعه تجربی آزمایشگاهی در شرایط برون‌تن (In Vitro Experimental Study).",
            13: "استفاده از آنتی‌بادی ضد موش در وسترن بلات.",
            27: "نتایج نیازمند تایید آتی در مدل موش است.",
        }
        self.assertEqual(classify_study_archetype("", sections=secs_invitro), "in_vitro")

    def test_47_p0_methodology_completeness_accepts_narrative_review_sanra(self):
        import re
        from methodology_completeness_gate import SAMPLE_SIZE_FORMULA_PATTERNS

        text = "در این مرور روایتی مطابق چارچوب SANRA 2019، کفایت منابع تا رسیدن به اشباع مفهومی تعیین می‌گردد."
        self.assertTrue(any(re.search(pat, text, re.IGNORECASE) for pat in SAMPLE_SIZE_FORMULA_PATTERNS))


class TestV159TailScriptsAudit(unittest.TestCase):
    def test_48_p0_bilingual_intervention_synonyms_not_rejected(self):
        from generic_reference_auditor import GenericReferenceAuditor
        from scientific_search_adapter import ScientificSearchAdapter

        studies = [{
            "pmid": "39000002",
            "title": "Metformin and Resveratrol synergy in diabetes",
            "abstract": "Metformin combined with Resveratrol improved insulin sensitivity.",
            "verified": True,
        }]
        rpm = {
            "target_condition": {"name_en": "Diabetes", "name_fa": "دیابت"},
            "interventions_or_exposures": [
                {"name": "متفورمین (Metformin)"},
                {"name": "رسوراترول (Resveratrol)"},
            ],
        }
        res_aud = GenericReferenceAuditor.audit_contextual_relevance(studies[0], rpm)
        self.assertTrue(res_aud["is_contextually_relevant"])

        scr = ScientificSearchAdapter.screen_two_stage(studies, rpm)
        self.assertEqual(scr.get("stage_1_passed"), 1)

    def test_49_p0_equator_narrative_review_sanra_and_purity_regex(self):
        from equator_compliance_auditor import EquatorComplianceAuditor

        guides = EquatorComplianceAuditor.detect_applicable_guidelines(
            {14: "مرور روایتی (Narrative Review) دارو درمانی."},
            {"study_family": "narrative_review"},
        )
        self.assertEqual(guides, ["SANRA_2019"])

        # "%" alone (e.g. 5% CO2) must NOT pass reagent purity
        reagent_checks = EquatorComplianceAuditor.audit_reagent_chemical_authentication(
            {15: "سلول‌ها در 5% CO2 کشت شدند."}
        )
        self.assertFalse(reagent_checks[0].is_met)

    def test_50_p0_dynamic_protocol_designer_narrative_review_no_invitro_leak(self):
        from dynamic_protocol_designer import DynamicProtocolDesigner

        ortho = DynamicProtocolDesigner.get_orthogonal_triangulation_protocol("narrative_review")
        self.assertNotIn("MTT", str(ortho))
        self.assertNotIn("Annexin", str(ortho))

        stat = DynamicProtocolDesigner.generate_statistical_plan({"framework": "NARRATIVE_REVIEW"})
        self.assertIsNone(stat.get("alpha_threshold"))
        self.assertNotIn("Shapiro-Wilk", str(stat))

        ethics = DynamicProtocolDesigner.generate_dynamic_ethics_subsections({"framework": "NARRATIVE_REVIEW"})
        self.assertNotIn("رضایت آگاهانه از بیماران", str(ethics))

    def test_51_p0_egm_ai_topic_not_flagged_and_biostats_survey_exemption(self):
        from egm_study_section_subagents import (
            EGMStudySectionCoordinator,
        )

        coord_res = EGMStudySectionCoordinator.conduct_full_study_section_review(
            "## ۱. موضوع\nکاربرد هوش مصنوعی در پزشکی\n## ۲. بیان مسئله\nکاربرد هوش مصنوعی (Artificial Intelligence) و مدل زبانی (LLM) در تریاژ بیماران اورژانسی بررسی می‌شود.",
            {"study_family": "epidemiological"},
        )
        self.assertFalse(any(f.issue_name == "UNWARRANTED_AI_DISCLOSURE_LEAKAGE" for f in coord_res.prioritized_findings))

    def test_52_p0_pubmed_relevance_sort_and_default_cache_dir(self):
        from unittest.mock import patch
        from scientific_search_adapter import LiveReferenceVerificationGate, ScientificSearchAdapter

        adapter = ScientificSearchAdapter()
        captured = {}

        def _fake_get_json(url):
            captured["url"] = url
            return {"esearchresult": {"idlist": []}}

        with patch.object(adapter, "_http_get_json", side_effect=_fake_get_json):
            adapter.query_pubmed("metformin", mode="online", sort_by="relevance")
        self.assertIn("sort=relevance", captured.get("url", ""))

        gate = LiveReferenceVerificationGate()
        self.assertTrue(os.path.isdir(gate.cache_dir))

    def test_53_p0_dossier_from_dict_preserves_all_5_fields(self):
        from proposal_research_dossier import ProposalResearchDossier

        d = ProposalResearchDossier(topic="تست")
        d.contradiction_status = "NO_DIRECT_CONTRADICTION"
        d.quarantined_records = [{"pmid": "1"}]
        d.negative_search_verification = {"0_hits": True}
        d.set_negative_findings_caveat("یادداشت سوگیری")
        d.add_executed_query("pubmed", "metformin[MeSH]", 0)
        restored = ProposalResearchDossier.from_dict(d.to_dict())
        self.assertEqual(restored.contradiction_status, "NO_DIRECT_CONTRADICTION")
        self.assertEqual(restored.quarantined_records, [{"pmid": "1"}])
        self.assertEqual(restored.negative_search_verification, {"0_hits": True})
        self.assertEqual(restored.negative_findings_caveat, "یادداشت سوگیری")
        self.assertEqual(len(restored.executed_queries), 1)

    def test_54_p0_relevance_screener_excludes_discussion_and_uses_window_8(self):
        from relevance_screener import extract_scoped_quantitative_findings

        txt = (
            "Results: Treatment inhibited cell viability by 42.5%.\n"
            "Discussion: Previous studies reported 88.8% survival in patients.\n"
        )
        findings = extract_scoped_quantitative_findings(txt)
        vals = [f.get("value") for f in findings]
        self.assertIn("42.5%", vals)
        self.assertNotIn("88.8%", vals)

        reagent_txt = "Results: Cells were maintained with streptomycin and penicillin antibiotic supplement at 100 ug/ml."
        findings_r = extract_scoped_quantitative_findings(reagent_txt)
        self.assertFalse(any("100" in str(f.get("value")) for f in findings_r))


class TestV1510FinalTailAudit(unittest.TestCase):
    def test_55_p0_biostats_mead_word_boundary_and_cochran_floor(self):
        from verify_biostatistics import BiostatisticalValidator

        # "sample size = 40" must NOT trigger MEAD_EQUATION_DEGREE_OUT_OF_BOUNDS
        res_vivo = BiostatisticalValidator.verify_sample_size(
            "Total sample size = 40 animals. E = (24 - 1) - 2 - (4 - 1) = 18.",
            "in_vivo",
        )
        self.assertFalse(any("MEAD_EQUATION_DEGREE_OUT_OF_BOUNDS" in iss for iss in res_vivo.get("issues", [])))

        # Tiny Cochran N = 5 without statistical_parameters must NOT silently pass
        res_epi = BiostatisticalValidator.verify_sample_size(
            "فرمول کوکران، حجم نمونه ۵ نفر",
            "epidemiological",
        )
        self.assertEqual(res_epi.get("coherence_status"), "FAIL")

    def test_56_p0_generic_ref_auditor_none_year_numeric_gate_and_ranges(self):
        from generic_reference_auditor import (
            CanonicalPaperEvidenceRecord,
            NumericProvenanceGate,
            PostResearchCitationAuditor,
        )

        # year=None must not crash with TypeError
        rec = CanonicalPaperEvidenceRecord.build({"pmid": "1", "title": "Test", "year": None}, {})
        self.assertIsNone(rec.get("bibliographic_identity", {}).get("year"))

        # Multi-citations [1, 2] and [1-3] must not be treated as numbers; p=0.049 vs p=0.001 must fail
        num_res = NumericProvenanceGate.audit_claim_numbers(
            "در مطالعات [1-3] و [1, 2] مقدار p = 0.049 گزارش شد.",
            {"pmid": "1", "abstract": "p = 0.001"},
        )
        self.assertFalse(num_res.get("is_verified", True))

        # PostResearchCitationAuditor must expand [1-3] so ref 2 is not UNUSED_REFERENCE
        cit_res = PostResearchCitationAuditor.audit_proposal_citations(
            "متن با استناد [1-3].\n## ۲۸. منابع\n[1] A.\n[2] B.\n[3] C.",
            [{"citation_number": 1, "pmid": "1"}, {"citation_number": 2, "pmid": "2"}, {"citation_number": 3, "pmid": "3"}],
        )
        self.assertEqual(cit_res.get("unused_references_count", 0), 0)

    def test_57_p0_remediation_narrative_review_no_bsl2_and_sec1_preserved(self):
        from generate_compliant_proposal import ProposalGenerator
        from iterative_remediation_engine import IterativeRemediationEngine, SurgicalSectionPatcher

        # Single-hash "# 1." must not drop Section 1
        md_single_hash = "# ۱. موضوع\nعنوان طرح\n\n## ۲. بیان مسئله\nمتن بیان مسئله"
        secs = SurgicalSectionPatcher.split_into_sections(md_single_hash)
        self.assertIn(1, secs)

        # narrative_review remediation must NOT inject BSL-2 or lab animal ethics
        narr_studies = [
            {"pmid": str(39000100 + i), "title": f"Narrative review diabetes study {i}", "authors": ["Smith J"], "year": 2024, "journal": "Diabetes Care", "abstract": "Diabetes review findings.", "verified": True}
            for i in range(16)
        ]
        narr_data = {"study_family": "narrative_review", "title_fa": "مرور روایتی دیابت", "studies": narr_studies}
        narr_md = ProposalGenerator.assemble_pajooheshyar_28(narr_data)
        narr_md = SurgicalSectionPatcher.patch_section_content(narr_md, 24, lambda _: "کد اخلاق")
        narr_md = SurgicalSectionPatcher.patch_section_content(narr_md, 25, lambda _: "امنیت")
        from unittest.mock import patch
        from mock_grant_review_panel import MockGrantReviewPanel
        orig_panel = MockGrantReviewPanel.conduct_panel_review
        call_n = {"c": 0}

        def _panel_side_effect(md_txt, p_data=None, include_legacy_egm=False):
            r = orig_panel(md_txt, p_data, include_legacy_egm=include_legacy_egm)
            call_n["c"] += 1
            if call_n["c"] >= 2:
                r.overall_score = 1.4
                r.critical_flaws_count = 0
                r.funding_verdict = "APPROVED_FUNDABLE"
                r.can_proceed = True
            return r

        with patch.object(MockGrantReviewPanel, "conduct_panel_review", side_effect=_panel_side_effect):
            res = IterativeRemediationEngine.remediate_proposal(
                md_content=narr_md,
                proposal_data=narr_data,
                max_iterations=3,
            )
        self.assertNotIn("BSL-2", res["final_markdown"])
        self.assertNotIn("اتوکلاو", res["final_markdown"])

    def test_58_p0_live_verifier_rejects_online_retracted_pubmed(self):
        from unittest.mock import patch
        from scientific_search_adapter import LiveReferenceVerificationGate

        with tempfile.TemporaryDirectory() as tmp:
            gate = LiveReferenceVerificationGate(cache_dir=tmp)

            def _fake_summary(pmids):
                return {pmids[0]: {"uid": pmids[0], "title": "Study X", "pubtype": ["Journal Article", "Retracted Publication"]}}

            with patch.object(gate.adapter, "fetch_pubmed_summary", side_effect=_fake_summary):
                res = gate.verify_single_reference({"pmid": "99988877", "title": "Study X"})
            self.assertEqual(res.get("status"), "REJECTED_RETRACTED_PUBLICATION")
            self.assertFalse(res.get("is_verified"))

    def test_59_p0_search_planner_parenthesizes_or_branches(self):
        from generic_search_planner import QueryFamilySearchPlanner

        planner = QueryFamilySearchPlanner({
            "interventions_or_exposures": [{"name": "Metformin"}],
            "target_condition": {"name_en": "Diabetes"},
        })
        fams = planner.build_query_families()
        q11 = fams["HISTORICAL_FOUNDATIONAL"]["query"]
        self.assertIn('("Metformin" OR "Diabetes") AND', q11)

    def test_60_p0_typography_rules_no_double_english_paren(self):
        from persian_medical_typography_linter import PersianMedicalTypographyLinter

        linter = PersianMedicalTypographyLinter()
        out = linter.format_text("پدیده آپوپتوز (Apoptosis) و هم‌افزایی (Synergism) بررسی شد.")
        self.assertNotIn("(Apoptosis) (Apoptosis)", out)
        self.assertNotIn("(Synergism) (Synergism)", out)


if __name__ == "__main__":
    unittest.main()
