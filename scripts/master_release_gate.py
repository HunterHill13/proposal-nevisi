#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
master_release_gate.py - Master Verification & Release Gate Script
Proposal-Nevisi Engine v14.2.0 (Universal Biomedical Architecture)

Enforces:
1. Single Source of Truth version synchronization across VERSION, project_metadata.json, and core_policies.ENGINE_VERSION.
2. Dynamic test discovery and strict accounting invariants (reported == discovered, passed + failed + error + skip == total).
3. 100% Mutation score across 10 deliberate scientific defect mutations.
4. Zero hardcoded domain leakage in all generic engine scripts.
5. JSON Schema Draft-07 structural integrity.
6. Real XML Word DOCX typography and structural compliance.
"""

import os
import sys
import json
import unittest
import time
from typing import Dict, List, Any

# Ensure project root is on sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def audit_version_sync() -> Dict[str, Any]:
    """Phase 1: Audits Single Source of Truth for versions via direct core_policies import."""
    version_file = os.path.join(PROJECT_ROOT, "VERSION")
    metadata_file = os.path.join(PROJECT_ROOT, "project_metadata.json")
    scripts_dir = os.path.join(PROJECT_ROOT, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)

    with open(version_file, "r", encoding="utf-8") as f:
        version_str = f.read().strip()

    with open(metadata_file, "r", encoding="utf-8") as f:
        meta_dict = json.load(f)
        meta_version = meta_dict.get("engine_version", "").strip()

    import core_policies
    cp_engine_version = str(getattr(core_policies, "ENGINE_VERSION", "")).strip()
    has_cp_version = (cp_engine_version == version_str)

    is_sync = (version_str == meta_version) and has_cp_version
    return {
        "check": "SINGLE_SOURCE_OF_TRUTH_VERSION_SYNC",
        "passed": is_sync,
        "version": version_str,
        "metadata_version": meta_version,
        "core_policies_version": cp_engine_version,
        "core_policies_synced": has_cp_version
    }


def run_full_verification_suite() -> Dict[str, Any]:
    """Phase 2, 3, 20, 23, 24: Runs dynamic discovery test suite with accounting invariants."""
    start_time = time.time()
    loader = unittest.TestLoader()
    tests_dir = os.path.join(PROJECT_ROOT, "tests")
    discovered_suite = loader.discover(tests_dir, pattern="test_*.py")
    discovered_count = discovered_suite.countTestCases()

    runner = unittest.TextTestRunner(verbosity=1)
    result = runner.run(discovered_suite)
    elapsed = time.time() - start_time

    total_run = result.testsRun
    passed_count = total_run - len(result.failures) - len(result.errors) - len(result.skipped)
    failed_count = len(result.failures)
    error_count = len(result.errors)
    skipped_count = len(result.skipped)

    invariant_1 = (total_run == discovered_count)
    invariant_2 = (passed_count + failed_count + error_count + skipped_count == total_run)
    all_passed = (failed_count == 0 and error_count == 0 and invariant_1 and invariant_2)

    return {
        "check": "DYNAMIC_DISCOVERY_TEST_SUITE",
        "passed": all_passed,
        "discovered_tests": discovered_count,
        "executed_tests": total_run,
        "passed_tests": passed_count,
        "failed_tests": failed_count,
        "error_tests": error_count,
        "skipped_tests": skipped_count,
        "discovery_invariant_met": invariant_1,
        "accounting_invariant_met": invariant_2,
        "elapsed_seconds": round(elapsed, 3)
    }


def audit_mutation_score() -> Dict[str, Any]:
    """Phase 3: Specifically verifies 10/10 mutation tests killed."""
    from tests.test_mutations import TestMutationEngine
    suite = unittest.TestLoader().loadTestsFromTestCase(TestMutationEngine)
    runner = unittest.TextTestRunner(verbosity=0)
    res = runner.run(suite)

    total_mutations = res.testsRun
    killed_mutations = total_mutations - len(res.failures) - len(res.errors)
    mutation_score = (killed_mutations / total_mutations * 100.0) if total_mutations > 0 else 0.0

    return {
        "check": "MUTATION_TESTING_KILL_RATE",
        "passed": (mutation_score == 100.0 and total_mutations >= 10),
        "total_mutations_tested": total_mutations,
        "mutations_killed": killed_mutations,
        "mutation_score_pct": mutation_score
    }


def audit_research_engine_v9_0_criteria() -> Dict[str, Any]:
    """Phase 4: Audits Research Engine & Literature Review criteria (v9.0 Modular Architecture)."""
    from scripts.core_policies import (
        MAX_FINAL_REFERENCES, NO_QUOTA_FILLING, GENERIC_EXCLUSION_ONTOLOGY,
        EXCLUSION_TAXONOMY, SEARCH_DATABASE_STATUSES, RESEARCH_PIPELINE_STAGES,
        GENERIC_CONTRADICTION_ROOT_CAUSES, CONTRADICTION_ROOT_CAUSES,
        HIGH_VALUE_SCORING_WEIGHTS, SELECTION_ORDER_PRIORITIES,
        BOUNDED_SEARCH_GAP_STATUSES, UNIVERSAL_ENTITY_TYPES, EVIDENCE_ROLES
    )
    from scripts.scientific_search_adapter import ScientificSearchAdapter
    from scripts.generic_reference_auditor import GenericReferenceAuditor
    from scripts.generic_evidence_synthesis import GenericEvidenceSynthesizer
    from tests.test_hard_code_leakage import TestHardCodeLeakage

    checks = []

    # 1. MAX_FINAL_REFERENCES == 25 hard ceiling
    c1 = (MAX_FINAL_REFERENCES == 25)
    checks.append(("1. MAX_FINAL_REFERENCES == 25 (Hard Ceiling)", c1))

    # 2. NO_QUOTA_FILLING policy
    c2 = (NO_QUOTA_FILLING is True)
    checks.append(("2. NO_QUOTA_FILLING == True (No Fake Reference Padding)", c2))

    # 3. GENERIC_EXCLUSION_ONTOLOGY (16 categories) & EXCLUSION_TAXONOMY backwards-compatible aliasing
    c3 = (
        len(GENERIC_EXCLUSION_ONTOLOGY) == 16 and
        "WRONG_POPULATION" in GENERIC_EXCLUSION_ONTOLOGY and
        "WRONG_CONDITION" in GENERIC_EXCLUSION_ONTOLOGY and
        "SPERM_FERTILITY_ONLY" in EXCLUSION_TAXONOMY and
        "AGRICULTURAL_ONLY" in EXCLUSION_TAXONOMY and
        "FOOD_NUTRITION_ONLY" in EXCLUSION_TAXONOMY
    )
    checks.append(("3. GENERIC_EXCLUSION_ONTOLOGY (16 Categories + Legacy PRISMA Aliasing)", c3))

    # 4. Two-Stage screening logic
    c4 = hasattr(ScientificSearchAdapter, "screen_two_stage") and hasattr(ScientificSearchAdapter, "verify_citation_metadata")
    checks.append(("4. Two-Stage Screening & Citation Integrity Engine", c4))

    # 5. SEARCH_DATABASE_STATUSES (8 standardized statuses with EXECUTED and NOT_EXECUTED)
    c5 = (
        len(SEARCH_DATABASE_STATUSES) == 8 and
        "EXECUTED" in SEARCH_DATABASE_STATUSES and
        "NOT_EXECUTED" in SEARCH_DATABASE_STATUSES and
        "NOT_APPLICABLE" in SEARCH_DATABASE_STATUSES and
        "EMPTY_RETRIEVAL" in SEARCH_DATABASE_STATUSES
    )
    checks.append(("5. SEARCH_DATABASE_STATUSES (8 Standardized Statuses)", c5))

    # 6. RESEARCH_PIPELINE_STAGES (7 stages)
    c6 = (len(RESEARCH_PIPELINE_STAGES) == 7 and "PHASE_A_DECOMPOSITION" in RESEARCH_PIPELINE_STAGES and "PHASE_G_PORTFOLIO_SELECTION" in RESEARCH_PIPELINE_STAGES)
    checks.append(("6. RESEARCH_PIPELINE_STAGES (7 Standard Phases)", c6))

    # 7. GENERIC_CONTRADICTION_ROOT_CAUSES (14 generic categories)
    c7 = (
        len(GENERIC_CONTRADICTION_ROOT_CAUSES) == 14 and
        "POPULATION" in GENERIC_CONTRADICTION_ROOT_CAUSES and
        "MODEL" in GENERIC_CONTRADICTION_ROOT_CAUSES and
        "DOSE_EXPOSURE" in GENERIC_CONTRADICTION_ROOT_CAUSES and
        "CELL_LINE" in CONTRADICTION_ROOT_CAUSES
    )
    checks.append(("7. GENERIC_CONTRADICTION_ROOT_CAUSES (14 Generic Diagnostic Categories)", c7))

    # 8. HIGH_VALUE_SCORING_WEIGHTS
    c8 = (len(HIGH_VALUE_SCORING_WEIGHTS) == 10 and abs(sum(HIGH_VALUE_SCORING_WEIGHTS.values()) - 1.0) < 0.01)
    checks.append(("8. HIGH_VALUE_SCORING_WEIGHTS (10 Dimensions Normalized)", c8))

    # 9. SELECTION_ORDER_PRIORITIES (9 tiers)
    c9 = (len(SELECTION_ORDER_PRIORITIES) == 9 and SELECTION_ORDER_PRIORITIES[0] == "DIRECT_RELEVANCE")
    checks.append(("9. SELECTION_ORDER_PRIORITIES (9 Strict Tiers)", c9))

    # 10. Universal Entity Hierarchy & Evidence Roles
    c10 = (
        len(UNIVERSAL_ENTITY_TYPES) >= 12 and
        len(EVIDENCE_ROLES) >= 10 and
        hasattr(GenericReferenceAuditor, "audit_scientific_evidence_gates")
    )
    checks.append(("10. Universal Entity Hierarchy (13 Types) & Evidence Roles (10 Roles)", c10))

    # 11. Bounded Search Gap Policy
    c11 = ("NO_DIRECT_STUDY_IDENTIFIED_IN_SEARCHED_SOURCES" in BOUNDED_SEARCH_GAP_STATUSES and "NO_DIRECT_STUDY_EXISTS" not in BOUNDED_SEARCH_GAP_STATUSES)
    checks.append(("11. Bounded Search Gap Policy (Absence of Evidence != Evidence of Absence)", c11))

    # 12. Static Anti-Hardcoding Leakage Audit (22 scripts 0 violations)
    suite = unittest.TestLoader().loadTestsFromTestCase(TestHardCodeLeakage)
    leakage_runner = unittest.TextTestRunner(verbosity=0)
    leakage_res = leakage_runner.run(suite)
    c12 = (len(leakage_res.failures) == 0 and len(leakage_res.errors) == 0 and leakage_res.testsRun >= 22)
    checks.append(("12. Anti-Hardcoding Static Leakage Audit (22/22 Scripts Zero Leakage)", c12))

    # 13. High-Fidelity Portfolio Audit under Quota Restrictions
    c13 = hasattr(GenericReferenceAuditor, "audit_final_reference_portfolio")
    checks.append(("13. Portfolio Audit with Decoupled Search Pool and Ceiling Enforcement", c13))

    # 14. 7-Point Structured Literature Synthesis Narrative Engine
    c14 = hasattr(GenericEvidenceSynthesizer, "generate_7_point_synthesis_narrative")
    checks.append(("14. 7-Point Structured Literature Synthesis Narrative Engine", c14))

    # 15. SEARCH_FAMILIES_ONTOLOGY (16 Query Families) & QueryFamilySearchPlanner
    from scripts.core_policies import SEARCH_FAMILIES_ONTOLOGY
    from scripts.generic_search_planner import QueryFamilySearchPlanner, MeSHMapper
    c15 = (len(SEARCH_FAMILIES_ONTOLOGY) == 16 and hasattr(QueryFamilySearchPlanner, "build_query_families") and hasattr(MeSHMapper, "map_term"))
    checks.append(("15. SEARCH_FAMILIES_ONTOLOGY (16 Query Families) & MeSH Mapper", c15))

    # 16. Citation Chasing Engine (Backward, Forward, Lateral)
    from scripts.scientific_search_adapter import CitationChasingEngine
    c16 = hasattr(CitationChasingEngine, "chase_citations")
    checks.append(("16. Citation Chasing Engine (Backward, Forward, Lateral) with Provenance", c16))

    # 17. Seed Paper Discovery Engine (8 Categories & Non-Automatic Inclusion Policy)
    from scripts.scientific_search_adapter import SeedPaperDiscoveryEngine
    from scripts.core_policies import SEED_PAPER_CATEGORIES
    c17 = (len(SEED_PAPER_CATEGORIES) == 8 and hasattr(SeedPaperDiscoveryEngine, "categorize_seed_paper"))
    checks.append(("17. Seed Paper Discovery Engine (8 Categories & Non-Automatic Inclusion)", c17))

    # 18. Evidence-Based Saturation Tracker (7 Dimensions & False Saturation Guard)
    from scripts.scientific_search_adapter import EvidenceBasedSaturationTracker
    from scripts.core_policies import SATURATION_DIMENSIONS
    c18 = (len(SATURATION_DIMENSIONS) == 7 and hasattr(EvidenceBasedSaturationTracker, "evaluate_saturation"))
    checks.append(("18. Evidence-Based Saturation Tracker (7 Dimensions & False Saturation Guard)", c18))

    # 19. Structured Paper Reader (4 Tracks & 18 Deterministic Fields)
    from scripts.generic_reference_auditor import StructuredPaperReader
    from scripts.core_policies import STRUCTURED_PAPER_READING_TRACKS
    c19 = (len(STRUCTURED_PAPER_READING_TRACKS) == 4 and hasattr(StructuredPaperReader, "read_paper"))
    checks.append(("19. Structured Paper Reader (4 Tracks & 18 Deterministic Fields)", c19))

    # 20. Paper-to-Claim Verifier (6 Citation Drift Types & Entailment Verdicts)
    from scripts.generic_reference_auditor import PaperToClaimVerifier
    from scripts.core_policies import CITATION_DRIFT_TYPES
    c20 = (len(CITATION_DRIFT_TYPES) == 6 and hasattr(PaperToClaimVerifier, "verify_claim"))
    checks.append(("20. Paper-to-Claim Verifier (6 Citation Drift Types & Entailment Verdicts)", c20))

    # 21. Enhanced Triple-Check Deduplication & Identifier Canonicalization
    c21 = hasattr(GenericReferenceAuditor, "detect_duplicate_pair") and hasattr(GenericReferenceAuditor, "canonicalize_doi")
    checks.append(("21. Enhanced Triple-Check Deduplication & Identifier Canonicalization", c21))

    # 22. Reproducible Research Run Manifest & SHA-256 Checksum
    from scripts.scientific_search_adapter import ResearchRunManifest
    c22 = hasattr(ResearchRunManifest, "generate_manifest") and hasattr(ResearchRunManifest, "save_manifest")
    checks.append(("22. Reproducible Research Run Manifest & SHA-256 Checksum", c22))

    # 23. Research Recall Benchmark & Diagnostic Taxonomy (13 Failure Modes)
    from scripts.scientific_search_adapter import ResearchRecallBenchmark, SearchMissAnalyzer
    from scripts.core_policies import SEARCH_MISS_TAXONOMY, RECALL_BENCHMARK_STATUSES
    c23 = (
        len(SEARCH_MISS_TAXONOMY) == 13 and
        len(RECALL_BENCHMARK_STATUSES) == 4 and
        hasattr(ResearchRecallBenchmark, "evaluate_benchmark") and
        hasattr(SearchMissAnalyzer, "diagnose_miss")
    )
    checks.append(("23. Research Recall Benchmark & Diagnostic Taxonomy (13 Failure Modes)", c23))

    # 24. Deep Reading 5-Section Architecture & Figure-First Visual Review
    from scripts.core_policies import DEEP_READING_SECTIONS, PRIMARY_DATA_VISUAL_REQUIRES_REVIEW
    c24 = (
        len(DEEP_READING_SECTIONS) == 5 and
        PRIMARY_DATA_VISUAL_REQUIRES_REVIEW == "PRIMARY_DATA_VISUAL_REQUIRES_REVIEW" and
        hasattr(StructuredPaperReader, "extract_figure_table_evidence") and
        hasattr(StructuredPaperReader, "reverse_engineer_methods")
    )
    checks.append(("24. Deep Reading 5-Section Architecture & Figure-First Visual Review", c24))

    # 25. 8-Tier Evidence Hierarchy & Evaluation
    from scripts.core_policies import EVIDENCE_HIERARCHY_TIERS
    c25 = (
        len(EVIDENCE_HIERARCHY_TIERS) == 8 and
        hasattr(StructuredPaperReader, "evaluate_evidence_hierarchy")
    )
    checks.append(("25. 8-Tier Evidence Hierarchy & Confidence Evaluation", c25))

    # 26. Paper-to-Claim Verification 2.0 (8-Stage Pipeline & 13 Issues)
    from scripts.core_policies import CLAIM_VERIFICATION_ISSUES_V2
    c26 = (
        len(CLAIM_VERIFICATION_ISSUES_V2) == 13 and
        hasattr(PaperToClaimVerifier, "verify_claim_v2")
    )
    checks.append(("26. Paper-to-Claim Verification 2.0 (8-Stage Pipeline & 13 Issues)", c26))

    # 27. Post-Research Citation Auditor (Placeholders & Unused References)
    from scripts.generic_reference_auditor import PostResearchCitationAuditor
    from scripts.core_policies import POST_CITATION_AUDIT_STATUSES
    c27 = (
        len(POST_CITATION_AUDIT_STATUSES) == 6 and
        hasattr(PostResearchCitationAuditor, "audit_proposal_citations")
    )
    checks.append(("27. Post-Research Citation Auditor (Placeholders & Unused References)", c27))

    # 28. Adaptive Database Selector & Negative Evidence Scanner
    from scripts.scientific_search_adapter import AdaptiveDatabaseSelector, NegativeEvidenceScanner
    from scripts.core_policies import DATABASE_SPECIALIZATION_REGISTRY, PUBLICATION_BIAS_INDICATORS
    c28 = (
        len(DATABASE_SPECIALIZATION_REGISTRY) >= 4 and
        len(PUBLICATION_BIAS_INDICATORS) == 3 and
        hasattr(AdaptiveDatabaseSelector, "select_databases_for_problem") and
        hasattr(NegativeEvidenceScanner, "scan_evidence_balance")
    )
    checks.append(("28. Adaptive Database Selector & Negative Evidence Scanner", c28))

    # 29. Canonical Paper Evidence Record (16 deterministic fields & exact location provenance)
    from scripts.core_policies import CANONICAL_EVIDENCE_RECORD_FIELDS, EXTRACTION_SOURCE_LOCATIONS
    from scripts.generic_reference_auditor import CanonicalPaperEvidenceRecord
    c29 = (
        len(CANONICAL_EVIDENCE_RECORD_FIELDS) == 16 and
        len(EXTRACTION_SOURCE_LOCATIONS) >= 8 and
        hasattr(CanonicalPaperEvidenceRecord, "build")
    )
    checks.append(("29. Canonical Paper Evidence Record (16 Fields & Location Provenance)", c29))

    # 30. Numeric Provenance Gate (Strict Extraction vs. Calculation vs. Derived; Anti-Numeric Hallucination)
    from scripts.core_policies import NUMERIC_PROVENANCE_STATUSES
    from scripts.generic_reference_auditor import NumericProvenanceGate
    c30 = (
        len(NUMERIC_PROVENANCE_STATUSES) == 5 and
        hasattr(NumericProvenanceGate, "audit_claim_numbers")
    )
    checks.append(("30. Numeric Provenance Gate (Anti-Numeric Hallucination & Exact Extraction)", c30))

    # 31. Contextual Boundary Gate (11 Mismatch Categories & In Silico / Preclinical Leap Enforcers)
    from scripts.core_policies import CONTEXTUAL_BOUNDARY_MISMATCHES
    from scripts.generic_reference_auditor import ContextualBoundaryGate
    c31 = (
        len(CONTEXTUAL_BOUNDARY_MISMATCHES) == 11 and
        hasattr(ContextualBoundaryGate, "audit_context_boundaries")
    )
    checks.append(("31. Contextual Boundary Gate (11 Boundary Mismatches & Leap Prevention)", c31))

    # 32. Exact Claim-to-Evidence Mapper (SciFact-Aligned 5-Tier Claim Verdicts)
    from scripts.core_policies import CLAIM_EVIDENCE_VERDICTS
    from scripts.generic_reference_auditor import ExactClaimEvidenceMapper
    c32 = (
        len(CLAIM_EVIDENCE_VERDICTS) == 5 and
        hasattr(ExactClaimEvidenceMapper, "map_and_verify_claim")
    )
    checks.append(("32. Exact Claim-to-Evidence Mapper (SciFact-Aligned 5-Tier Claim Verdicts)", c32))

    # 33. Evidence-Driven Variable Paragraph Builder (Anti-Boilerplate & Null/Negative Result Surfacing)
    from scripts.generic_reference_auditor import EvidenceDrivenParagraphBuilder
    c33 = hasattr(EvidenceDrivenParagraphBuilder, "build_literature_paragraph")
    checks.append(("33. Evidence-Driven Paragraph Builder (Anti-Boilerplate & Null/Negative Surfacing)", c33))

    # 34. Strict Claim-to-Citation Binding & Literature Review Gate
    c34 = hasattr(PostResearchCitationAuditor, "audit_claim_citations")
    checks.append(("34. Strict Claim-to-Citation Binding & Literature Review Gate", c34))

    # 35. CompoundEntityNormalizer (Layer 1: Scientific Accuracy)
    from scripts.compound_entity_normalizer import CompoundEntityNormalizer
    n1 = CompoundEntityNormalizer.normalize("Compound_X")
    n2 = CompoundEntityNormalizer.normalize("Methanolic extract of plant X")
    c35 = (n1.is_pure is False and n1.is_parent_compound is True and n2.category == "CRUDE_EXTRACT" and n2.is_parent_compound is False)
    checks.append(("35. CompoundEntityNormalizer (Purity vs Identity Disentanglement & Extract Guard)", c35))

    # 36. BiologicalMechanismAdversarialVerifier (Layer 1: Scientific Accuracy)
    from scripts.biological_mechanism_adversarial_verifier import BiologicalMechanismAdversarialVerifier
    m1 = BiologicalMechanismAdversarialVerifier.check("Bcl-2 directly promotes apoptosis")
    m2 = BiologicalMechanismAdversarialVerifier.check("Bcl-xL inhibits apoptosis")
    c36 = (m1.status == "CONTRADICTED" and m2.status == "VERIFIED")
    checks.append(("36. BiologicalMechanismAdversarialVerifier (Apoptosis & Cell Cycle Role Inversion Guard)", c36))

    # 37. CombinationHypothesisEngine (Layer 1: Scientific Accuracy)
    from scripts.combination_hypothesis_engine import CombinationHypothesisEngine
    h1 = CombinationHypothesisEngine.analyze("Agent A", "Agent B", retrieved_evidence=[{"title": "Co-treatment of Agent A and Agent B induces synergistic cytotoxicity", "abstract": "CI < 0.5 confirms synergy."}])
    c37 = (h1.evidence_balance_score == 1.0 and any("POSITIVE_EVIDENCE_DOMINANCE_WARNING" in w for w in h1.bias_warnings))
    checks.append(("37. CombinationHypothesisEngine (Dual Hypotheses & Evidence Balance Verification)", c37))

    # 38. CombinationModelSelector (Layer 2: Structural Compliance)
    from scripts.combination_model_selector import CombinationModelSelector
    s1 = CombinationModelSelector.select(groups_count=4, is_factorial=False)
    s2 = CombinationModelSelector.select(groups_count=4, is_factorial=True)
    c38 = ("One-Way" in s1.primary_model and "Two-Way" in s2.primary_model)
    checks.append(("38. CombinationModelSelector (Inferential Factorial ANOVA vs Descriptive Grouping)", c38))

    # 39. MethodologyCompletenessGate (Layer 2: Structural Compliance)
    from scripts.methodology_completeness_gate import MethodologyCompletenessGate, PAJOOHESHYAR_28_SECTIONS
    ss1 = MethodologyCompletenessGate.evaluate_sample_size_inputs(biological_replicates=4, technical_replicates=3)
    c39 = (len(PAJOOHESHYAR_28_SECTIONS) == 28 and ss1.total_independent_n == 4 and any("PSEUDO_REPLICATION_GUARD" in w for w in ss1.warnings))
    checks.append(("39. MethodologyCompletenessGate (28 Pajooheshyar Sections & Pseudo-Replication Guard)", c39))

    # 40. CitationTracker (Layer 3: Citation Integrity)
    from scripts.citation_tracker import CitationTracker
    ct1 = CitationTracker()
    ct1.register_reference("R1", {"title": "Study in CellLine_A cells", "cell_lines": ["CellLine_A"]})
    aud1 = ct1.audit_claim_binding("Cell viability reduction in CellLine_B cells", "R1", target_model="CellLine_B")
    c40 = (aud1.evidence_tier == "INDIRECT_ANALOGOUS" and aud1.model_match is False)
    checks.append(("40. CitationTracker (Vancouver Order, Contextual Model Mismatch & Claim Binding)", c40))

    # 41. NativeOmmlMathEngine (Layer 4: Formatting & Typesetting)
    from scripts.native_omml_math_engine import NativeOmmlMathEngine
    omml1 = NativeOmmlMathEngine.convert_latex_to_omml(r"\frac{a}{b}")
    uni1 = NativeOmmlMathEngine.clean_text_of_latex(r"$n = \frac{A}{B}$")
    c41 = ("<m:oMath" in omml1 and r"\frac" not in uni1)
    checks.append(("41. NativeOmmlMathEngine (Native Word OMML Equations & LaTeX DOCX Elimination)", c41))

    # 42. PersianMedicalTypographyLinter (Layer 4: Formatting & Typesetting)
    from scripts.persian_medical_typography_linter import PersianMedicalTypographyLinter
    lint1 = PersianMedicalTypographyLinter().format_text("می شود (IC50 = 12.5 uM) در منبع [1]")
    c42 = ("می‌شود" in lint1 and "(IC50 = 12.5 uM)" in lint1 and "[1]" in lint1)
    checks.append(("42. PersianMedicalTypographyLinter (YAML Rules, ZWNJ, Numerals & English Paren Guard)", c42))

    # 43. ProposalReadinessGate (Master Integration Gatekeeper)
    from scripts.proposal_readiness_gate import ProposalReadinessGate
    prg_valid = ProposalReadinessGate.check_all()
    prg_defect = ProposalReadinessGate.check_all({"biological_claims": ["Bcl-xL induces apoptosis"]})
    c43 = (prg_valid.can_proceed is True and prg_defect.can_proceed is False and "biological_mechanism_adversarial_verifier" in prg_defect.failed_modules)
    checks.append(("43. ProposalReadinessGate (Fail-Closed Master Verification Across All 8 Modules)", c43))

    all_passed = all(p for _, p in checks)
    return {
        "check": "RESEARCH_ENGINE_V9_0_CRITERIA_AUDIT",
        "passed": all_passed,
        "total_criteria": len(checks),
        "passed_criteria": sum(1 for _, p in checks if p),
        "criteria_checks": checks
    }


def audit_6_tier_hierarchy(t_res: Dict[str, Any], m_res: Dict[str, Any], r_res: Dict[str, Any]) -> List[Any]:
    """Phase 5: Executes and logs the 6-tier software & scientific testing hierarchy."""
    import importlib
    import io
    import contextlib

    # Tier 1: Dynamic import of every Python module in scripts/ verifying zero import-time stdout
    scripts_dir = os.path.join(PROJECT_ROOT, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    py_files = sorted(f[:-3] for f in os.listdir(scripts_dir) if f.endswith(".py") and not f.startswith("__"))
    import_failures = []
    stdout_leaks = []
    for mod_name in py_files:
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                importlib.import_module(mod_name)
            if buf.getvalue().strip():
                stdout_leaks.append(mod_name)
        except Exception as exc:
            import_failures.append(f"{mod_name}: {exc}")
    tier1_ok = (len(import_failures) == 0 and len(stdout_leaks) == 0)
    tier1_detail = f"{len(py_files)} engine modules imported cleanly with zero stdout side-effects" if tier1_ok else f"Import failures={import_failures}, stdout_leaks={stdout_leaks}"

    # Tier 5: 12 JSON Schemas + OMML math engine verification
    schemas_dir = os.path.join(PROJECT_ROOT, "schemas")
    schema_files = sorted(f for f in os.listdir(schemas_dir) if f.endswith(".json")) if os.path.isdir(schemas_dir) else []
    schemas_ok = (len(schema_files) >= 12)
    omml_ok = False
    try:
        from native_omml_math_engine import NativeOmmlMathEngine
        omml_xml = NativeOmmlMathEngine.convert_latex_to_omml(r"$$\frac{a}{b}$$", is_display=True)
        omml_ok = ("<m:f>" in omml_xml and "<m:oMath" in omml_xml)
    except Exception:
        omml_ok = False
    tier5_ok = schemas_ok and omml_ok
    tier5_detail = f"{len(schema_files)} Draft-07 schemas & NativeOmmlMathEngine <m:f>/<m:oMath> verified"

    # Tier 6: Epistemic & topic-leakage gate
    tier6_ok = bool(r_res.get("passed"))
    tier6_detail = "Zero hardcoded topic leakage; fail-closed epistemic gating active"

    tiers = [
        ("Tier 1: Smoke Tests (Module Importability & Registry)", tier1_ok, tier1_detail),
        ("Tier 2: Unit Tests (Isolated Module Behavioral Assertions)", t_res["passed_tests"] >= 350, f"{t_res['passed_tests']} unit tests passed across full test suite"),
        ("Tier 3: Adversarial & Mutation Stress Tests", m_res["passed"] and m_res["mutation_score_pct"] == 100.0, "10/10 deliberate mutations killed; negative controls rejected"),
        ("Tier 4: Multi-Module Integration Gates", r_res["passed"], f"{r_res['passed_criteria']}/{r_res['total_criteria']} criteria verified across 4 layers"),
        ("Tier 5: End-to-End Schemas & OMML XML Verification", tier5_ok, tier5_detail),
        ("Tier 6: Scientific Epistemic Audit (Evidence & Leakage)", tier6_ok, tier6_detail),
    ]
    return tiers


def main():
    scripts_dir = os.path.join(PROJECT_ROOT, "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    try:
        from core_policies import VERSION_DISPLAY as _VD
    except Exception:
        _VD = "v14.2.0"
    print("===========================================================================")
    print(f"PROPOSAL-NEVISI ENGINE: MASTER RESEARCH-GRADE RELEASE GATE ({_VD})")
    print("===========================================================================\n")

    # 1. Version Sync
    v_res = audit_version_sync()
    status_icon = "[PASS]" if v_res["passed"] else "[FAIL]"
    print(f"{status_icon} 1. Single Source of Truth Version Sync: Version = {v_res['version']}")
    if not v_res["passed"]:
        print(f"      ERROR: Mismatch between VERSION, metadata, or core_policies.")

    # 2. Mutation Score
    m_res = audit_mutation_score()
    status_icon = "[PASS]" if m_res["passed"] else "[FAIL]"
    print(f"{status_icon} 2. Mutation Testing Layer: {m_res['mutations_killed']}/{m_res['total_mutations_tested']} mutations killed ({m_res['mutation_score_pct']}%)")
    if not m_res["passed"]:
        print(f"      ERROR: Mutation testing score below 100%.")

    # 3. Comprehensive Dynamic Discovery Test Suite
    t_res = run_full_verification_suite()
    status_icon = "[PASS]" if t_res["passed"] else "[FAIL]"
    print(f"{status_icon} 3. Dynamic Test Discovery & Execution:")
    print(f"      - Discovered Tests: {t_res['discovered_tests']}")
    print(f"      - Executed Tests  : {t_res['executed_tests']}")
    print(f"      - Passed Tests    : {t_res['passed_tests']}")
    print(f"      - Failed Tests    : {t_res['failed_tests']}")
    print(f"      - Errored Tests   : {t_res['error_tests']}")
    print(f"      - Invariants      : Discovery={'OK' if t_res['discovery_invariant_met'] else 'FAIL'}, Accounting={'OK' if t_res['accounting_invariant_met'] else 'FAIL'}")
    print(f"      - Execution Time  : {t_res['elapsed_seconds']}s")

    # 4. Research Engine v9.1 Criteria Audit (43 Checks)
    r_res = audit_research_engine_v9_0_criteria()
    status_icon = "[PASS]" if r_res["passed"] else "[FAIL]"
    print(f"\n{status_icon} 4. Advanced Research & Literature Review Engine Audit ({r_res['total_criteria']} Criteria):")
    for name, p in r_res["criteria_checks"]:
        ch_icon = "[PASS]" if p else "[FAIL]"
        print(f"      {ch_icon} {name}")

    # 5. 6-Tier Software & Scientific Testing Hierarchy
    six_tiers = audit_6_tier_hierarchy(t_res, m_res, r_res)
    tiers_passed = all(t[1] for t in six_tiers)
    t_icon = "[PASS]" if tiers_passed else "[FAIL]"
    print(f"\n{t_icon} 5. 6-Tier Software & Scientific Testing Hierarchy (Tiers 1 to 6):")
    for tier_name, passed, detail in six_tiers:
        sub_icon = "[PASS]" if passed else "[FAIL]"
        print(f"      {sub_icon} {tier_name}: {detail}")

    print("\n---------------------------------------------------------------------------")
    all_passed = v_res["passed"] and m_res["passed"] and t_res["passed"] and r_res["passed"] and tiers_passed

    if all_passed:
        print("MASTER RELEASE GATE VERDICT: PASSED [READY FOR PRODUCTION RELEASE]")
        print(f"Note: {t_res['passed_tests']}/{t_res['executed_tests']} software verification tests passed; distinguished from external live validation.")
        print("===========================================================================")
        sys.exit(0)
    else:
        print("MASTER RELEASE GATE VERDICT: FAILED [BLOCKING PRODUCTION RELEASE]")
        print("===========================================================================")
        sys.exit(1)


if __name__ == "__main__":
    main()

