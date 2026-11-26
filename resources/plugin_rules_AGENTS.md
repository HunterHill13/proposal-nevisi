# Plugin Governance Rules: Professor Namoosi & Proposal-Nevisi (`v14.3.0`)

This plugin provides the **Proposal-Nevisi (`v14.3.0`)** biomedical research proposal writing engine and its 10-agent cognitive ecosystem (`professor-namoosi`, 7-persona EGM Study Section panel, `citation-claim-verifier`, and `professor-namoosi-auditor`).

## 1. Mandatory Startup Protocol
1. Read `SKILL.md` in the installed skill directory.
2. Load persistent memory (`memory/professor-namoosi-memory.md` if present in workspace).
3. Enforce English instruction files and academic Persian output for generated Iranian Ministry of Health (*Pajooheshyar*) 28-section proposals.

## 2. Two-Gate Human-in-the-Loop & Two-Tier Audit
- **Creative Gate 1:** Confirm study archetype (`health_systems`, `epidemiological`, `clinical_rct`, `in_vivo`, `in_vitro`, `diagnostic`, `scoping_review`, `usability`), MeSH search keywords, and `PROPOSAL_SPEC.json` before running `scripts/run_research_pipeline.py`.
- **Stage A (7-Subagent Study Section):** Max 10 rounds; requires `overall_score <= 2.0` (`APPROVED_FUNDABLE`) and `0` unresolved Blockers.
- **Stage B (Post-Draft Citation & Isolated Auditor):** `citation-claim-verifier` + `professor-namoosi-auditor` (max 5 outer repair rounds).
- **Creative Gate 2:** Deliver `proposal.docx`, `DOCX_INSPECTION_REPORT.json` (`hard_05_pass: true`, `hard_07_pass: true`), `AUDIT_REPORT.json` (`can_deliver_gate_2: true`), and `PROPOSAL_RESEARCH_DOSSIER.json`.
