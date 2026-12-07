---
name: proposal-nevisi
description: Autonomous Medical Research Proposal Writing Engine (v14.3.9) featuring a 3-Layer Lean Verification Architecture, 9-Archetype Polymorphism (including Narrative Review & Usability), Native OMML Math Engine, and Two-Gate Review Protocol.
version: 14.3.9
---

# Proposal-Nevisi: Autonomous Medical Research Proposal Writing Engine (v14.3.9)

`proposal-nevisi` is an autonomous scientific engineering skill designed to generate publication-grade, evidence-grounded medical research proposals adhering to the 28 canonical sections of the Iranian Ministry of Health (*Pajooheshyar*) portal.

The engine integrates real-time biomedical literature retrieval (PubMed, Europe PMC, OpenAlex), mathematical formula compilation via native Office Math Markup Language (OMML), a 9-archetype study design polymorphism matrix (including PRISMA-ScR/JBI Scoping Reviews, SANRA 2019 Narrative Reviews, and Usability evaluation), and a 3-layer lean verification pipeline (deterministic Python gate, two parallel context-sliced zero-context critics, and zero-token Python SRO aggregation).

---

## 1. Core Directorial Workflow (3-Layer Lean Architecture)

```
┌────────────────────────────────────────────────────────┐
│  Creative Gate 1: Socratic Strategy & Archetype Conf.  │
│  - ask_question: Clarify study archetype & methodology │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│  Stage 1: Research & Grounding (playbooks/stage1)      │
│  - mesh_query_expander.py & generic_search_planner.py  │
│  - relevance_screener.py (PRISMA inclusion/exclusion)  │
│  - build_evidence_cards.py -> EVIDENCE_CARDS.json      │
│  - verify_biostatistics.py -> BIOSTATS_REPORT.json     │
│  - Generate PROPOSAL_SPEC.json                         │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│  Stage 2: Drafting & OMML Build (playbooks/stage2)     │
│  - python scripts/run_research_pipeline.py --spec-file │
│  - Render 28 Canonical Pajooheshyar Sections           │
│  - validate_blueprint.py (CLAIM_AND_DESIGN_BLUEPRINT)  │
│  - section_patcher.py -> proposal_sections.json        │
│  - docx_builder.py + DOCX_INSPECTION_REPORT.json       │
│  - native_omml_math_engine.py (<m:f>, <m:rad>, <m:d>)  │
│  - Literature & Concept Graphs (Cytoscape.js)          │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│  Stage 3: 3-Layer Lean Critique (playbooks/stage3)     │
│  - Layer 1 & 1.5 (0 Tokens): deterministic_proposal_gate│
│    + numeric_entailment_gate.py                        │
│  - context_slicer.py -> CRITIC_SLICE_METHODOLOGY/EVID. │
│  - Layer 2 (2 Parallel Sliced Critics, Defect-Only):   │
│    1. agents/scientific-methodology-critic.md          │
│    2. agents/claim-evidence-entailment-auditor.md      │
│  - Layer 3 (0 Tokens): sro_aggregator.py               │
│    -> REVISION_PATCH_PLAN.json (MAX_REVISION_ROUNDS=2) │
│    -> section_patcher.py (surgical section rewrite)    │
│  - token_tracker.py -> RUN_TOKEN_REPORT.json           │
└──────────────────────────┬─────────────────────────────┘
                           │
                           ▼
┌────────────────────────────────────────────────────────┐
│  Creative Gate 2: Package Release & Delivery           │
│  - Final verified proposal.docx & proposal.md          │
│  - DOCX_INSPECTION_REPORT.json & AUDIT_REPORT.json     │
│  - REVISION_PATCH_PLAN.json & RUN_TOKEN_REPORT.json    │
│  - Visual Literature Graph & Research Dossier          │
└────────────────────────────────────────────────────────┘
```

---

## 2. Execution Protocol & Stages

### Creative Gate 1: Socratic Strategy Confirmation
Before executing any generation pipeline, the agent must interact with the user via `ask_question` to determine:
1. **Study Archetype:** Choose from the 7 canonical archetypes (`clinical_rct`, `in_vivo`, `in_vitro`, `health_systems`, `epidemiological`, `diagnostic`, `scoping_review`) plus `usability` (`USABILITY_AND_DIGITAL_HEALTH`) and `narrative_review` (`SANRA`). For `scoping_review` / `evidence_synthesis`, the protocol strictly enforces PRISMA-ScR / JBI search comprehensiveness and saturation, omitting Cochran formulas and alpha/power tests.
2. **Target Intervention & Biological System:** Confirm specific drugs, cell lines, animal models, or clinical cohorts.
3. **Primary Outcome Measure:** Confirm the primary statistical endpoint (e.g., cell viability, hazard ratio, Catastrophic Health Expenditures, sensitivity/specificity, SUS score).

### Stage 1: Evidence Harvesting, Screening & Biostatistics (`playbooks/stage1_research.md`)
1. Formulate two-tier MeSH query strings using `scripts/mesh_query_expander.py` and `scripts/generic_search_planner.py`.
2. Execute balanced dual-path search (efficacy trials vs. safety/toxicity/negative trials) across PubMed, Europe PMC, and OpenAlex.
3. Screen retrieved records deterministically via `scripts/relevance_screener.py` (recording PRISMA-compliant exclusions).
4. Compile compact, token-bounded evidence cards via `scripts/build_evidence_cards.py` (`EVIDENCE_CARDS.json`).
5. Compute and lock parametric sample size and statistical parameters via `scripts/verify_biostatistics.py` (`BIOSTATS_REPORT.json`).
6. Save the gathered metadata to `PROPOSAL_SPEC.json`.

### Stage 2: Proposal Drafting & Native OMML Compilation (`playbooks/stage2_drafting.md`)
Before drafting Persian prose, validate `CLAIM_AND_DESIGN_BLUEPRINT.json` against `EVIDENCE_CARDS.json` via `scripts/validate_blueprint.py`.
The proposal is generated strictly across the **28 Canonical Pajooheshyar Sections** (see `docs/STANDARDS_REFERENCE.md` for section definitions) and persisted in `proposal_sections.json` via `scripts/section_patcher.py`.
- **Mathematical Equations:** Sample size formulas and statistical equations must be compiled into native Word OMML via `scripts/native_omml_math_engine.py`. Raw LaTeX strings (e.g., `\frac{...}{...}`) are strictly prohibited in the final `.docx` (enforced by `HARD-05`).
- **Visual Design:** Governed by `scripts/docx_builder.py`, enforcing Dubai 10.5pt font, `#1A365D` headers, metadata-driven cover tables, zero soft line breaks, and table pagination tags (`<w:tblHeader/>`, `<w:cantSplit/>`).

### Stage 3: 3-Layer Lean Critique & Surgical Patching (`playbooks/stage3_critique.md`)
Verification runs in 3 token-efficient layers:
1. **Layer 1 & 1.5 (Zero-Token Deterministic Python Gates):** Run `scripts/deterministic_proposal_gate.py` (`DETERMINISTIC_GATE_REPORT.json`) and `scripts/numeric_entailment_gate.py` (Layer 1.5 numeric entailment against `EVIDENCE_CARDS.json`). Do NOT invoke LLM critics until all deterministic blockers (28 SSOT sections, Vancouver order & 6-author format, ZWNJ/Persian typography, Section 11 variable table, Section 22 biostatistics parity vs `BIOSTATS_REPORT.json`, balanced LaTeX/OMML, `HARD-04` domain contamination, AI clichés) are resolved.
2. **Layer 2 (2 Parallel Zero-Context Critics — Context-Sliced, Defect-Only JSON):**
   Slice context first via `scripts/context_slicer.py` (`CRITIC_SLICE_METHODOLOGY.json`, `CRITIC_SLICE_EVIDENCE.json`), then invoke ONLY these 2 parallel subagents (NEVER pass `EVIDENCE_LEDGER.json`, `SOURCE_REGISTRY.json`, or `PROPOSAL_RESEARCH_DOSSIER.json` to any LLM):
   - `agents/scientific-methodology-critic.md` (`scientific-methodology-critic`): Audits Sections `1, 2, 4, 5, 6-10, 11-27` against `BIOSTATS_REPORT.json` and compact `PROPOSAL_SPEC.json`.
   - `agents/claim-evidence-entailment-auditor.md` (`claim-evidence-entailment-auditor`): Audits Sections `2, 3, 4, 28` against `EVIDENCE_CARDS.json` ($\le 6,000$ tokens).
3. **Layer 3 (Zero-Token Python SRO Aggregator & Surgical Patching):**
   - Run `scripts/sro_aggregator.py` to compute the weighted NIH score (`1.0–9.0`), deduplicate defects, and emit `REVISION_PATCH_PLAN.json`.
   - **Stopping Rule:** `weighted_score <= 2.0 and blocker_count == 0` (`APPROVED_FUNDABLE`).
   - **Hard Loop Cap:** `MAX_REVISION_ROUNDS = 2`. Rewrite ONLY sections listed in `REVISION_PATCH_PLAN.json` via `scripts/section_patcher.py`. If blockers remain after Round 2, stop and report exact blockers to the user.
   - Track run token usage via `scripts/token_tracker.py` (`RUN_TOKEN_REPORT.json`).

### Creative Gate 2: Release & Delivery
Before releasing artifacts, enforce the **Zero-Skip Post-Edit Check** after any edit to prose: re-run `scripts/deterministic_proposal_gate.py`, verify `DOCX_INSPECTION_REPORT.json` (`hard_05_pass: true`, `hard_07_pass: true`, `cover_truncated_fields == []`, `premature_approval_terms_detected == []`), and verify `REVISION_PATCH_PLAN.json` (`approved: true`).
Deliver the verified artifacts in `output/[topic_slug]/`:
- `proposal.docx`: Official Word document with native OMML formulas.
- `proposal.md`: Markdown proposal manuscript.
- `proposal_sections.json`: Section-indexed manuscript store.
- `DETERMINISTIC_GATE_REPORT.json`: Layer 1 deterministic gate report.
- `REVISION_PATCH_PLAN.json` / `AUDIT_REPORT.json`: Layer 3 SRO aggregation & audit report.
- `RUN_TOKEN_REPORT.json`: Token telemetry report.
- `LITERATURE_CITATION_GRAPH.html`: Interactive Cytoscape.js citation network.
- `BIOMEDICAL_CONCEPT_GRAPH.json`: Structured biomedical knowledge graph.

---

## 3. Core Script Architecture (`scripts/`)

| Script | Purpose & Capabilities |
|---|---|
| `core_policies.py` | Single Source of Truth (`SECTION_SPECS`, `parse_proposal_sections`, `normalize_digits_to_ascii`, `classify_study_archetype`, `ENGINE_VERSION`). |
| `docx_builder.py` | Official Word (.docx) compiler with dynamic cover metadata, Pajooheshyar stylesheet, Dubai font, and table/OMML inspection. |
| `native_omml_math_engine.py` | Converts LaTeX math expressions into native Office Math Markup Language (`<m:oMath>`, `<m:f>`, `<m:rad>`). |
| `verify_biostatistics.py` | Parametrically verifies sample size equations across all 9 canonical archetypes; emits `BIOSTATS_REPORT.json`; fails closed as `UNVERIFIED` on unknown designs. |
| `mesh_query_expander.py` | Maps clinical keywords across 123 MeSH thesaurus entries (123 unique MeSH descriptors) in 8 categories (`<= 3` top-level `AND` blocks), plus 2-block foundational complementary queries. |
| `context_slicer.py` | Zero-token context slicer generating `CRITIC_SLICE_METHODOLOGY.json`, `CRITIC_SLICE_EVIDENCE.json`, and `SURGICAL_PATCH_CONTEXT.json`. |
| `numeric_entailment_gate.py` | Layer 1.5 zero-token numeric entailment gate verifying numbers in cited Sections 2–4 sentences against `EVIDENCE_CARDS.json` via `CITATION_MAP.json`. |
| `validate_blueprint.py` | Zero-token English-first validator for `CLAIM_AND_DESIGN_BLUEPRINT.json` before Persian drafting. |
| `relevance_screener.py` | Deterministic PRISMA-aligned screening of retrieved literature before dossier/card assembly. |
| `build_evidence_cards.py` | Compiles compact, token-bounded `EVIDENCE_CARDS.json` for zero-context entailment auditing. |
| `deterministic_proposal_gate.py` | Layer 1 zero-token gate emitting `DETERMINISTIC_GATE_REPORT.json`. |
| `sro_aggregator.py` | Layer 3 zero-token SRO aggregator (`MAX_REVISION_ROUNDS = 2`) emitting `REVISION_PATCH_PLAN.json`. |
| `section_patcher.py` | Section-level JSON store (`proposal_sections.json`) and surgical section patcher. |
| `token_tracker.py` | Tracks per-stage LLM token consumption and emits `RUN_TOKEN_REPORT.json`. |
| `generic_search_planner.py` | Formulates balanced, multi-database search queries with dynamic time windows. |
| `generic_claim_entailment_engine.py` | Evaluates factual entailment between cited claims and retrieved abstracts. |
| `citation_graph_engine.py` | Constructs directed citation networks and exports interactive Cytoscape HTML visualizers. |
| `biomedical_concept_graph.py` | Builds semantic concept graphs connecting interventions, outcomes, and disease targets. |

*(Parent workspace sync utilities reside outside the skill at root: `sync_skills.py`, `sync_agent_memory.py`.)*

---

## 4. Test Suite & Validation Commands

All core functionality is covered by regression tests in `tests/` (724 tests):

```bash
# Run the complete test suite
uv run python tests/run_all_tests.py

# Run v14.3.9 audit remediation regression suite
uv run python -m unittest tests/test_v143_9_audit_remediation.py tests/test_v143_8_audit_remediation.py tests/test_v150_integrity_and_token_hardening.py

# Run targeted adversarial and math conversion tests
uv run python -m unittest tests/test_v90_adversarial.py

# Run JSON schema integrity tests
uv run python -m unittest tests/test_property_and_schemas.py
```

---

## 5. Reference Standards & Supplementary Documentation

For exhaustive specifications, consult the following documentation in `docs/`:
- **`docs/STANDARDS_REFERENCE.md`**: Detailed breakdown of the 28 Pajooheshyar canonical sections, the 7-archetype polymorphism matrix (+ usability), full MeSH thesaurus mapping, and Word typography rules.
- **`docs/HISTORICAL_CHANGELOG.md`**: Complete architectural evolution from v1.0 through v14.3.9.
- **`resources/rubrics/professor-namoosi-rubric.md`**: Heuristic Readiness Score (`<= 2.0 APPROVED_FUNDABLE`) rubric and `HARD-01` to `HARD-07` failure definitions.
