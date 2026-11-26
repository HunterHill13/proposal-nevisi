"""Regression tests for proposal-nevisi v14.3.3 cross-section & lint hardening.

Covers all 4 general, topic-agnostic axes:
1. Cross-section terminology consistency checker (Sections 13/14/22 vs 2/4/23/26/27).
2. Section 11 variable table Type-Unit Semantic Linter (quantitative unit/metric requires 'کمی').
3. Cross-database search syntax portability validator & Scopus/WoS portable converter.
4. Intra-sentence redundant phrase echo guard.
"""

import os
import sys
import unittest

SCRIPTS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "scripts")
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from mesh_query_expander import MeSHQueryExpander
from persian_medical_typography_linter import (
    detect_intra_sentence_phrase_echo,
    lint_section11_variable_table,
)
from proposal_readiness_gate import ProposalReadinessGate
from proposal_structure_validator import ProposalStructureValidator


class TestV1433CrossSectionAndLint(unittest.TestCase):
    def test_01_cross_section_terminology_consistency(self):
        drifted_proposal = (
            "## 13. روش اجرای پژوهش\n"
            "در این مطالعه از راهبرد جستجوی دومسیره برای بازیابی شواهد استفاده می‌شود.\n\n"
            "## 26. محدودیت‌های پژوهش\n"
            "محدودیت ناشی از ساختار جستجوی ماژولار در پایگاه‌ها بررسی خواهد شد.\n"
        )
        res = ProposalStructureValidator.check_cross_section_terminology_consistency(drifted_proposal)
        self.assertFalse(res["is_consistent"])
        self.assertEqual(res["drifts"][0]["section"], 26)
        self.assertEqual(res["drifts"][0]["pair_id"], "search_paradigm")

        aligned_proposal = drifted_proposal.replace("جستجوی ماژولار", "جستجوی دومسیره")
        self.assertTrue(
            ProposalStructureValidator.check_cross_section_terminology_consistency(aligned_proposal)["is_consistent"]
        )

    def test_02_section11_variable_table_type_unit_linter(self):
        bad_sec11 = (
            "## 11. جدول متغیرها\n"
            "| نام متغیر | نقش متغیر | ماهیت داده‌ها | شاخص‌های گزارش‌دهی |\n"
            "|---|---|---|---|\n"
            "| دوز مداخله | مستقل | کیفی | میانگین و درصد تغییر دوز (mg) |\n"
        )
        res = lint_section11_variable_table(bad_sec11)
        self.assertFalse(res["is_consistent"])
        self.assertEqual(res["violations_count"], 1)

        good_sec11 = bad_sec11.replace("| کیفی |", "| کمی پیوسته |")
        self.assertTrue(lint_section11_variable_table(good_sec11)["is_consistent"])

    def test_03_cross_database_syntax_portability(self):
        missing_and = '("Neoplasms"[MeSH Terms]) ("Immunotherapy"[Title/Abstract] OR "therapy"[tiab])'
        res_missing_and = MeSHQueryExpander.validate_cross_database_portability(missing_and)
        self.assertFalse(res_missing_and["is_portable"])
        self.assertIn("MISSING_EXPLICIT_BOOLEAN_OPERATOR_BETWEEN_BLOCKS", res_missing_and["issues"])

        mesh_only = '("Neoplasms"[MeSH Terms]) AND ("Immunotherapy"[Title/Abstract] OR "therapy"[tiab])'
        res_bad = MeSHQueryExpander.validate_cross_database_portability(mesh_only)
        self.assertFalse(res_bad["is_portable"])
        self.assertTrue(any("MESH_ONLY_BLOCK_1" in iss for iss in res_bad["issues"]))

        portable_src = '("Neoplasms"[MeSH Terms] OR "cancer*"[Title/Abstract]) AND ("Immunotherapy"[MeSH Terms] OR "immunotherapy"[tiab])'
        res_ok = MeSHQueryExpander.validate_cross_database_portability(portable_src)
        self.assertTrue(res_ok["is_portable"])
        self.assertNotIn("[MeSH Terms]", res_ok["scopus_wos_portable_query"])
        self.assertNotIn("[tiab]", res_ok["scopus_wos_portable_query"])
        self.assertIn("AND", res_ok["scopus_wos_portable_query"])

    def test_04_intra_sentence_phrase_echo_and_gate_integration(self):
        echo_text = (
            "## 24. ملاحظات اخلاقی\n"
            "پروتکل این پژوهش پس از تایید کمیته اخلاق در پژوهش دانشگاه توسط کمیته اخلاق در پژوهش دانشگاه ثبت می‌گردد.\n"
        )
        echo_res = detect_intra_sentence_phrase_echo(echo_text)
        self.assertTrue(echo_res["has_echo"])
        self.assertGreaterEqual(echo_res["echoes_count"], 1)

        clean_text = (
            "## 24. ملاحظات اخلاقی\n"
            "پروتکل این پژوهش پس از بررسی و تایید کمیته اخلاق در پژوهش دانشگاه، کد مصوب دریافت می‌کند.\n"
        )
        self.assertFalse(detect_intra_sentence_phrase_echo(clean_text)["has_echo"])

        gate_res = ProposalReadinessGate.check_all(
            proposal_context={"proposal_text": echo_text},
            mode="quick",
        )
        self.assertFalse(gate_res.can_proceed)
        self.assertIn("intra_sentence_echo_check", gate_res.failed_modules)


if __name__ == "__main__":
    unittest.main()
