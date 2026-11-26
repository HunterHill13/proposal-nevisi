"""Regression tests for proposal-nevisi v14.3.4 systemic diagnosis hardening.

Covers:
1. DOCX Section 28 English reference LTR isolation (<w:bidi w:val="0"/>) & clean cover labels.
2. Proprietary product-code bias detection in Boolean blocks (PROPRIETARY_CODE_BIAS_RISK).
3. Temporal & structural parity gate (past calendar search cutoff & Sec 12 vs Sec 27 parity).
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
from proposal_readiness_gate import ProposalReadinessGate
from proposal_structure_validator import ProposalStructureValidator


class TestV1434SystemicDiagnosis(unittest.TestCase):
    def test_01_docx_english_refs_have_explicit_ltr_bidi_zero_and_clean_cover(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            md_path = os.path.join(tmpdir, "proposal.md")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(
                    "## 1. عنوان طرح\n"
                    "پیشنهاد طرح پژوهشی بررسی ساختاریافته\n\n"
                    "## 28. فهرست منابع\n"
                    "1. Smith J, Doe A. Clinical trial outcomes (2022). J Med Res. 2022;10(2):120-128.\n"
                )
            docx_path = os.path.join(tmpdir, "proposal.docx")
            build_proposal_docx(md_path, docx_path)

            with zipfile.ZipFile(docx_path, "r") as zf:
                doc_xml = zf.read("word/document.xml").decode("utf-8")

            self.assertIn('w:val="0"', doc_xml)
            self.assertNotIn("کهن‌الگوی متدولوژیک", doc_xml)
            self.assertIn("نوع و طراحی مطالعه", doc_xml)

    def test_02_proprietary_code_bias_detection_in_boolean_block(self):
        biased_q = '("ABC1234"[Title/Abstract] OR "XYZ-990"[tiab]) AND ("Neoplasms"[MeSH Terms] OR "tumor"[tiab])'
        res = MeSHQueryExpander.validate_cross_database_portability(biased_q)
        self.assertFalse(res["is_portable"])
        self.assertIn("PROPRIETARY_CODE_BIAS_RISK_BLOCK_1", res["issues"])

        balanced_q = '("ABC1234"[tiab] OR "monoclonal antibody"[tiab]) AND ("Neoplasms"[MeSH Terms] OR "tumor"[tiab])'
        res_ok = MeSHQueryExpander.validate_cross_database_portability(balanced_q)
        self.assertTrue(res_ok["is_portable"])

    def test_03_temporal_and_structural_parity_gate(self):
        bad_proposal = (
            "## 12. جدول زمان‌بندی مراحل طرح\n"
            "| فاز | عنوان | مدت |\n"
            "|---|---|---|\n"
            "| ۱ | طراحی | ۱ ماه |\n"
            "| ۲ | غربالگری | ۲ ماه |\n"
            "| ۳ | تحلیل | ۱ ماه |\n"
            "| ۴ | گزارش | ۱ ماه |\n\n"
            "## 13. روش اجرا\n"
            "جستجو تا پایان سال 2023 میلادی انجام خواهد شد.\n\n"
            "## 27. مراحل اجرایی طرح\n"
            "گام 1: تدوین پروتکل.\n"
            "گام 2: نگارش نهایی.\n"
        )
        res = ProposalStructureValidator.check_temporal_and_structural_parity(bad_proposal)
        self.assertFalse(res["is_aligned"])
        issue_types = {iss["type"] for iss in res["issues"]}
        self.assertIn("PAST_SEARCH_CUTOFF_IN_PROSPECTIVE_PROTOCOL", issue_types)
        self.assertIn("SECTION12_SECTION27_PHASE_STEP_PARITY_MISMATCH", issue_types)

        gate_res = ProposalReadinessGate.check_all(
            proposal_context={"proposal_text": bad_proposal},
            mode="quick",
        )
        self.assertFalse(gate_res.can_proceed)
        self.assertIn("temporal_structural_parity", gate_res.failed_modules)


if __name__ == "__main__":
    unittest.main()
