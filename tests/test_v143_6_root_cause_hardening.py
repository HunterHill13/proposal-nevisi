"""Regression tests for proposal-nevisi v14.3.6 root-cause hardening.

Covers:
1. DOCX '## بخش ۲۸: منابع...' prefix recognition + Latin-extended (\u00C0-\u024F) bidi token integrity.
2. Deterministic cross-section glossary & terminology diff (verify_cross_section_consistency.py).
3. Dual-path Block 1 intervention/platform symmetry audit (audit_dual_path_block_symmetry).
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

from docx_builder import build_proposal_docx
from mesh_query_expander import MeSHQueryExpander
from verify_cross_section_consistency import verify_cross_section_glossary_and_terms


class TestV1436RootCauseHardening(unittest.TestCase):
    def test_01_docx_bakhsh28_prefix_and_latin_extended_author_integrity(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(
                    "## 1. عنوان طرح\n"
                    "پیشنهاد طرح پژوهشی بررسی ساختاریافته\n\n"
                    "## 2. بیان مسئله\n"
                    "پژوهش‌های Karikó و Pirçon نشانگر پیشرفت این حوزه است [1].\n\n"
                    "## بخش ۲۸: منابعی که استفاده شد و فهرست نهایی\n"
                    "1. Karikó K, Buckstein M, Ni H, Weissman D. Suppression of RNA recognition (2005). Immunity. 2005;23(2):165-175.\n"
                )
            docx_path = os.path.join(tmpdir, "proposal.docx")
            build_proposal_docx(md_path, docx_path)

            with zipfile.ZipFile(docx_path, "r") as zf:
                doc_xml = zf.read("word/document.xml").decode("utf-8")

            # Section 28 with 'بخش' prefix must trigger LTR add_ref_item (<w:bidi w:val="0"/>)
            self.assertIn('w:val="0"', doc_xml)
            # Latin-extended names must NOT be split with \u200e inside the word
            self.assertNotIn("Karik\u200e", doc_xml)
            self.assertNotIn("Pir\u200e", doc_xml)
            root = ET.fromstring(doc_xml)
            all_text = " ".join(t.text for t in root.iter() if t.tag.endswith("}t") and t.text)
            self.assertIn("Karikó", all_text)
            self.assertIn("Pirçon", all_text)

    def test_02_verify_cross_section_glossary_and_terms(self):
        md_text = (
            "## 5. تعریف واژه‌ها\n"
            "ارزیابی جامع (ABC) به معنای بررسی سیستماتیک است.\n\n"
            "## 13. روش اجرا\n"
            "این مطالعه با راهبرد جستجوی دومسیره انجام می‌شود.\n\n"
            "## 27. مراحل اجرایی طرح\n"
            "اجرا بر پایه روش جستجوی ماژولار و چارچوب ABC خواهد بود.\n"
        )
        res = verify_cross_section_glossary_and_terms(md_text)
        self.assertFalse(res["is_consistent"])
        self.assertGreaterEqual(res["terminology_drifts_count"], 1)
        self.assertIn("ABC", res["sec5_defined_acronyms"])
        self.assertEqual(res["unused_sec5_acronyms_in_downstream"], [])

    def test_03_dual_path_block1_symmetry_audit(self):
        path1 = '("PlatformA"[tiab] OR "PlatformB"[tiab]) AND ("Neoplasms"[tiab]) AND ("Clinical Trial"[tiab])'
        path2_asym = '("PlatformA"[tiab]) AND ("Stability"[tiab])'
        res_bad = MeSHQueryExpander.audit_dual_path_block_symmetry(path1, path2_asym)
        self.assertFalse(res_bad["is_symmetrical"])
        self.assertIn("platformb", res_bad["missing_from_path2_block1"])

        path2_sym = '("PlatformA"[tiab] OR "PlatformB"[tiab]) AND ("Stability"[tiab])'
        res_ok = MeSHQueryExpander.audit_dual_path_block_symmetry(path1, path2_sym)
        self.assertTrue(res_ok["is_symmetrical"])


if __name__ == "__main__":
    unittest.main()
