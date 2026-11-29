#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v113_enhancements.py - Rigorous Verification Suite for v11.3 Enhancements:
1. MeSH Query Expander: Two-tier cascaded search logic (MeSH Precision vs Free-Text Fallback).
2. PICO/PECO Matrix: Structural presence in Section 15 without altering canonical 28 sections.
3. Multi-Model Power Calculations: Study-design specific formulas (ARRIVE/Festing, NIH in vitro, Chow clinical).
"""

import os
import sys
import unittest

TESTS_DIR = os.path.dirname(__file__)
SCRIPTS_DIR = os.path.abspath(os.path.join(TESTS_DIR, "..", "scripts"))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from mesh_query_expander import MeSHQueryExpander
from generate_compliant_proposal import ProposalGenerator
from methodology_completeness_gate import MethodologyCompletenessGate

class TestV113Enhancements(unittest.TestCase):
    """Verifies MeSH expansion, PICO structural fidelity, and sample size rigor."""

    def test_mesh_tier1_precision_query(self):
        """Tier 1 creates structured Boolean query with [MeSH Terms] and [Title/Abstract]."""
        topic = "بررسی اثر هم‌افزایی متفورمین بر آپوپتوز سلول‌های سرطانی کولورکتال"
        q = MeSHQueryExpander.build_tier1_precision_mesh_query(topic, ["metformin"])
        self.assertIn("Colorectal Neoplasms", q)
        self.assertIn("[MeSH Terms]", q)
        self.assertIn("Apoptosis", q)
        self.assertIn("metformin", q)

    def test_mesh_tier2_fallback_query(self):
        """Tier 2 fallback produces clean free-text keywords for high recall."""
        topic = "بررسی آپوپتوز و اتوفاژی در بیماری آلزایمر"
        q = MeSHQueryExpander.build_tier2_fallback_query(topic)
        self.assertTrue(len(q) > 10)
        self.assertIn("Alzheimer", q)
        self.assertIn("Apoptosis", q)

    def test_pico_peco_matrix_in_section_15(self):
        """Section 15 contains PECO/PICO markdown table while keeping canonical 28-section numbering intact."""
        sample_data = {
            "title_fa": "مطالعه مداخله فرضی در رده سلولی HCT116",
            "title_en": "Hypothetical Intervention Study in HCT116",
            "framework": "EXPERIMENTAL_IN_VITRO",
            "research_problem_model": {
                "framework": "EXPERIMENTAL_IN_VITRO",
                "target_condition": {"name_fa": "سرطان کولون", "name_en": "Colorectal Neoplasms"},
                "population_or_model": {"primary_system": "رده سلولی HCT116"},
                "interventions_or_exposures": [{"name": "ترکیب فرضی A"}],
                "primary_outcomes": [{"name": "زیست‌پذیری سلولی"}, {"name": "درصد آپوپتوز"}]
            }
        }
        md = ProposalGenerator.assemble_pajooheshyar_28(sample_data)
        
        # Verify Section 15 header is preserved
        self.assertIn("## ۱۵. جامعه مورد مطالعه", md)
        self.assertIn("PECO Framework", md)
        self.assertIn("| **P (سیستم سلولی / مدل بیولوژیک (Population/Model))** |", md)
        self.assertIn("| **O (پیامدهای مولکولی و آپوپتوز (Outcomes))** |", md)

        # Validate gate still passes 100%
        gate_res = MethodologyCompletenessGate.validate(md)
        self.assertTrue(gate_res.is_complete)
        self.assertEqual(gate_res.compliance_score, 100.0)

    def test_sample_size_formula_study_diversity(self):
        """Section 22 generates design-tailored formulas with authoritative citations."""
        # 1. Animal In Vivo -> Festing (2002) & ARRIVE
        animal_data = {
            "title_fa": "مطالعه حیوانی اثر محافظتی ترکیب X",
            "framework": "EXPERIMENTAL_ANIMAL",
            "research_problem_model": {
                "framework": "EXPERIMENTAL_ANIMAL",
                "population_or_model": {"primary_system": "رت‌های نژاد ویستار"}
            }
        }
        animal_md = ProposalGenerator.assemble_pajooheshyar_28(animal_data)
        self.assertIn("ARRIVE Guidelines", animal_md)
        self.assertIn("Festing", animal_md)
        self.assertIn("E = (N - 1) - B - (T - 1)", animal_md)

        # 2. Clinical Human -> Chow et al. (2017)
        clinical_data = {
            "title_fa": "کارآزمایی بالینی مداخله Y در بیماران دیابتی",
            "framework": "PICO",
            "research_problem_model": {
                "framework": "PICO",
                "population_or_model": {"primary_system": "بیماران مبتلا به دیابت نوع ۲"}
            }
        }
        clinical_md = ProposalGenerator.assemble_pajooheshyar_28(clinical_data)
        self.assertIn("Chow", clinical_md)
        self.assertIn(r"\Delta^2", clinical_md)
        self.assertIn("MCID", clinical_md)
        self.assertIn("SAMPLE_SIZE_REQUIRES_INPUT", clinical_md)

        # 3. In Vitro Cellular -> NIH Reproducibility Guidelines
        cell_data = {
            "title_fa": "مطالعه آزمایشگاهی سمیت سلولی ترکیب Z",
            "framework": "EXPERIMENTAL_IN_VITRO",
            "research_problem_model": {
                "framework": "EXPERIMENTAL_IN_VITRO",
                "population_or_model": {"primary_system": "سلول‌های کشت اولیه"}
            }
        }
        cell_md = ProposalGenerator.assemble_pajooheshyar_28(cell_data)
        self.assertIn("Mead's Resource Equation", cell_md)
        self.assertIn("SAMPLE_SIZE_REQUIRES_INPUT", cell_md)

    def test_baseline_paper_quality_auditor_and_section_3_rob_table(self):
        """BaselinePaperQualityAuditor evaluates papers and renders markdown matrix table in Section 3."""
        from pre_emptive_risk_of_bias_mitigator import BaselinePaperQualityAuditor
        from proposal_research_dossier import ProposalResearchDossier

        papers = [
            {
                "pmid": "31111111",
                "doi": "10.1016/j.biopha.2021.01",
                "title": "Randomized double-blind evaluation of compound against baseline control with triplicate runs",
                "abstract": "We conducted a randomized double-blind trial. Vehicle control was used. Results showed p < 0.01 in triplicate experiments.",
                "passages": ["Assays performed in independent triplicate with vehicle control."]
            },
            {
                "pmid": "32222222",
                "doi": "10.1016/j.biopha.2021.02",
                "title": "Preliminary brief observation report",
                "abstract": "Brief notes recorded under laboratory observation.",
                "passages": []
            }
        ]

        # 1. Direct Auditor test
        evals = BaselinePaperQualityAuditor.evaluate_corpus(papers)
        self.assertEqual(len(evals), 2)
        self.assertEqual(evals[0]["domains"]["d1_randomization"], "LOW_RISK")
        self.assertEqual(evals[0]["domains"]["d2_blinding"], "LOW_RISK")
        self.assertEqual(evals[0]["domains"]["d3_controls_rigor"], "LOW_RISK")
        self.assertEqual(evals[0]["overall_rob"], "LOW_RISK")
        self.assertEqual(evals[1]["overall_rob"], "HIGH_RISK")

        tbl = BaselinePaperQualityAuditor.render_markdown_table(evals)
        self.assertIn("ریسک کلی سوگیری", tbl)
        self.assertIn("31111111", tbl)

        # 2. Dossier Integration test
        dossier = ProposalResearchDossier(topic="تست سوگیری")
        for p in papers:
            dossier.add_evidence_paper(
                pmid=p["pmid"],
                doi=p["doi"],
                title=p["title"],
                authors=["Author X"],
                year=2021,
                is_full_text=True,
                verified=True,
                passages=p["passages"]
            )
        rob_dossier = dossier.audit_baseline_literature_quality()
        self.assertEqual(len(rob_dossier), 2)
        dossier_dict = dossier.to_dict()
        self.assertIn("literature_rob_evaluations", dossier_dict)

        # 3. Section 3 Integration in generated proposal
        prop_data = {
            "title_fa": "طرح آزمایشی",
            "studies": papers,
            "research_problem_model": {
                "target_condition": {"name_fa": "بیماری هدف", "name_en": "Disease Target"},
                "population_or_model": {"primary_system": "مدل هدف"},
                "interventions_or_exposures": [{"name": "ترکیب T"}]
            }
        }
        prop_md = ProposalGenerator.assemble_pajooheshyar_28(prop_data)
        self.assertIn("Baseline Literature Risk of Bias Audit", prop_md)
        self.assertIn("31111111", prop_md)

    def test_pipeline_filters_off_topic_candidates(self):
        """Pipeline filters out irrelevant or biologically incompatible papers using GenericReferenceAuditor."""
        from generic_reference_auditor import GenericReferenceAuditor

        candidate_records = [
            {
                "pmid": "99999991",
                "doi": "10.1000/vet1",
                "title": "Bovine mastitis in dairy cattle herd lactation",
                "abstract": "Investigation of dairy cows milk yield and udder infections in veterinary agriculture.",
                "year": 2023
            },
            {
                "pmid": "99999992",
                "doi": "10.1000/cancer1",
                "title": "Therapeutic compound induces apoptotic death in cancer cells",
                "abstract": "Treatment inhibited growth and induced cell apoptosis in experimental model with p < 0.01.",
                "year": 2023
            }
        ]
        problem_model = {
            "domain": "oncology",
            "target_condition": {"name_en": "cancer", "name_fa": "سرطان"},
            "population_or_model": {"primary_system": "cancer cells"},
            "interventions_or_exposures": [{"name": "compound"}]
        }

        sel_res = GenericReferenceAuditor.select_optimal_proposal_references(
            candidate_records=candidate_records,
            problem_model=problem_model,
            max_references=10,
            min_references=1,
            no_quota_filling=False
        )

        selected_pmids = [s.get("pmid") for s in sel_res["selected_references"]]
        self.assertNotIn("99999991", selected_pmids, "Off-topic veterinary paper must be strictly rejected")
        self.assertIn("99999992", selected_pmids, "On-topic target paper must be selected")
        
        # Verify exclusion recorded in funnel
        excluded_ids = [e.get("ref_id") for e in sel_res.get("excluded_candidates", [])]
        self.assertTrue(any("10.1000/vet1" in str(eid) or "mastitis" in str(eid).lower() for eid in excluded_ids))

    def test_section_2_evidence_argumentation_and_citations(self):
        """Section 2 synthesizes layered evidence-grounded problem statement with valid citations and research gaps."""
        studies = [
            {
                "citation_number": 1,
                "pmid": "31000001",
                "doi": "10.1000/sample1",
                "title": "Direct cellular efficacy of therapeutic compound",
                "authors": ["Author Alpha", "Author Beta"],
                "year": 2022,
                "evidence_role": "DIRECT_EVIDENCE",
                "final_inclusion_reason": "INTERVENTION_EFFICACY_EVIDENCE"
            },
            {
                "citation_number": 2,
                "pmid": "31000002",
                "doi": "10.1000/sample2",
                "title": "Molecular signaling and apoptotic pathway induction",
                "authors": ["Author Gamma"],
                "year": 2023,
                "evidence_role": "MECHANISTIC_EVIDENCE",
                "final_inclusion_reason": "MECHANISTIC_RATIONALE"
            }
        ]
        prop_data = {
            "title_fa": "بررسی اثر درمانی مداخله تجربی در مدل بیماری",
            "title_en": "Evaluation of experimental intervention in disease model",
            "studies": studies,
            "research_problem_model": {
                "domain": "oncology",
                "target_condition": {"name_fa": "بیماری هدف", "name_en": "Target Disease"},
                "population_or_model": {"primary_system": "سلول‌های هدف"},
                "interventions_or_exposures": [{"name": "مداخله زیستی Alpha"}]
            }
        }
        md = ProposalGenerator.assemble_pajooheshyar_28(prop_data)

        # 1. Section 2 presence and citations
        self.assertIn("## ۲. بیان مسئله", md)
        self.assertIn("[1]", md)
        self.assertIn("شکاف‌های پژوهشی شناسایی‌شده", md)

        # 2. Section 28 presence and synchronization
        self.assertIn("## ۲۸. منابعی که استفاده شد", md)
        self.assertIn("[1] Author Alpha", md)
        self.assertIn("[2] Author Gamma", md)

        # 3. PostResearchCitationAuditor validates citation integrity
        from generic_reference_auditor import PostResearchCitationAuditor
        cite_audit = PostResearchCitationAuditor.audit_proposal_citations(md, studies)
        self.assertEqual(cite_audit["unresolved_placeholders_count"], 0)
        self.assertEqual(cite_audit["total_citations_in_text"], 2)

    def test_docx_no_heading_fallthrough_duplication(self):
        """Verify DocxBuilder does not duplicate headings or reference items as body paragraphs."""
        import tempfile
        import docx
        from docx_builder import DocxBuilder

        sample_md = (
            "# عنوان اصلی\n"
            "## ۲۱. تعیین ابزار گردآوری\n"
            "توضیحات ابزار گردآوری داده‌ها.\n"
            "## ۲۸. منابع\n"
            "[1] Alpha et al. First study. Journal. 2023.\n"
            "[2] Beta et al. Second study. Nature. 2022.\n"
        )
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tf:
            out_docx = tf.name

        try:
            DocxBuilder.build_docx_from_markdown(sample_md, out_docx)
            doc = docx.Document(out_docx)
            texts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            # With fallthrough bug, there were 11 paragraphs (each heading and reference appeared twice)
            # With fix, there are exactly 6 paragraphs
            self.assertEqual(len(texts), 6)
            self.assertNotIn("## ۲۱. تعیین ابزار گردآوری", texts)
            self.assertNotIn("## ۲۸. منابع", texts)
            self.assertEqual(texts.count("[1] Alpha et al. First study. Journal. 2023."), 1)
        finally:
            if os.path.exists(out_docx):
                os.remove(out_docx)

    def test_equator_no_substring_false_positives(self):
        """Verify EQUATOR auditor does not falsely flag in vitro cellular study as ARRIVE 2.0 animal study."""
        from equator_compliance_auditor import EquatorComplianceAuditor

        # Persian text containing common words with substring 'رت' (صورت، قدرت، مهارت) or 'موش' (خاموش)
        in_vitro_text = {
            1: "عنوان طرح ارزیابی سلولی",
            2: "به صورت جامع و با تکیه بر مهارت آزمایشگاهی و قدرت تشخیصی، رده سلولی کشت داده شد. دستگاه پس از سنجش خاموش گردید.",
            13: "کشت سلول‌ها در پلیت ۹۶ خانه‌ای انجام شد.",
            15: "سلول‌های سرطان ریه در محیط استاندارد کشت داده شدند.",
            27: "سنجش زیست‌پذیری سلولی با آزمون MTT و فلوسایتومتری."
        }
        guidelines = EquatorComplianceAuditor.detect_applicable_guidelines(in_vitro_text)
        self.assertIn("OECD_GCCP_CELL_CULTURE", guidelines)
        self.assertNotIn("ARRIVE_2_0_ANIMAL_STUDIES", guidelines, "In vitro study must NOT trigger ARRIVE 2.0 due to 'صورت' or 'مهارت'")

    def test_methodology_research_subagent_derives_cohesive_protocol(self):
        """Verifies MethodologyResearchSubagent derives cohesive, non-chimera protocols."""
        from methodology_research_subagent import MethodologyResearchSubagent

        res = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="ارزیابی هم‌افزایی ترکیب داروی الف با داروی ب در رده‌های سلولی",
            target_model="رده سلولی سرطان",
            interventions=["داروی الف", "داروی ب"]
        )
        self.assertEqual(res.archetype, "IN_VITRO_CELLULAR_COMBINATION")
        self.assertEqual(res.coherence_score, 1.0)
        self.assertIn(22, res.formatted_sections_fa)
        self.assertIn("Mead's Resource Equation", res.formatted_sections_fa[22])
        self.assertIn("Two-Way", res.formatted_sections_fa[23])
        self.assertIn("GAPDH و ACTB", res.formatted_sections_fa[23])
        self.assertIn("Cell-Free Blank", res.formatted_sections_fa[27])

    def test_methodology_research_subagent_detects_chimera_inconsistencies(self):
        """Verifies detection of biostatistical formula contradiction and missing cell-free blank."""
        from methodology_research_subagent import MethodologyResearchSubagent

        incoherent_text = (
            "## ۲۲. حجم نمونه\n"
            r"$$n = \frac{2(Z_{1-\alpha/2} + Z_{1-\beta})^2 \cdot \sigma^2}{d^2}$$" + "\n"
            "با ۳ تکرار n=3 برای هر گروه.\n\n"
            "## ۲۷. روش اجرا\n"
            "سنجش زیست‌پذیری سلول‌ها صرفاً با کیت MTT و کنترل حلال انجام می‌شود."
        )
        audit = MethodologyResearchSubagent.audit_chimera_inconsistencies(incoherent_text)
        self.assertFalse(audit["is_cohesive"])
        self.assertGreaterEqual(audit["findings_count"], 1)
        self.assertTrue(any("BIOSTATISTICAL_CONTRADICTION" in f for f in audit["findings"]))
        self.assertTrue(any("ASSAY_INTERFERENCE_DEFECT" in f for f in audit["findings"]))

    def test_mock_grant_review_detects_contradictions(self):
        """Verifies Reviewer 1 and Reviewer 2 adversarial detections."""
        from mock_grant_review_panel import MockGrantReviewPanel

        sections = {
            1: "## ۱. موضوع\nبررسی مهار رده‌های سلولی سرطان",
            2: "## ۲. بیان مسئله\n" + "بر اساس گزارش GLOBOCAN 2020 تعداد مبتلایان ۲.۲ میلیون نفر بوده است. ادعا می‌شود برای نخستین بار در دنیا این پژوهش انجام می‌گردد. " * 5,
            3: "## ۳. مرور بر منابع\n" + "مطالعه Li 2026 روی موش‌های سرطان پستان با مهار IDO1 آپوپتوز را نشان داد. [1] " * 5,
            6: "## ۶. اهداف\nبررسی سمیت و آپوپتوز",
            11: "## ۱۱. متغیرها\nمتغیر مستقل و وابسته",
            13: "## ۱۳. روش\nکشت سلولی با کنترل منفی",
            22: "## ۲۲. حجم نمونه\n" + r"$$n = \frac{2(Z_{1-\alpha/2} + Z_{1-\beta})^2 \cdot \sigma^2}{d^2}$$" + "\nتعداد n=3 تکرار بیولوژیک.",
            23: "## ۲۳. تحلیل داده\nتحلیل با آزمون ANOVA",
            24: "## ۲۴. اخلاق\nکد اخلاق سازمانی رعایت گردید.",
            25: "## ۲۵. ایمنی\nرعایت نکات ایمنی زیستی BSL-2.",
            26: "## ۲۶. محدودیت\nمحدودیت‌های مطالعه.",
            27: "## ۲۷. شیوه اجرا\nسنجش MTT و فلوسایتومتری آپوپتوز."
        }
        res = MockGrantReviewPanel.conduct_panel_review(sections)
        # Should detect outdated epidemiology (2020) and unsubstantiated novelty claim
        r1_eval = res.reviewer_evaluations["REVIEWER_1"]
        self.assertTrue(any("OUTDATED_EPIDEMIOLOGY" in w for w in r1_eval["weaknesses"]))
        self.assertTrue(any("UNSUBSTANTIATED_NOVELTY_CLAIM" in w for w in r1_eval["weaknesses"]))

        # Should detect sample size contradiction in Reviewer 2
        r2_eval = res.reviewer_evaluations["REVIEWER_2"]
        self.assertTrue(any("BIOSTATISTICAL_SAMPLE_SIZE_CONTRADICTION" in cf for cf in r2_eval["critical_flaws"]))
        self.assertEqual(res.funding_verdict, "REVISION_REQUIRED")


if __name__ == "__main__":
    unittest.main()
