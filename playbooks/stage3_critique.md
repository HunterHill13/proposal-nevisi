# Stage 3 Playbook: 3-Layer Critique & Surgical Patching

1. **Layer 1 (0 Tokens):** Run `python scripts/deterministic_proposal_gate.py --proposal proposal.md --evidence-cards EVIDENCE_CARDS.json --biostats BIOSTATS_REPORT.json --spec PROPOSAL_SPEC.json --output DETERMINISTIC_GATE_REPORT.json`. Fix all deterministic blockers before calling LLM critics.
2. **Layer 1.5 Numeric Entailment Gate (0 Tokens):** Run `python scripts/numeric_entailment_gate.py --sections-json proposal_sections.json --evidence-cards EVIDENCE_CARDS.json --citation-map CITATION_MAP.json --output NUMERIC_GATE_REPORT.json`. Fix any `UNVERIFIED_QUANTITATIVE_CLAIM` blockers before calling LLM critics.
3. **Context Slicing (0 Tokens):**
   - Round 0: Run `python scripts/context_slicer.py --sections-json proposal_sections.json --spec-file PROPOSAL_SPEC.json --biostats BIOSTATS_REPORT.json --evidence-cards EVIDENCE_CARDS.json --citation-map CITATION_MAP.json --output-dir .`.
   - Round 1/2 (Delta Re-Critique): Pass `--delta-sections <comma_separated_patched_secs>` to summarize unchanged sections and cap `CRITIC_SLICE_METHODOLOGY.json` <= 9,000 tokens.
4. **Layer 2 (2 Parallel Critics — per `config/model_routing.json`):**
   - Pass **ONLY** `CRITIC_SLICE_METHODOLOGY.json` to `scientific-methodology-critic` (`tier_reasoning_strong`, Sections `1, 2, 4, 5, 6-10, 11-27` + `BIOSTATS_REPORT.json` + compact `PROPOSAL_SPEC.json`).
   - Pass **ONLY** `CRITIC_SLICE_EVIDENCE.json` to `claim-evidence-entailment-auditor` (`tier_fast_cheap`, Sections `2, 3, 4, 28` + `EVIDENCE_CARDS.json` + `CITATION_MAP.json`). In Round 1/2, skip any critic where `sro_aggregator.should_skip_critic_on_delta(...)` is `True`.
   - **Prompt Caching Layout:** Immutable `compact_spec`/`biostats_report`/`evidence_cards`/`citation_map` appear BEFORE mutable `sections` in the JSON slices.
   - Both return Defect-Only English JSON (< 600 tokens).
5. **Layer 3 (0 Tokens):** Run `python scripts/sro_aggregator.py --critics critic_meth.json critic_ev.json --gate DETERMINISTIC_GATE_REPORT.json --round 1 --output REVISION_PATCH_PLAN.json`. Stop when `weighted_score <= 2.0 and blocker_count == 0` or `MAX_REVISION_ROUNDS == 2`.
6. **Surgical Patching:** Run `python scripts/context_slicer.py --sections-json proposal_sections.json --evidence-cards EVIDENCE_CARDS.json --citation-map CITATION_MAP.json --patch-slice REVISION_PATCH_PLAN.json --output-dir .` to emit `SURGICAL_PATCH_CONTEXT.json`. Rewrite **ONLY** sections listed in `REVISION_PATCH_PLAN.json` via `scripts/section_patcher.py --patch`, re-run Layer 1 & Layer 1.5 gates, then export `proposal.docx` via `docx_builder.py`.
7. **Zero-Exploration & Zero-Read Rule:** NEVER read `scripts/*.py`, full `proposal.md`, `PROPOSAL_SPEC.json`, or `EVIDENCE_CARDS.json` in the main orchestrator; consume <=10-line CLI JSON summaries only.
