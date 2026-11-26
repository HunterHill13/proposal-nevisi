"""Regression tests for proposal-nevisi v14.3.5 post-edit citation & logic hygiene.

Covers all 3 axes of Section 2.6:
1. Boolean >3 AND block cap (EXCESS_AND_BLOCKS_OVER_CONSTRAINED) & Section 11 <-> Section 13 query coverage.
2. Post-edit uncited empirical claim guard (detect_uncited_factual_claims).
3. Vancouver 6-author format guard (audit_vancouver_6_author_format — banning 1-author et al.).
"""

import os
import sys
import unittest

SCRIPTS_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "scripts")
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from citation_tracker import (
    audit_vancouver_6_author_format,
    detect_uncited_factual_claims,
)
from mesh_query_expander import MeSHQueryExpander
from proposal_readiness_gate import ProposalReadinessGate


class TestV1435PostEditHygiene(unittest.TestCase):
    def test_01_excess_and_blocks_and_sec11_to_sec13_coverage(self):
        over_constrained = (
            '("Neoplasms"[tiab]) AND ("Immunotherapy"[tiab]) AND '
            '("Nanoparticles"[tiab]) AND ("UTR"[tiab])'
        )
        res = MeSHQueryExpander.validate_cross_database_portability(over_constrained)
        self.assertFalse(res["is_portable"])
        self.assertTrue(any("EXCESS_AND_BLOCKS_OVER_CONSTRAINED" in iss for iss in res["issues"]))

        sec11 = (
            "| نام متغیر | نقش | ماهیت داده‌ها | شاخص |\n"
            "|---|---|---|---|\n"
            "| تولید صنعتی (GMP) | پیامد | کیفی | گزارش موانع GMP |\n"
        )
        cov_bad = MeSHQueryExpander.audit_sec11_to_sec13_query_coverage(
            sec11, '("Neoplasms"[tiab]) AND ("Immunotherapy"[tiab])'
        )
        self.assertFalse(cov_bad["is_covered"])
        self.assertIn("gmp", cov_bad["uncovered_tokens"])

        cov_ok = MeSHQueryExpander.audit_sec11_to_sec13_query_coverage(
            sec11, '("Neoplasms"[tiab]) AND ("GMP"[tiab] OR "manufacturing"[tiab])'
        )
        self.assertTrue(cov_ok["is_covered"])

    def test_02_post_edit_uncited_factual_claims_guard(self):
        uncited_md = (
            "## 2. بیان مسئله\n"
            "در کارآزمایی‌های جدید، ایمنی مخاطی با افزایش 45% آنتی‌بادی نشان داده شد.\n"
        )
        res_bad = detect_uncited_factual_claims(uncited_md)
        self.assertTrue(res_bad["has_uncited_claims"])
        self.assertEqual(res_bad["uncited_count"], 1)

        cited_md = (
            "## 2. بیان مسئله\n"
            "در کارآزمایی‌های جدید، ایمنی مخاطی با افزایش 45% آنتی‌بادی نشان داده شد [1].\n"
        )
        self.assertFalse(detect_uncited_factual_claims(cited_md)["has_uncited_claims"])

    def test_03_vancouver_6_author_format_guard(self):
        bad_bib = (
            "## 28. فهرست منابع\n"
            "1. Hsu CY, et al. Novel delivery system. J Med. 2023;12:1-10.\n"
        )
        res_bad = audit_vancouver_6_author_format(bad_bib)
        self.assertFalse(res_bad["is_compliant"])
        self.assertEqual(res_bad["violations"][0]["authors_before_et_al"], 1)

        good_bib = (
            "## 28. فهرست منابع\n"
            "1. Hsu CY, Lee A, Kim B, Chen C, Patel D, Wang E, et al. Novel delivery system. J Med. 2023;12:1-10.\n"
        )
        self.assertTrue(audit_vancouver_6_author_format(good_bib)["is_compliant"])

        gate_res = ProposalReadinessGate.check_all(
            proposal_context={"proposal_text": bad_bib},
            mode="quick",
        )
        self.assertFalse(gate_res.can_proceed)
        self.assertIn("vancouver_6_author_check", gate_res.failed_modules)


if __name__ == "__main__":
    unittest.main()
