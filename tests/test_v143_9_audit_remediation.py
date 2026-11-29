#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_v143_9_audit_remediation.py - Regression Suite for Proposal-Nevisi v14.3.9 (P0, P1, P2 Closure)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(TESTS_DIR)
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from core_policies import SECTION_SPECS
from deterministic_proposal_gate import run_deterministic_gate
from docx_builder import DocxBuilder
from mesh_query_expander import MeSHQueryExpander
from proposal_research_dossier import ProposalResearchDossier
from relevance_screener import extract_scoped_quantitative_findings
from run_research_pipeline import MasterResearchPipeline
from schema_validator import SchemaValidator
from verify_biostatistics import SampleSizeCalculator


def _minimal_sections() -> dict:
    secs = {}
    for sid, spec in SECTION_SPECS.items():
        if sid == 1:
            secs[sid] = "بررسی اثر مداخله در مدل هدف"
        elif sid == 22:
            secs[sid] = "حجم نمونه $N = 64$ نفر محاسبه شد."
        elif sid == 28:
            secs[sid] = "[1] Smith J, Doe A. Sample trial in breast cancer. *J Med*. 2024;10(1):1-5. PMID: 39749050"
        elif sid in (2, 3, 4):
            secs[sid] = "بررسی پیشینه نشان داد که مداخله اثرگذار است [1]."
        else:
            secs[sid] = f"متن استاندارد بخش {sid} ({spec.fa_title}) مطابق شیوه‌نامه."
    return secs


class TestV1439AuditRemediation(unittest.TestCase):
    def test_p0_1_persian_keywords_extract_mesh(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            pipe = MasterResearchPipeline(
                topic="بررسی اثر درمانی",
                keywords=["سرطان پستان", "آپوپتوز"],
                mode="offline",
                output_dir=tmpdir,
            )
            kw = pipe.extract_keywords()
            self.assertIn("Breast Neoplasms", kw["terms"])
            self.assertIn("Apoptosis", kw["terms"])

    def test_p0_2_intra_sentence_phrase_echo_detected(self):
        secs = _minimal_sections()
        secs[2] = "مطالعه حاضر نشان داد که در شرایط آزمایشگاهی استاندارد و در شرایط آزمایشگاهی استاندارد نتایج تکرارپذیر است [1]."
        rep = run_deterministic_gate(secs)
        codes = {d["code"] for d in rep["defects"]}
        self.assertIn("INTRA_SENTENCE_PHRASE_ECHO", codes)

    def test_p0_3_active_three_agent_manifests_exist(self):
        agents_dir = os.path.join(SKILL_DIR, "agents")
        for fname in ("professor-namoosi.md", "scientific-methodology-critic.md", "claim-evidence-entailment-auditor.md"):
            fpath = os.path.join(agents_dir, fname)
            self.assertTrue(os.path.exists(fpath), f"Missing active agent manifest: {fname}")

    def test_p0_4_docx_inspector_hard07_and_issues_enforced(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            secs = _minimal_sections()
            secs[2] = "این متن دارای **بولد رهاشده** و عبارت تایید شده توسط کمیته اخلاق است [1]."
            md_path = os.path.join(tmpdir, "proposal.md")
            docx_path = os.path.join(tmpdir, "proposal.docx")
            with open(md_path, "w", encoding="utf-8") as f:
                f.write("\n\n".join(f"## {k}. {SECTION_SPECS[k].fa_title}\n{secs[k]}" for k in sorted(secs.keys())))
            DocxBuilder.build_docx_from_markdown(md_path, docx_path)
            from docx import Document
            doc = Document(docx_path)
            doc.add_paragraph("این متن دارای **بولد رهاشده** و عبارت تایید شده توسط کمیته اخلاق است.")
            doc.save(docx_path)
            insp = DocxBuilder.inspect_docx_file(docx_path)
            self.assertFalse(insp["hard_07_pass"])
            self.assertFalse(insp["verified"])
            self.assertGreater(len(insp["issues"]), 0)

    def test_p0_5_deterministic_gate_matches_audit_report_schema(self):
        secs = _minimal_sections()
        rep = run_deterministic_gate(secs)
        schema = SchemaValidator.load_schema("AUDIT_REPORT_SCHEMA.json")
        self.assertEqual(SchemaValidator.validate(rep, schema), [])

    def test_p1_1_sro_aggregator_cli_emits_stop_reason(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            gate_path = os.path.join(tmpdir, "GATE.json")
            c1_path = os.path.join(tmpdir, "C1.json")
            out_path = os.path.join(tmpdir, "PLAN.json")
            with open(gate_path, "w", encoding="utf-8") as f:
                json.dump({"passed": True, "blocker_count": 0, "defects": []}, f)
            with open(c1_path, "w", encoding="utf-8") as f:
                json.dump({"critic": "scientific_methodology_critic", "score": 1.5, "defects": []}, f)
            proc = subprocess.run(
                [
                    sys.executable,
                    os.path.join(SCRIPTS_DIR, "sro_aggregator.py"),
                    "--critics", c1_path,
                    "--gate", gate_path,
                    "--round", "1",
                    "--output", out_path,
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            stdout_json = json.loads(proc.stdout.strip())
            self.assertIn("stop_reason", stdout_json)
            self.assertNotIn("verdict", stdout_json)

    def test_p1_2_mesh_query_expander_records_dropped_warnings(self):
        many_tokens = [f"Compound{i}" for i in range(1, 14)]
        _ = MeSHQueryExpander.build_tier1_precision_mesh_query("Cancer therapy", custom_agents=many_tokens)
        self.assertTrue(
            any(w.startswith("DROPPED_QUERY_TERMS:") for w in MeSHQueryExpander.last_query_warnings),
            msg=f"Expected DROPPED_QUERY_TERMS warning, got {MeSHQueryExpander.last_query_warnings}",
        )

    def test_p1_3_biostatistics_edge_cases(self):
        surv_no_drop = SampleSizeCalculator.compute(
            "clinical_rct",
            {"sub_formula": "survival_logrank", "hr": 0.65, "event_rate": 0.50, "dropout": 0.0},
        )
        surv_drop = SampleSizeCalculator.compute(
            "clinical_rct",
            {"sub_formula": "survival_logrank", "hr": 0.65, "event_rate": 0.50, "dropout": 0.20},
        )
        self.assertGreater(surv_drop.total_n, surv_no_drop.total_n)

        pair_drop = SampleSizeCalculator.compute(
            "clinical_rct",
            {"sub_formula": "paired_crossover", "sigma_d": 5.0, "delta": 2.0, "dropout": 0.20},
        )
        pair_no_drop = SampleSizeCalculator.compute(
            "clinical_rct",
            {"sub_formula": "paired_crossover", "sigma_d": 5.0, "delta": 2.0, "dropout": 0.0},
        )
        self.assertGreater(pair_drop.total_n, pair_no_drop.total_n)

        with self.assertRaises(ValueError):
            SampleSizeCalculator.compute(
                "clinical_rct",
                {"sub_formula": "paired_crossover", "sigma_d": 0.0, "delta": 2.0},
            )
        with self.assertRaises(ValueError):
            SampleSizeCalculator.compute("clinical_rct", {"effect_size": 0.0})

    def test_p1_4_relevance_screener_quant_regex_hardened(self):
        txt = (
            "Results\n"
            "The factor = 2 and tumor = 10 were excluded, while IC50 = 12.5 uM, "
            "AOR = 2.45, AUC = 0.88, and CI = 0.62 were observed."
        )
        findings = extract_scoped_quantitative_findings(txt)
        metrics = [f["metric"] for f in findings]
        values = [f["value"] for f in findings]
        self.assertIn("IC50", metrics)
        self.assertIn("AOR", metrics)
        self.assertIn("AUC", metrics)
        self.assertIn("CI", metrics)
        self.assertEqual(metrics.count("IC50"), 1)
        self.assertFalse(any(v in ("2", "10", "or = 2", "or = 10") for v in values))

    def test_p1_5_outer_loop_preserves_existing_token_report_events(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tok_path = os.path.join(tmpdir, "RUN_TOKEN_REPORT.json")
            with open(tok_path, "w", encoding="utf-8") as f:
                json.dump({
                    "budget_ceiling_tokens": 120000,
                    "events": [{"stage": "stage2_drafting", "model_tier": "tier_reasoning_strong", "input_tokens": 1200, "cached_tokens": 200, "output_tokens": 400}],
                }, f)
            pipe = MasterResearchPipeline(
                topic="کارآزمایی بالینی Metformin در بیماران دیابتی",
                keywords=["Metformin", "Diabetes Mellitus"],
                study_family="clinical_rct",
                output_dir=tmpdir,
                mode="offline",
            )
            dossier = ProposalResearchDossier(topic=pipe.topic, domain="clinical")
            dossier.set_hypotheses("H0: تفاوت معنی‌داری وجود ندارد.", "H1: مداخله موجب بهبود معنی‌دار می‌شود.", "منطق علمی")
            dossier.set_methodological_invariants("clinical_rct", "HbA1c", "SAMPLE_SIZE_REQUIRES_INPUT", target_n=None, statistical_test="ANCOVA")
            dossier.add_biological_entity("Patients", "Human Clinical Trial Cohort", "CONSORT", "Eligible", "Hospital")
            dossier.add_evidence_paper(
                pmid="39000002", doi="10.1000/rct.2024", title="Metformin RCT",
                authors=["Ali M"], year=2024, is_full_text=True, verified=True,
                passages=["Metformin improved HbA1c."], grade="High",
            )
            dossier.add_limitation("Loss to follow-up limitation.")
            dossier.add_limitation("Short follow-up duration limitation.")
            dossier.set_negative_search_strategy("SEARCH_BOUNDARY_OFFLINE_UNVERIFIED")
            pipe.execute_outer_loop(dossier)
            with open(tok_path, "r", encoding="utf-8") as f:
                rep = json.load(f)
            stages = [e["stage"] for e in rep["events"]]
            self.assertIn("stage2_drafting", stages)
            self.assertIn("outer_loop_deterministic_python", stages)
            self.assertEqual(rep["total_input_tokens"], 1200)

    def test_p2_1_version_and_docs_consistency(self):
        with open(os.path.join(SKILL_DIR, "VERSION"), "r", encoding="utf-8") as f:
            ver = f.read().strip()
        self.assertEqual(ver, "14.3.9")
        with open(os.path.join(SKILL_DIR, "project_metadata.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
        self.assertEqual(meta["engine_version"], "14.3.9")
        with open(os.path.join(SKILL_DIR, "SKILL.md"), "r", encoding="utf-8") as f:
            skill_txt = f.read()
        self.assertIn("14.3.9", skill_txt)
        for doc_rel in ("README.md", os.path.join("docs", "STANDARDS_REFERENCE.md"), os.path.join("resources", "rubrics", "professor-namoosi-rubric.md")):
            with open(os.path.join(SKILL_DIR, doc_rel), "r", encoding="utf-8") as f:
                txt = f.read()
            self.assertNotIn("7-subagent", txt, msg=f"Stale 7-subagent in {doc_rel}")
            self.assertNotIn("professor-namoosi-auditor", txt, msg=f"Stale professor-namoosi-auditor in {doc_rel}")


if __name__ == "__main__":
    unittest.main()
