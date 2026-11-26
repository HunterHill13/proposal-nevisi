"""Regression tests for proposal-nevisi v14.3.2 cross-topic root-cause hardening.

Covers all 4 root-cause axes:
1. DOCX non-approved proposal wording ('پیشنهاد طرح پژوهشی') + premature_approval_terms_detected == [].
2. Post-patch regression drift gates: check_vancouver_monotonic_order & check_enumeration_count_consistency.
3. Boolean set-logic inclusion audit & 2-block foundational complementary query.
4. Domain-nuance comparative unit commensurability (MASS_DOSE vs VIRAL_PARTICLE_TITER).
"""

import json
import os
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

SCRIPTS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "scripts")
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from citation_tracker import (
    check_enumeration_count_consistency,
    check_vancouver_monotonic_order,
)
from docx_builder import build_proposal_docx
from generic_comparability_engine import GenericComparabilityEngine
from mesh_query_expander import MeSHQueryExpander
from proposal_readiness_gate import ProposalReadinessGate


class TestV1432RootCauseHardening(unittest.TestCase):
    def test_01_docx_uses_non_approved_proposal_wording_and_passes_cover_check(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(
                    "## 1. عنوان طرح\n"
                    "پیشنهاد طرح پژوهشی بررسی ساختاریافته\n\n"
                    "## 16. محل اجرای پژوهش\n"
                    "دانشگاه علوم پزشکی تهران، مرکز تحقیقات بالینی\n"
                )
            docx_path = os.path.join(tmpdir, "proposal.docx")
            build_proposal_docx(md_path, docx_path)
            self.assertTrue(os.path.exists(docx_path))

            with zipfile.ZipFile(docx_path, "r") as zf:
                doc_xml = zf.read("word/document.xml")
            root = ET.fromstring(doc_xml)
            all_text = " ".join(t.text for t in root.iter() if t.tag.endswith("}t") and t.text)
            self.assertIn("پیشنهاد طرح پژوهشی", all_text)
            self.assertNotIn("طرح پژوهشی مصوب", all_text)
            self.assertNotIn("محل اجرای مصوب", all_text)

            report_path = os.path.join(tmpdir, "DOCX_INSPECTION_REPORT.json")
            with open(report_path, "r", encoding="utf-8") as f:
                report = json.load(f)
            self.assertEqual(report.get("premature_approval_terms_detected"), [])

    def test_02_post_edit_vancouver_monotonic_and_enumeration_drift_gates(self):
        # Out-of-order Vancouver jump: [1] -> [3] -> [2]
        bad_vancouver = "## 2. بیان مسئله\nمطالعه اول [1] و مطالعه سوم [3] پیش از مطالعه دوم [2] آمده است.\n"
        van_res = check_vancouver_monotonic_order(bad_vancouver)
        self.assertFalse(van_res["is_monotonic"])
        self.assertEqual(van_res["violations"][0]["citation"], 3)
        self.assertEqual(van_res["violations"][0]["expected"], 2)

        good_vancouver = "## 2. بیان مسئله\nمطالعه اول [1] و دوم [2] و سوم [3] به ترتیب آمده‌اند.\n"
        self.assertTrue(check_vancouver_monotonic_order(good_vancouver)["is_monotonic"])

        # Declared 4 challenges, listed only 3 items
        bad_enum = (
            "## 3. مرور متون\n"
            "چهار چالش اصلی پیش رو عبارتند از:\n"
            "1. چالش اول\n"
            "2. چالش دوم\n"
            "3. چالش سوم\n"
        )
        enum_res = check_enumeration_count_consistency(bad_enum)
        self.assertFalse(enum_res["is_consistent"])
        self.assertEqual(enum_res["mismatches"][0]["declared_count"], 4)
        self.assertEqual(enum_res["mismatches"][0]["actual_count"], 3)

        # ProposalReadinessGate must catch both when proposal_text is supplied
        gate_res = ProposalReadinessGate.check_all(
            proposal_context={"proposal_text": bad_vancouver + "\n" + bad_enum},
            mode="quick",
        )
        self.assertFalse(gate_res.can_proceed)
        self.assertIn("vancouver_monotonic_check", gate_res.failed_modules)
        self.assertIn("enumeration_count_check", gate_res.failed_modules)

    def test_03_boolean_set_logic_inclusion_audit_and_complementary_query(self):
        primary_3block = (
            '("Neoplasms"[MeSH Terms] OR "cancer"[Title/Abstract]) AND '
            '("Immunotherapy"[MeSH Terms] OR "vaccine"[Title/Abstract]) AND '
            '("Randomized Controlled Trial"[Publication Type] OR "clinical trial"[Title/Abstract])'
        )
        foundational_papers = [
            {
                "pmid": "100001",
                "title": "Direct gene transfer into mouse muscle in vivo",
                "abstract": "Intramuscular injection of purified RNA and DNA plasmids in murine skeletal muscle.",
                "mesh_terms": ["Gene Transfer Techniques", "Muscle, Skeletal", "RNA"],
            },
            {
                "pmid": "100002",
                "title": "Clinical trial of immunotherapy vaccine in cancer patients",
                "abstract": "A randomized clinical trial evaluating cancer immunotherapy.",
                "mesh_terms": ["Neoplasms", "Immunotherapy"],
            },
        ]
        audit = MeSHQueryExpander.audit_boolean_set_inclusion(primary_3block, foundational_papers)
        self.assertTrue(audit["requires_complementary_dual_path"])
        self.assertEqual(audit["excluded_count"], 1)
        self.assertEqual(audit["excluded_papers"][0]["paper_id"], "100001")

        comp_q = MeSHQueryExpander.build_foundational_complementary_query(
            "mRNA lipid nanoparticle delivery and innate immune activation",
            custom_agents=["mRNA", "LNP"],
        )
        self.assertTrue(bool(comp_q.strip()))

    def test_04_comparative_unit_incommensurability_detection(self):
        unit_cmp = GenericComparabilityEngine.evaluate_unit_comparability("30 µg IM", "5e10 vp IM")
        self.assertFalse(unit_cmp["is_commensurable"])
        self.assertEqual(unit_cmp["status"], "INCOMMENSURABLE_UNITS")

        pair_res = GenericComparabilityEngine.evaluate_pair(
            {
                "study_id": "STUDY_A",
                "study_design": "CLINICAL_TRIAL",
                "design_specific_attributes": {
                    "target_population_criteria": "Healthy adults",
                    "intervention_regimen": "30 µg prime-boost",
                    "comparator_type": "Placebo",
                },
            },
            {
                "study_id": "STUDY_B",
                "study_design": "CLINICAL_TRIAL",
                "design_specific_attributes": {
                    "target_population_criteria": "Healthy adults",
                    "intervention_regimen": "5e10 vp single dose",
                    "comparator_type": "Placebo",
                },
            },
        )
        self.assertEqual(pair_res["overall_comparability"], "LOW_COMPARABILITY")
        statuses = {d["dimension_name"]: d["status"] for d in pair_res["evaluated_dimensions"]}
        self.assertEqual(statuses.get("intervention_regimen"), "INCOMMENSURABLE_UNITS")


if __name__ == "__main__":
    unittest.main()
