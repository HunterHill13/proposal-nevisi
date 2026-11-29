# Proposal-Nevisi Historical Evolution & Architectural Changelog

This document preserves the comprehensive architectural milestones, version history, and historical test suites of the **Proposal-Nevisi Engine**.

---

## Complete Version History

### Version 14.3.8 (Current Release)
- **Unified 3-Layer Lean Verification Architecture:** Eliminated split-brain documentation between `SKILL.md`, `plugin_rules_AGENTS.md`, `AUDIT_REPORT_SCHEMA.json` (v2.0), and `agents/professor-namoosi.md` (`stage1_research` -> `stage2_drafting` -> `stage3_critique` with `MAX_REVISION_ROUNDS = 2`).
- **Fail-Closed Gates & Pipeline Wiring:** Hardened `sro_aggregator.py`, `deterministic_proposal_gate.py`, `verify_biostatistics.py`, `docx_builder.py`, `citation_graph_engine.py`, `biomedical_concept_graph.py`, and `run_research_pipeline.py` (including full `narrative_review` support, `TokenTracker`, and `relevance_screener`).

### Version 14.1.0
- **Full English Directive Standard:** All agent manifests, operational guidelines, and core skill directives rewritten in 100% professional English for superior model instruction following.
- **Biostatistical Verification Hardening (`verify_biostatistics.py`):** Replaced hardcoded sample size constants with dynamic parametric calculations across 6 study archetypes. Unknown or unsupported study families strictly return `UNVERIFIED` with diagnostic guidance.
- **Native Recursive OMML Builder:** Built-in recursive fraction (`<m:f>`) and radical (`<m:rad>`) OMML parser in `NativeOmmlMathEngine`, guaranteeing zero raw text leakage even without external conversion libraries.
- **Clean Author Manuscript Delivery Standard:** Reframed formatting rules to ensure grant proposals delivered to university review portals are clean, authoritative research protocols without assistant meta-commentary.
- **Strict Schema Enforcement:** Hardened all 10 JSON schemas in `schemas/` with `additionalProperties: false`.
- **Package Hygiene:** Purged legacy binaries, temporary test outputs, and unused fixtures, achieving a lightweight, high-performance release package.

### Version 14.0.0
- **Cognitive Study Section Swarm:** Introduced a 6-persona study section (Significance, Methodology, Evidence, Feasibility, Ethics, Academic Voice) plus SRO Synthesizer.
- **Two-Tier Nested Closed-Loop:** Automated multi-round remediation (up to 10 Study Section rounds and up to 5 Post-Draft Return Loops).
- **Academic Style & Voice Lens:** Integrated Academic Humanizer 6-layer principles into peer review.

### Version 13.2.0
- **Dual-Repo Skills Synchronization:** Integrated `scripts/sync_skills.py` for atomic multi-repo synchronization and global Antigravity mirroring.
- **Native Word OMML Equations:** Replaced raw LaTeX and Word EQ fields with native Office Math Markup Language.

### Version 13.0.0
- **EGM (Elephant-Goldfish Model):** Architectural decoupling between the deep-context writing Elephant and zero-context isolated Goldfish reviewers.
- **Litmaps & Inciteful Network Graphing:** True multi-hop citation snowballing and biomedical concept mapping.

### Version 12.1.0
- **Six-Archetype Polymorphism:** Explicit support for Health Systems, Clinical RCTs, In Vivo Animal Models, In Vitro Cell Culture, Diagnostic Accuracy, and Usability/Digital Health.

### Historical Versions (v8.0 to v11.5)
- **v11.4:** Closed-loop iterative remediation engine with automated patch application.
- **v10.0:** Adaptive QUADAS-2, STROBE, Cochrane RoB-2, and SYRCLE risk-of-bias mitigation.
- **v9.2:** Strict five-pillar evidence integrity and biological vs. technical replicate enforcement.
- **v9.0:** Adversarial immunization against fabricated DOIs, predatory journals, and citation drift.
- **v8.7:** Live PubMed / Europe PMC BioC API integration and real-world clinical validation.
- **v8.0:** Initial Pajooheshyar 28-section modular medical proposal pipeline.
