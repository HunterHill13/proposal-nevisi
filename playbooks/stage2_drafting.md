# Stage 2 Playbook: Structured 28-Section Persian Drafting

1. **SSOT Structure:** Draft into `proposal_sections.json` (`"1"`..`"28"`) matching `core_policies.SECTION_SPECS`.
2. **English-First Reasoning:** Keep `PROPOSAL_SPEC.json`, `EVIDENCE_CARDS.json`, and `BIOSTATS_REPORT.json` in compact English; generate academic Persian only in the 28-section draft.
3. **Zero Fabricated Numbers:** Section 22 must use only numbers from `BIOSTATS_REPORT.json`.
4. **Strict Citation Binding:** Cite only `EVIDENCE_CARDS.json` (`R01..R25`) in monotonic `[1], [2], ...` order with 6-author + `et al.` Vancouver formatting in Section 28.
5. **Deterministic Render:** Render `proposal.md` via `section_patcher.render_proposal_markdown()`.
