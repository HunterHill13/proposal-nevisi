# Stage 2 Playbook: Structured 28-Section Persian Drafting

1. **SSOT Structure:** Draft into `proposal_sections.json` (`"1"`..`"28"`) matching `core_policies.SECTION_SPECS`.
2. **English-First Blueprint Gate (0 Tokens):** Build `CLAIM_AND_DESIGN_BLUEPRINT.json` (max ~1,500 tokens) and validate with `python scripts/validate_blueprint.py --blueprint CLAIM_AND_DESIGN_BLUEPRINT.json --evidence-cards EVIDENCE_CARDS.json` BEFORE drafting Persian prose.
3. **Zero Fabricated Numbers:** Section 22 must use only numbers from `BIOSTATS_REPORT.json`.
4. **Strict Citation Binding & `CITATION_MAP.json`:** Cite only `EVIDENCE_CARDS.json` (`R01..R25`) in monotonic `[1], [2], ...` order with 6-author + `et al.` Vancouver formatting in Section 28, and emit `CITATION_MAP.json` mapping each Section 28 `[n]` to its exact `Rxx` `cite_id` (e.g. `{"1": "R01", "2": "R05"}`).
5. **Deterministic Render:** Render `proposal.md` via `section_patcher.render_proposal_markdown()`.
