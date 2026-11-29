#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_remediation_suite.py - 14 Mandatory Regression Tests for Master Remediation Plan
Proposal-Nevisi Engine (Phase 6)
"""

import ast
import json
import os
import re
import sys
import tempfile
import unittest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.abspath(os.path.join(TESTS_DIR, ".."))
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
SCHEMAS_DIR = os.path.join(SKILL_DIR, "schemas")
REFS_DIR = os.path.join(SKILL_DIR, "references")
AGENTS_DIR = os.path.join(SKILL_DIR, "agents")

if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)


class TestRemediationSuite(unittest.TestCase):
    """All 14 mandatory regression tests from Master Remediation Plan Section 6.2."""

    def test_mead_equation_df_exact(self):
        from verify_biostatistics import compute_mead_error_df

        res1 = compute_mead_error_df(total_units=30, num_treatments=10, block_df=2)
        self.assertEqual(res1["error_df"], 18)
        self.assertIn("= 18", res1["formula"])

        res2 = compute_mead_error_df(total_units=24, num_treatments=4, block_df=1)
        self.assertEqual(res2["error_df"], 19)
        self.assertIn("= 19", res2["formula"])

    def test_anova_power_real_not_fake_85(self):
        from verify_biostatistics import compute_anova_power_and_n

        res = compute_anova_power_and_n(num_groups=10, effect_size_f=0.40, alpha=0.05, n_total=30)
        self.assertEqual(res["status"], "COMPUTED")
        self.assertGreaterEqual(res["achieved_power"], 0.19)
        self.assertLessEqual(res["achieved_power"], 0.24)
        self.assertNotAlmostEqual(res["achieved_power"], 0.852, places=2)

        missing = compute_anova_power_and_n(num_groups=10, effect_size_f=None)
        self.assertEqual(missing["status"], "SAMPLE_SIZE_REQUIRES_INPUT")

    def test_zero_hardcoded_stats_and_demographics(self):
        forbidden = [
            "85.2%", "n=642", "n=727", "N=128",
            "۱۸ الی ۶۵", "18 تا 65", "RPMI-1640 یا Ham's F-12K",
            "E = 30 - 2 - 9 = 19",
        ]
        for fname in ("methodology_research_subagent.py", "generate_compliant_proposal.py"):
            fpath = os.path.join(SCRIPTS_DIR, fname)
            with open(fpath, "r", encoding="utf-8") as f:
                content = f.read()
            for term in forbidden:
                self.assertNotIn(term, content, f"Forbidden hardcoded term '{term}' found in {fname}")

    def test_mechanism_verifier_fail_closed(self):
        from biological_mechanism_adversarial_verifier import BiologicalMechanismAdversarialVerifier

        r1 = BiologicalMechanismAdversarialVerifier.check("p53 promotes tumor growth")
        self.assertNotEqual(r1.status, "VERIFIED")

        r2 = BiologicalMechanismAdversarialVerifier.check("mTOR activates autophagy")
        self.assertNotEqual(r2.status, "VERIFIED")

        chain = BiologicalMechanismAdversarialVerifier.verify_mechanistic_chain(
            agent="Drug A",
            target="Target B",
            cellular_process="apoptosis",
            evidence_records=[{
                "pmid": "99999999",
                "title": "Evaluation of Drug A",
                "abstract": "Drug A did not inhibit Target B in tested cells.",
            }],
        )
        self.assertNotEqual(chain.chain_status, "ESTABLISHED")
        self.assertFalse(chain.is_fully_established)

    def test_concept_graph_negation_and_passive_voice(self):
        from biomedical_concept_graph import BiomedicalConceptGraph

        cg = BiomedicalConceptGraph(topic_context="Lupeol signaling")
        lupeol_id = cg.register_entity("INTERVENTION", "Lupeol")
        bcl2_id = cg.register_entity("GENE_TARGET", "Bcl-2")
        cg.ingest_paper_abstract(
            "P1", "Study 1",
            "Lupeol did not inhibit Bcl-2 expression in treated cells.",
            known_entities={"INTERVENTION": ["Lupeol"], "GENE_TARGET": ["Bcl-2"]},
        )
        inhibit_bcl2 = [
            r for r in cg.relationships
            if r["source"] == lupeol_id and r["target"] == bcl2_id and r["relation"] == "INHIBITS"
        ]
        self.assertEqual(inhibit_bcl2, [])

        cg2 = BiomedicalConceptGraph(topic_context="Lupeol signaling")
        lupeol2_id = cg2.register_entity("INTERVENTION", "Lupeol")
        nfkb_id = cg2.register_entity("GENE_TARGET", "NF-kB")
        cg2.ingest_paper_abstract(
            "P2", "Study 2",
            "NF-kB was inhibited by Lupeol in lung cells.",
            known_entities={"INTERVENTION": ["Lupeol"], "GENE_TARGET": ["NF-kB"]},
        )
        passive_edge = [
            r for r in cg2.relationships
            if r["source"] == lupeol2_id and r["target"] == nfkb_id and r["relation"] == "INHIBITS"
        ]
        self.assertEqual(len(passive_edge), 1)

    def test_citation_tracker_endpoint_no_oncology_bypass(self):
        from citation_tracker import CitationTracker

        ct = CitationTracker()
        ct._registered_references["1"] = {
            "title": "Apoptosis in cancer cells",
            "abstract": "Compound X induced apoptosis and reduced viability.",
        }
        audit = ct.audit_claim_binding(
            claim_text="Compound X lowers HbA1c",
            citation_id="1",
            target_endpoint="HbA1c",
        )
        self.assertFalse(audit.endpoint_match)

    def test_inter_section_drift_non_oncology_not_one(self):
        from mock_grant_review_panel import MockGrantReviewPanel

        res = MockGrantReviewPanel.evaluate_inter_section_drift({
            6: "بررسی شاخص‌های همودینامیک در بیماران نارسایی قلبی",
            11: "جدول متغیرها شامل کسر جهشی بطن چپ",
            13: "اکوکاردیوگرافی ترانس توراسیک",
            27: "انجام اکوکاردیوگرافی پایه",
        })
        self.assertIsNone(res["alignment_score"])
        self.assertEqual(res["status"], "AIM_EXTRACTION_EMPTY_REQUIRES_CHECK")

    def test_citation_graph_no_fabricated_metadata(self):
        from citation_graph_engine import CitationGraphEngine

        engine = CitationGraphEngine()
        nid = engine.add_work_node({"pmid": "12345678", "abstract": "Some text"})
        node = engine.nodes[nid]
        self.assertIsNone(node["year"])
        self.assertEqual(node["authors"], [])
        self.assertIsNone(node["journal"])
        self.assertFalse(node["citable"])
        self.assertFalse(node["metadata_complete"])

    def test_28_sections_ssot_sync(self):
        from core_policies import SECTION_SPECS, MANDATORY_28_SECTIONS, SECTION_CONTENT_EXPECTATIONS

        self.assertEqual(len(SECTION_SPECS), 28)
        self.assertEqual([x[0] for x in MANDATORY_28_SECTIONS], list(range(1, 29)))
        self.assertEqual(set(SECTION_CONTENT_EXPECTATIONS.keys()), set(range(1, 29)))
        self.assertIn("محل", MANDATORY_28_SECTIONS[15][1])  # Sec 16
        self.assertIn("ملاحظات اخلاقی", MANDATORY_28_SECTIONS[23][1])  # Sec 24

        with open(os.path.join(REFS_DIR, "proposal_template_structure.md"), "r", encoding="utf-8") as f:
            tmpl = f.read()
        self.assertIn("16. **محل انجام مطالعه**", tmpl)
        self.assertIn("24. **ملاحظات اخلاقی", tmpl)

    def test_narrative_review_end_to_end_support(self):
        from core_policies import STUDY_ARCHETYPE_REGISTRY, StudyArchetype
        from dynamic_protocol_designer import DynamicProtocolDesigner
        from methodology_research_subagent import MethodologyResearchSubagent
        from pre_emptive_risk_of_bias_mitigator import PreEmptiveRiskOfBiasMitigator

        self.assertIn("narrative_review", STUDY_ARCHETYPE_REGISTRY)
        self.assertEqual(StudyArchetype.NARRATIVE_REVIEW.value, "narrative_review")

        for schema_name in ("GENERIC_CONFIG_SCHEMA.json", "RESEARCH_PROBLEM_MODEL_SCHEMA.json"):
            with open(os.path.join(SCHEMAS_DIR, schema_name), "r", encoding="utf-8") as f:
                sdata = json.load(f)
            self.assertIn("NARRATIVE_REVIEW", json.dumps(sdata))

        timeline = DynamicProtocolDesigner.generate_timeline({"framework": "NARRATIVE_REVIEW"})
        self.assertGreaterEqual(len(timeline), 4)
        self.assertIn("SANRA", timeline[0]["phase_title"])

        proto = MethodologyResearchSubagent.derive_cohesive_protocol(
            topic="مرور روایتی بر درمان‌های نوین",
            context={"study_family": "narrative_review"},
        )
        self.assertEqual(proto.archetype, "NARRATIVE_REVIEW_SANRA")
        self.assertIn("SANRA", proto.formatted_sections_fa[22])

        rob = PreEmptiveRiskOfBiasMitigator.audit_proposal({22: "SANRA"}, context={"study_family": "narrative_review"})
        self.assertIn("SANRA", rob.executive_summary_fa)

    def test_mesh_expander_no_duplicate_keys_and_no_silent_drop(self):
        mesh_path = os.path.join(SCRIPTS_DIR, "mesh_query_expander.py")
        with open(mesh_path, "r", encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                keys = [k.value for k in node.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)]
                if "pancreatitis" in keys:
                    self.assertEqual(len(keys), len(set(keys)), "Duplicate dictionary keys found in MeSH lexicon!")

        from mesh_query_expander import MeSHQueryExpander
        q = MeSHQueryExpander.build_tier1_precision_mesh_query(
            "Test topic",
            custom_agents=["termalpha", "termbeta", "termgamma", "termdelta", "termepsilon", "termzeta"],
        )
        self.assertIn("termalpha", q)
        self.assertIn("termzeta", q)

    def test_evidence_cards_filter_and_token_cap(self):
        from relevance_screener import screen_paper_relevance, extract_scoped_quantitative_findings
        from build_evidence_cards import build_evidence_cards

        for pmid, title in [
            ("36930943", "Breastfeeding duration and mammographic density in women"),
            ("40089112", "Multivitamin supplementation and cognitive decline"),
            ("38700429", "Aspirin metabolites in healthy volunteers"),
        ]:
            res = screen_paper_relevance(
                {"pmid": pmid, "title": title, "abstract": title},
                intervention_terms=["lupeol", "ndv"],
                disease_or_model_terms=["lung cancer", "a549"],
            )
            self.assertNotEqual(res["tier"], "A")
            self.assertEqual(res["tier"], "EXCLUDE")

        methods_and_results = (
            "Materials and Methods\n"
            "Cells were cultured with 100 ug/ml streptomycin, 200 nM primer, 100 nM MitoTracker, and 5 mg/ml MTT.\n"
            "Results\n"
            "Compound X inhibited cell viability with IC50 of 42.5 uM (p < 0.01).\n"
        )
        findings = extract_scoped_quantitative_findings(methods_and_results)
        vals = " ".join(f["value"] + " " + f["verbatim_quote"] for f in findings)
        self.assertNotIn("streptomycin", vals.lower())
        self.assertNotIn("mitotracker", vals.lower())
        self.assertIn("42.5 uM", vals)

        papers = [
            {
                "pmid": str(10000000 + i),
                "year": 2024,
                "authors": ["Smith A", "Lee B"],
                "title": f"Study {i} on lupeol",
                "journal": "J Exp Med",
                "tier": "A" if i < 10 else "B",
                "metadata_complete": True,
                "citable": True,
                "abstract": "Lupeol inhibited growth with IC50 of 42.5 uM.",
            }
            for i in range(30)
        ]
        cards = build_evidence_cards(papers, max_cards=25, token_budget=6000)
        self.assertLessEqual(cards["token_estimate"], 6000)
        self.assertLessEqual(len(cards["cards"]), 25)

    def test_no_fulltext_dependency_bypass(self):
        auditor_path = os.path.join(AGENTS_DIR, "claim-evidence-entailment-auditor.md")
        with open(auditor_path, "r", encoding="utf-8") as f:
            content = f.read()
        self.assertNotIn("FULLTEXT_DEPENDENCY", content)
        self.assertIn("UNVERIFIED_QUANTITATIVE_CLAIM", content)

    def test_orchestrator_caps_and_sro_python(self):
        from sro_aggregator import MAX_REVISION_ROUNDS, aggregate_study_section
        from section_patcher import apply_section_patches

        self.assertEqual(MAX_REVISION_ROUNDS, 2)
        plan = aggregate_study_section(
            critic_reports=[{"critic": "c1", "score": 1.6, "defects": [{"sec": 2, "sev": "Major", "code": "X", "issue": "i", "fix": "f"}]}],
            deterministic_gate_report={"defects": [{"sec": 2, "sev": "Major", "code": "X", "issue": "i", "fix": "f"}]},
            current_round=1,
        )
        self.assertEqual(plan["llm_tokens_used"], 0)
        self.assertEqual(len(plan["defects"]), 1)  # deduplicated (sec=2, code="X")
        self.assertTrue(plan["approved"])

        with tempfile.TemporaryDirectory() as tmpdir:
            s_json = os.path.join(tmpdir, "proposal_sections.json")
            p_md = os.path.join(tmpdir, "proposal.md")
            updated = apply_section_patches(
                {"1": "Title", "2": "Old Sec 2", "3": "Keep Sec 3"},
                {"2": "Patched Sec 2"},
                sections_json_path=s_json,
                proposal_md_path=p_md,
            )
            self.assertEqual(updated["2"], "Patched Sec 2")
            self.assertEqual(updated["3"], "Keep Sec 3")
            self.assertTrue(os.path.exists(p_md))


if __name__ == "__main__":
    unittest.main()
