"""Regression tests for proposal-nevisi v14.3.7 V2 root-cause hardening.

Covers:
1. DOCX inline backtick stripping (`code` -> code) & zero leaked backticks.
2. Vancouver range compression ([1, 2, 3] vs [1-3]) & Section 28 Sentence case check.
3. Quoted parentheses detection (PARENTHESES_INSIDE_QUOTED_PHRASE) in Boolean queries.
4. Section 11 missing reporting metric & undefined acronym detection.
"""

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

from citation_tracker import audit_vancouver_range_and_sentence_case
from docx_builder import build_proposal_docx
from mesh_query_expander import MeSHQueryExpander
from persian_medical_typography_linter import lint_section11_variable_table


class TestV1437V2Hardening(unittest.TestCase):
    def test_01_docx_strips_inline_backticks_cleanly(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(
                    "## 1. عنوان طرح\n"
                    "پیشنهاد طرح پژوهشی بررسی ساختاریافته\n\n"
                    "## 2. بیان مسئله\n"
                    "بررسی وکتور `ChAdOx1` و توالی `poly(A)` در متن علمی [1].\n"
                )
            docx_path = os.path.join(tmpdir, "proposal.docx")
            build_proposal_docx(md_path, docx_path)

            with zipfile.ZipFile(docx_path, "r") as zf:
                doc_xml = zf.read("word/document.xml").decode("utf-8")

            root = ET.fromstring(doc_xml)
            all_text = " ".join(t.text for t in root.iter() if t.tag.endswith("}t") and t.text)
            self.assertNotIn("`", all_text)
            self.assertIn("ChAdOx1", all_text)

    def test_02_vancouver_range_compression_and_sentence_case(self):
        bad_md = (
            "## 2. بیان مسئله\n"
            "این یافته در چند مطالعه تایید شده است [1, 2, 3].\n\n"
            "## 28. فهرست منابع\n"
            "1. Smith J, Doe A, Lee B, Kim C, Patel D, Wang E. Randomized Controlled Trial Evaluating Clinical Efficacy Outcomes. J Med. 2023;10:1-9.\n"
        )
        res_bad = audit_vancouver_range_and_sentence_case(bad_md)
        self.assertFalse(res_bad["is_compliant"])
        self.assertEqual(len(res_bad["uncompressed_ranges"]), 1)
        self.assertEqual(res_bad["uncompressed_ranges"][0]["suggested"], "[1-3]")
        self.assertEqual(len(res_bad["title_case_drifts"]), 1)

        good_md = (
            "## 2. بیان مسئله\n"
            "این یافته در چند مطالعه تایید شده است [1-3].\n\n"
            "## 28. فهرست منابع\n"
            "1. Smith J, Doe A, Lee B, Kim C, Patel D, Wang E. Randomized controlled trial evaluating clinical efficacy outcomes. J Med. 2023;10:1-9.\n"
        )
        self.assertTrue(audit_vancouver_range_and_sentence_case(good_md)["is_compliant"])

    def test_03_boolean_parentheses_inside_quoted_phrase_flagged(self):
        bad_q = '("poly(A) tail"[tiab] OR "untranslated region"[tiab]) AND ("stability"[tiab])'
        res = MeSHQueryExpander.validate_cross_database_portability(bad_q)
        self.assertFalse(res["is_portable"])
        self.assertIn("PARENTHESES_INSIDE_QUOTED_PHRASE", res["issues"])

    def test_04_section11_missing_metric_and_undefined_acronym(self):
        bad_sec11 = (
            "## 11. جدول متغیرها\n"
            "| نام متغیر | نقش متغیر | ماهیت داده‌ها | شاخص‌های گزارش‌دهی |\n"
            "|---|---|---|---|\n"
            "| واکنش‌زایی موضعی | پیامد | کمی |  |\n"
            "| شاخص ZXQ | پیامد | کیفی | گزارش وضعیت ZXQ |\n"
        )
        res = lint_section11_variable_table(bad_sec11)
        self.assertFalse(res["is_consistent"])
        issue_types = {v["issue_type"] for v in res["violations"]}
        self.assertIn("MISSING_REPORTING_METRIC", issue_types)
        self.assertIn("UNDEFINED_ACRONYM_IN_SECTION11", issue_types)


if __name__ == "__main__":
    unittest.main()
