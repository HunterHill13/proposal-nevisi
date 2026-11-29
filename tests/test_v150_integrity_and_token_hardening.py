#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v150_integrity_and_token_hardening.py - Mandatory Anti-Hallucination & Token-Budget Regression Suite (Ticket 04)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(TESTS_DIR)
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from build_evidence_cards import MAX_LLM_FILE_BYTES, assert_llm_input_safe
from citation_tracker import CitationTracker
from core_policies import SECTION_SPECS
from deterministic_proposal_gate import run_deterministic_gate
from epistemic_rigor_auditor import EpistemicRigorAuditor
from generate_compliant_proposal import ProposalGenerator
from iterative_remediation_engine import IterativeRemediationEngine
from mock_grant_review_panel import MockGrantReviewPanel
from relevance_screener import extract_scoped_quantitative_findings, filter_relevant_papers
from run_research_pipeline import MasterResearchPipeline


def _build_minimal_28_sections(sec22_text: str = "حجم نمونه $N = 64$ نفر محاسبه شد.", sec27_text: str = "اجرای گام‌به‌گام پژوهش.") -> dict:
    secs = {}
    for sid, spec in SECTION_SPECS.items():
        if sid == 1:
            secs[sid] = "بررسی هم‌افزایی دارویی در مدل آزمایشگاهی"
        elif sid == 22:
            secs[sid] = sec22_text
        elif sid == 27:
            secs[sid] = sec27_text
        elif sid == 28:
            secs[sid] = "[1] Smith J, Doe A. Sample trial in breast cancer. *J Med*. 2024;10(1):1-5. PMID: 39749050"
        elif sid in (2, 3, 4):
            secs[sid] = "بررسی پیشینه نشان داد که مداخله اثرگذار است [1]."
        else:
            secs[sid] = f"متن استاندارد بخش {sid} ({spec.fa_title}) مطابق شیوه‌نامه."
    return secs


class TestV150IntegrityAndTokenHardening(unittest.TestCase):
    def test_01_no_fabricated_contradictions_in_dossier(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            spec_path = os.path.join(tmpdir, "SPEC.json")
            spec_data = {
                "studies": [
                    {
                        "pmid": "11111111",
                        "doi": "10.1000/alz.2024",
                        "title": "Donepezil in Alzheimer disease mouse model",
                        "authors": ["Smith J", "Lee K"],
                        "year": 2024,
                        "journal": "Brain Res",
                        "abstract": "Donepezil improved spatial memory in APP/PS1 mice without toxicity.",
                    },
                    {
                        "pmid": "22222222",
                        "doi": "10.1000/htn.2024",
                        "title": "Hypertension cohort management in primary care",
                        "authors": ["Doe A", "Kim R"],
                        "year": 2024,
                        "journal": "Hypertension",
                        "abstract": "Lifestyle intervention lowered systolic blood pressure in adults.",
                    },
                ]
            }
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, ensure_ascii=False)

            pipe = MasterResearchPipeline(
                topic="بررسی تاثیر Donepezil در بیماری Alzheimer",
                keywords=["Donepezil", "Alzheimer Disease"],
                study_family="in_vivo",
                output_dir=tmpdir,
                spec_path=spec_path,
                mode="offline",
            )
            dossier = pipe.execute_inner_loop()
            joined = json.dumps(dossier.contradictory_evidence, ensure_ascii=False)
            self.assertNotIn("عدم تحمل گوارشی", joined)
            self.assertNotIn("مهار تومور", joined)
            self.assertEqual(
                dossier.contradiction_status,
                "NO_RELEVANT_CONTRADICTING_EVIDENCE_IDENTIFIED_WITHIN_SEARCH_BOUNDARY",
            )
            auditor = EpistemicRigorAuditor(fail_closed=True)
            rep = auditor.audit_dossier(dossier.to_dict())
            self.assertTrue(rep["dimensions"]["dimension_5_contradiction_resolution"]["passed"])

    def test_02_spec_studies_never_blindly_marked_verified_online(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            spec_path = os.path.join(tmpdir, "SPEC.json")
            spec_data = {
                "studies": [
                    {
                        "pmid": "99999999",
                        "doi": "10.9999/fake.2026",
                        "title": "Fabricated Metformin Breast Neoplasms Trial",
                        "authors": ["Fake A"],
                        "year": 2026,
                        "journal": "Fake J",
                        "abstract": "Metformin treated Breast Neoplasms in vitro.",
                    },
                    {
                        "pmid": "39749050",
                        "doi": "10.7759/cureus.75047",
                        "title": "Metformin and Resveratrol in Breast Neoplasms",
                        "authors": ["Sarkar E"],
                        "year": 2024,
                        "journal": "Cureus",
                        "abstract": "Metformin and Resveratrol inhibited Breast Neoplasms cell proliferation.",
                    },
                ]
            }
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, ensure_ascii=False)

            pipe = MasterResearchPipeline(
                topic="بررسی اثر Metformin در Breast Neoplasms",
                keywords=["Metformin", "Breast Neoplasms"],
                study_family="in_vitro",
                output_dir=tmpdir,
                spec_path=spec_path,
                mode="auto",
                min_refs=1,
            )

            def fake_verify(studies, mode="auto", min_required=1, fail_closed=False):
                kept = [s for s in studies if str(s.get("pmid")) == "39749050"]
                for k in kept:
                    k["is_verified"] = True
                    k["verified"] = True
                return {"verified_studies": kept, "dropped_studies": [s for s in studies if str(s.get("pmid")) != "39749050"]}

            with patch.object(pipe.adapter, "query_pubmed", return_value={"records": []}), \
                 patch.object(pipe.adapter, "query_europe_pmc", return_value={"records": []}), \
                 patch.object(pipe.adapter, "count_pubmed_hits", return_value={"hit_count": 0}), \
                 patch.object(pipe.adapter, "count_europe_pmc_hits", return_value={"hit_count": 0}), \
                 patch("scientific_search_adapter.LiveReferenceVerificationGate.auto_drop_unverified", side_effect=fake_verify), \
                 patch.object(pipe.fulltext_engine, "retrieve_and_ground_study", return_value={"has_full_text": True, "grounding_passages": ["Metformin inhibited Breast Neoplasms."]}):
                dossier = pipe.execute_inner_loop()

            pmids = {str(ev.get("pmid")) for ev in dossier.literature_evidence}
            self.assertNotIn("99999999", pmids)
            with open(os.path.join(tmpdir, "EVIDENCE_CARDS.json"), "r", encoding="utf-8") as f:
                cards_txt = f.read()
            self.assertNotIn("99999999", cards_txt)

    def test_03_no_dummy_fallback_ids_or_passages(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            spec_path = os.path.join(tmpdir, "SPEC.json")
            spec_data = {
                "studies": [
                    {
                        "title": "Metformin in Breast Neoplasms without IDs or text",
                    },
                    {
                        "pmid": "39749050",
                        "doi": "10.7759/cureus.75047",
                        "title": "Valid Metformin Breast Neoplasms Study",
                        "authors": ["Sarkar E"],
                        "year": 2024,
                        "journal": "Cureus",
                        "abstract": "Metformin inhibited Breast Neoplasms cell growth significantly.",
                    },
                ]
            }
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, ensure_ascii=False)

            pipe = MasterResearchPipeline(
                topic="بررسی اثر Metformin در Breast Neoplasms",
                keywords=["Metformin", "Breast Neoplasms"],
                study_family="in_vitro",
                output_dir=tmpdir,
                spec_path=spec_path,
                mode="offline",
            )
            dossier = pipe.execute_inner_loop()
            d_json = json.dumps(dossier.to_dict(), ensure_ascii=False)
            self.assertNotIn("00000000", d_json)
            self.assertNotIn("10.1000/fixture", d_json)
            self.assertNotIn("Author A", d_json)
            self.assertNotIn("Verified biological efficacy confirmed.", d_json)

    def test_04_narrative_review_zero_hard04_leakage(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            spec_path = os.path.join(tmpdir, "SPEC.json")
            spec_data = {
                "studies": [
                    {
                        "pmid": "39000001",
                        "doi": "10.1000/mrna.2024",
                        "title": "Safety of mRNA vaccines in older adults: a clinical review",
                        "authors": ["Brown A", "Green B"],
                        "year": 2024,
                        "journal": "Vaccine",
                        "abstract": "mRNA vaccines showed acceptable reactogenicity and safety in older adults.",
                    }
                ]
            }
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, ensure_ascii=False)

            pipe = MasterResearchPipeline(
                topic="مرور روایتی بر ایمنی واکسن‌های mRNA در سالمندان",
                keywords=["mRNA Vaccines", "Aged", "Safety"],
                study_family="narrative_review",
                output_dir=tmpdir,
                spec_path=spec_path,
                mode="offline",
            )
            res = pipe.run()
            with open(res["md_path"], "r", encoding="utf-8") as f:
                md_txt = f.read()
            with open(os.path.join(tmpdir, "PROPOSAL_RESEARCH_DOSSIER.json"), "r", encoding="utf-8") as f:
                dos_txt = f.read()
            combined = md_txt + "\n" + dos_txt
            for forbidden in ("MTT", "IC50", "Annexin", "ATCC", "Cell-Free Blank", "Chou-Talalay", "E = 19", "رده سلولی", "آپوپتوز"):
                self.assertNotIn(forbidden, combined, msg=f"HARD-04 leakage found: {forbidden}")

    def test_05_biostats_ssot_parity_across_dossier_sec22_sec27(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            spec_path = os.path.join(tmpdir, "SPEC.json")
            spec_data = {
                "statistical_parameters": {
                    "effect_size_d": 0.65,
                    "alpha": 0.05,
                    "power": 0.80,
                    "dropout_rate": 0.10,
                },
                "studies": [
                    {
                        "pmid": "39000002",
                        "doi": "10.1000/rct.2024",
                        "title": "Metformin randomized clinical trial in diabetes",
                        "authors": ["Ali M", "Rezaei S"],
                        "year": 2024,
                        "journal": "Diabetes Care",
                        "abstract": "Metformin improved glycemic outcomes in randomized trial.",
                    }
                ],
            }
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump(spec_data, f, ensure_ascii=False)

            pipe = MasterResearchPipeline(
                topic="کارآزمایی بالینی Metformin در بیماران دیابتی",
                keywords=["Metformin", "Diabetes Mellitus"],
                study_family="clinical_rct",
                output_dir=tmpdir,
                spec_path=spec_path,
                mode="offline",
            )
            res = pipe.run()
            with open(res["biostats_report_path"], "r", encoding="utf-8") as f:
                bio = json.load(f)
            expected_n = bio["computed_values"]["total_n"]
            self.assertIsNotNone(expected_n)
            self.assertNotEqual(expected_n, 128)

            with open(os.path.join(tmpdir, "PROPOSAL_RESEARCH_DOSSIER.json"), "r", encoding="utf-8") as f:
                dos = json.load(f)
            self.assertEqual(dos["methodological_invariants"]["target_n"], expected_n)

            with open(res["md_path"], "r", encoding="utf-8") as f:
                md_txt = f.read()
            self.assertIn(str(expected_n), md_txt)

            # Missing statistical_parameters -> SAMPLE_SIZE_REQUIRES_INPUT + Blocker in gate
            bad_secs = _build_minimal_28_sections(
                sec22_text="SAMPLE_SIZE_REQUIRES_INPUT: پارامترهای آماری وارد نشده است.",
                sec27_text="SAMPLE_SIZE_REQUIRES_INPUT",
            )
            gate_rep = run_deterministic_gate(bad_secs, proposal_spec={"study_family": "clinical_rct"})
            codes = {d["code"] for d in gate_rep["defects"] if d["sev"] == "Blocker"}
            self.assertIn("UNRESOLVED_PLACEHOLDER", codes)

    def test_06_zero_fallback_citation_1_drift_and_vancouver_reindex(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            studies = [
                {
                    "citation_number": 1,
                    "pmid": "10000001",
                    "doi": "10.1000/s1",
                    "title": "First Direct Intervention Study In Breast Cancer",
                    "authors": ["A1", "A2", "A3", "A4", "A5", "A6", "A7"],
                    "year": 2024,
                    "journal": "J Oncol",
                    "evidence_role": "DIRECT_INTERVENTION",
                    "abstract": "Direct intervention effect.",
                    "passages": ["Direct intervention effect."],
                    "verified": True,
                    "is_full_text": True,
                },
                {
                    "citation_number": 2,
                    "pmid": "10000002",
                    "doi": "10.1000/s2",
                    "title": "Second Mechanistic Pathway Study",
                    "authors": ["B1", "B2"],
                    "year": 2024,
                    "journal": "Cell Signal",
                    "evidence_role": "MECHANISTIC",
                    "abstract": "Mechanistic pathway.",
                    "passages": ["Mechanistic pathway."],
                    "verified": True,
                    "is_full_text": True,
                },
                {
                    "citation_number": 3,
                    "pmid": "10000003",
                    "doi": "10.1000/s3",
                    "title": "Third Epidemiological Burden Study",
                    "authors": ["C1", "C2"],
                    "year": 2024,
                    "journal": "Epidemiol",
                    "evidence_role": "EPIDEMIOLOGICAL_BURDEN",
                    "abstract": "Epidemiological burden.",
                    "passages": ["Epidemiological burden."],
                    "verified": True,
                    "is_full_text": True,
                },
            ]
            # Notice: no safety study exists; verify [1] is NOT falsely attached to safety text, and out-of-order [3], [1], [2] reindexes to [1], [2], [3]
            secs = _build_minimal_28_sections()
            secs[2] = "مورد سوم [3] و سپس مورد اول [1] و مورد دوم [2]."
            secs[28] = "\n".join([
                ProposalGenerator._format_vancouver_ref(1, studies[0]),
                ProposalGenerator._format_vancouver_ref(2, studies[1]),
                ProposalGenerator._format_vancouver_ref(3, studies[2]),
            ])
            raw_md = "\n\n".join(f"## {k}. {SECTION_SPECS[k].fa_title}\n{secs[k]}" for k in sorted(secs.keys()))
            tracker = CitationTracker()
            for s in studies:
                tracker.register_reference(str(s["citation_number"]), s)
            body_part = raw_md.split("## ۲۸.")[0]
            reidx = tracker.reindex_document(body_part, bibliography=tracker._registered_references)
            self.assertIn("مورد سوم [1] و سپس مورد اول [2] و مورد دوم [3].", reidx.rewritten_text)
            self.assertEqual(reidx.reordered_bibliography[0]["pmid"], "10000003")
            self.assertEqual(reidx.reordered_bibliography[1]["pmid"], "10000001")
            formatted_7auth = ProposalGenerator._format_vancouver_ref(2, studies[0])
            self.assertIn("A1, A2, A3, A4, A5, A6, et al.", formatted_7auth)

    def test_07_retracted_papers_and_reagent_doses_blocked(self):
        papers = [
            {
                "pmid": "33378324",
                "title": "Retracted: Naturally Occurring Compounds in Cancer Therapy",
                "abstract": "Metformin in breast cancer.",
            },
            {
                "pmid": "39000005",
                "title": "Metformin inhibits breast cancer cells",
                "abstract": "Metformin reduced viability of breast cancer cells.",
            },
        ]
        kept = filter_relevant_papers(papers, intervention_terms=["Metformin"], disease_or_model_terms=["breast cancer"])
        self.assertEqual([p["pmid"] for p in kept], ["39000005"])

        methods_text = (
            "Materials and Methods\n"
            "Cells were treated with 400 nM primer, 100 ug/ml streptomycin, 300 nM DAPI, and 5 mg/ml MTT."
        )
        findings = extract_scoped_quantitative_findings(methods_text)
        self.assertEqual(findings, [])

    def test_08_context_slicer_token_bounds_and_section_isolation(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            secs = {str(k): v for k, v in _build_minimal_28_sections().items()}
            secs_path = os.path.join(tmpdir, "proposal_sections.json")
            spec_path = os.path.join(tmpdir, "PROPOSAL_SPEC.json")
            bio_path = os.path.join(tmpdir, "BIOSTATS_REPORT.json")
            cards_path = os.path.join(tmpdir, "EVIDENCE_CARDS.json")

            with open(secs_path, "w", encoding="utf-8") as f:
                json.dump(secs, f, ensure_ascii=False)
            with open(spec_path, "w", encoding="utf-8") as f:
                json.dump({"topic": "Test", "study_family": "clinical_rct", "studies": [{"pmid": "1"}]}, f)
            with open(bio_path, "w", encoding="utf-8") as f:
                json.dump({"computed_values": {"total_n": 64}}, f)
            with open(cards_path, "w", encoding="utf-8") as f:
                json.dump({"schema_version": "2.0", "token_estimate": 50, "cards": []}, f)

            proc = subprocess.run(
                [
                    sys.executable,
                    os.path.join(SCRIPTS_DIR, "context_slicer.py"),
                    "--sections-json", secs_path,
                    "--spec-file", spec_path,
                    "--biostats", bio_path,
                    "--evidence-cards", cards_path,
                    "--output-dir", tmpdir,
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)

            with open(os.path.join(tmpdir, "CRITIC_SLICE_METHODOLOGY.json"), "r", encoding="utf-8") as f:
                meth_slice = json.load(f)
            self.assertNotIn("3", meth_slice["sections"])
            self.assertNotIn("28", meth_slice["sections"])
            self.assertNotIn("studies", meth_slice["compact_spec"])

            with open(os.path.join(tmpdir, "CRITIC_SLICE_EVIDENCE.json"), "r", encoding="utf-8") as f:
                ev_slice = json.load(f)
            self.assertEqual(sorted(ev_slice["sections"].keys()), ["2", "28", "3", "4"])
            self.assertLessEqual(ev_slice["token_estimate"], 6000)

            for forbidden_name in ("EVIDENCE_LEDGER.json", "SOURCE_REGISTRY.json", "PROPOSAL_RESEARCH_DOSSIER.json"):
                with self.assertRaises(PermissionError):
                    assert_llm_input_safe(os.path.join(tmpdir, forbidden_name))

    def test_09_all_phase45_cli_entrypoints_work_zero_tokens(self):
        cli_scripts = [
            "mesh_query_expander.py",
            "relevance_screener.py",
            "build_evidence_cards.py",
            "deterministic_proposal_gate.py",
            "sro_aggregator.py",
            "context_slicer.py",
            "section_patcher.py",
            "token_tracker.py",
        ]
        for script_name in cli_scripts:
            proc = subprocess.run(
                [sys.executable, os.path.join(SCRIPTS_DIR, script_name), "--help"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=f"{script_name} --help failed: {proc.stderr}")

        with tempfile.TemporaryDirectory() as tmpdir:
            rep_path = os.path.join(tmpdir, "RUN_TOKEN_REPORT.json")
            proc = subprocess.run(
                [
                    sys.executable,
                    os.path.join(SCRIPTS_DIR, "token_tracker.py"),
                    "--report", rep_path,
                    "--record-stage", "stage2_drafting",
                    "--model-tier", "tier_reasoning_strong",
                    "--in", "1500",
                    "--cached", "500",
                    "--out", "800",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            with open(rep_path, "r", encoding="utf-8") as f:
                tok_rep = json.load(f)
            self.assertEqual(tok_rep["total_tokens"], 2300)
            self.assertTrue(tok_rep["within_budget"])

    def test_10_default_pipeline_respects_max_revision_rounds_2_and_lean_mode(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipe = MasterResearchPipeline(topic="Test Topic", output_dir=tmpdir, mode="offline")
            self.assertEqual(pipe.max_iterations, 2)
        self.assertEqual(IterativeRemediationEngine.DEFAULT_MAX_ITERATIONS, 2)

        secs = _build_minimal_28_sections()
        panel_res = MockGrantReviewPanel.conduct_panel_review(secs, {})
        self.assertIsNone(panel_res.egm_study_section)
        self.assertLessEqual(MAX_LLM_FILE_BYTES, 50_000)


if __name__ == "__main__":
    unittest.main()
