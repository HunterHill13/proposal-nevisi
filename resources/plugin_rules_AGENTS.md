# Plugin Governance Rules: Professor Namoosi & Proposal-Nevisi (`v14.3.9`)

This plugin provides the **Proposal-Nevisi (`v14.3.9`)** biomedical research proposal writing engine and its 3-layer lean cognitive ecosystem (`professor-namoosi`, `scientific-methodology-critic`, and `claim-evidence-entailment-auditor`).

## 1. Mandatory Startup Protocol
1. Read `SKILL.md` in the installed skill directory.
2. Load persistent memory (`memory/professor-namoosi-memory.md` if present in workspace).
3. Enforce English instruction files and academic Persian output for generated Iranian Ministry of Health (*Pajooheshyar*) 28-section proposals.

## 2. Two-Gate Human-in-the-Loop & 3-Layer Lean Audit
- **Creative Gate 1:** Confirm study archetype (`health_systems`, `epidemiological`, `clinical_rct`, `in_vivo`, `in_vitro`, `diagnostic`, `scoping_review`, `narrative_review`, `usability`), MeSH search keywords, and `PROPOSAL_SPEC.json` before running `scripts/run_research_pipeline.py`.
- **Layer 1 (Zero-Token Deterministic Python Gate):** Run `scripts/deterministic_proposal_gate.py` (`DETERMINISTIC_GATE_REPORT.json`). Resolve all deterministic blockers before invoking LLM critics.
- **Layer 2 (2 Parallel Zero-Context Critics):** Invoke ONLY `scientific-methodology-critic` (Sections `1, 2, 4, 5, 6-10, 11-27` + `BIOSTATS_REPORT.json` + compact `PROPOSAL_SPEC.json`) and `claim-evidence-entailment-auditor` (Sections `2, 3, 4, 28` + `EVIDENCE_CARDS.json` `<= 6,000` tokens).
- **Layer 3 (Zero-Token Python SRO Aggregator & Surgical Patching):** Run `scripts/sro_aggregator.py` (`REVISION_PATCH_PLAN.json`, `MAX_REVISION_ROUNDS = 2`, requires `weighted_score <= 2.0` and `blocker_count == 0`). Patch ONLY defective sections via `scripts/section_patcher.py`.
- **Creative Gate 2:** Deliver `proposal.docx`, `DOCX_INSPECTION_REPORT.json` (`hard_05_pass: true`, `hard_07_pass: true`), `REVISION_PATCH_PLAN.json` / `AUDIT_REPORT.json` (`approved: true`), `RUN_TOKEN_REPORT.json`, and `PROPOSAL_RESEARCH_DOSSIER.json`.
