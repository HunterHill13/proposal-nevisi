"""Regression tests for proposal-nevisi v14.3.1 hotfix.

Covers:
1. narrative_review archetype classification and word-boundary biostatistics
   validation (preventing 'rat' inside 'narrative_review' from matching in_vivo).
2. DOCX cover metadata propagation from sibling PROPOSAL_SPEC.json,
   narrative_review cover mapping (SANRA instead of PRISMA-ScR & JBI),
   word-safe truncation, and DOCX_INSPECTION_REPORT.json cover fields.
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

from core_policies import classify_study_archetype
from docx_builder import build_proposal_docx
from verify_biostatistics import BiostatisticalValidator, SampleSizeCalculator


class TestV1431Hotfix(unittest.TestCase):
    def test_narrative_review_classification_and_biostats_no_rat_leak(self):
        # Explicit archetype token must resolve to narrative_review
        self.assertEqual(classify_study_archetype("narrative_review"), "narrative_review")

        # SampleSizeCalculator must route narrative_review to SANRA_NARRATIVE_SYNTHESIS
        calc = SampleSizeCalculator.compute("narrative_review")
        self.assertEqual(calc.formula_id, "SANRA_NARRATIVE_SYNTHESIS")

        # BiostatisticalValidator must NOT match "rat" inside "narrative_review"
        sec22 = (
            "این مطالعه یک مرور روایتی ساختاریافته (Narrative Review) بر روی "
            "ارزیابی واکسن‌های نوترکیب است و شامل ارزیابی کیفی بر اساس مقیاس SANRA می‌باشد."
        )
        res = BiostatisticalValidator.verify_sample_size(sec22, study_family="narrative_review")
        self.assertEqual(res.get("coherence_status"), "PASS")
        self.assertNotIn("in_vivo", str(res.get("formula_used", "")).lower())

    def test_docx_cover_metadata_narrative_review_and_word_safe_truncation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            long_location = (
                "دانشگاه علوم پزشکی شهید بهشتی، دانشکده پزشکی، گروه میکروب‌شناسی و ایمنی‌شناسی، "
                "مرکز تحقیقات بیماری‌های عفونی و واکسینولوژی کاربردی، تهران"
            )
            self.assertGreater(len(long_location), 110)

            spec_path = os.path.join(tmpdir, "PROPOSAL_SPEC.json")
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "study_family": "narrative_review",
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )

            md_path = os.path.join(tmpdir, "proposal.md")
            md_content = (
                "## 1. عنوان طرح\n"
                "بررسی روایتی ساختاریافته ایمنی‌زایی واکسن‌های نسل جدید\n\n"
                "## 16. محل اجرای پژوهش\n"
                f"{long_location}\n\n"
                "## 22. حجم نمونه و روش محاسبه آن\n"
                "مرور روایتی ساختاریافته با ارزیابی کیفی SANRA.\n"
            )
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)

            docx_path = os.path.join(tmpdir, "proposal.docx")
            build_proposal_docx(md_path, docx_path)
            self.assertTrue(os.path.exists(docx_path))

            # Inspect document.xml text for Page 1 cover metadata
            with zipfile.ZipFile(docx_path, "r") as zf:
                doc_xml = zf.read("word/document.xml")
            root = ET.fromstring(doc_xml)
            all_text = " ".join(t.text for t in root.iter() if t.tag.endswith("}t") and t.text)

            self.assertIn("مرور روایتی ساختاریافته و سنتز شواهد (Narrative Review)", all_text)
            self.assertIn("SANRA", all_text)
            self.assertNotIn("PRISMA-ScR & JBI", all_text)

            # Inspect DOCX_INSPECTION_REPORT.json
            report_path = os.path.join(tmpdir, "DOCX_INSPECTION_REPORT.json")
            self.assertTrue(os.path.exists(report_path))
            with open(report_path, "r", encoding="utf-8") as f:
                report = json.load(f)

            self.assertIn("cover_metadata_summary", report)
            self.assertIn("cover_truncated_fields", report)
            summary = report["cover_metadata_summary"]
            summary_vals = " | ".join(summary.values())
            self.assertIn("Narrative Review", summary_vals)
            self.assertIn("SANRA", summary_vals)

            # Word-safe truncation check: truncated location must end cleanly with "..."
            # and must not cut a word mid-token before "..."
            loc_rendered = next((v for k, v in summary.items() if "محل" in k), "")
            self.assertTrue(loc_rendered.endswith("..."))
            prefix = loc_rendered[:-3].rstrip()
            self.assertTrue(long_location.startswith(prefix))
            # Next char in long_location after prefix must be whitespace or punctuation
            if len(prefix) < len(long_location):
                self.assertIn(long_location[len(prefix)], (" ", "\u200c", "،", ","))


if __name__ == "__main__":
    unittest.main()
