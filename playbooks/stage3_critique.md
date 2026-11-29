# Stage 3 Playbook: 3-Layer Critique & Surgical Patching

1. **Layer 1 (0 Tokens):** Run `python scripts/deterministic_proposal_gate.py --proposal proposal.md --evidence-cards EVIDENCE_CARDS.json --biostats BIOSTATS_REPORT.json --spec PROPOSAL_SPEC.json --output DETERMINISTIC_GATE_REPORT.json`. Fix all deterministic blockers before calling LLM critics.
2. **Context Slicing (0 Tokens):** Run `python scripts/context_slicer.py --sections-json proposal_sections.json --spec-file PROPOSAL_SPEC.json --biostats BIOSTATS_REPORT.json --evidence-cards EVIDENCE_CARDS.json --output-dir .`.
3. **Layer 2 (2 Parallel Critics — Model Tier: `tier_reasoning_strong` per `config/model_routing.json`):**
   - Pass **ONLY** `CRITIC_SLICE_METHODOLOGY.json` to `scientific-methodology-critic` (Sections `1, 2, 4, 5, 6-9, 11-27` + `BIOSTATS_REPORT.json` + compact `PROPOSAL_SPEC.json`).
   - Pass **ONLY** `CRITIC_SLICE_EVIDENCE.json` to `claim-evidence-entailment-auditor` (Sections `2, 3, 4, 28` + `EVIDENCE_CARDS.json`).
   - **Prompt Caching Layout:** Place immutable rubric + `EVIDENCE_CARDS.json` at the top of the prompt prefix and mutable draft sections at the bottom.
   - Both return Defect-Only English JSON.
4. **Layer 3 (0 Tokens):** Run `python scripts/sro_aggregator.py --critics critic_meth.json critic_ev.json --gate DETERMINISTIC_GATE_REPORT.json --round 1 --output REVISION_PATCH_PLAN.json`. Stop when `weighted_score <= 2.0 and blocker_count == 0` or `MAX_REVISION_ROUNDS == 2`.
5. **Surgical Patching:** Run `python scripts/context_slicer.py --sections-json proposal_sections.json --evidence-cards EVIDENCE_CARDS.json --patch-slice REVISION_PATCH_PLAN.json --output-dir .` to emit `SURGICAL_PATCH_CONTEXT.json`. Rewrite **ONLY** sections listed in `REVISION_PATCH_PLAN.json` via `scripts/section_patcher.py --patch`, re-run Layer 1 gate, then export `proposal.docx` via `docx_builder.py`.
6. **Zero-Exploration Rule:** NEVER read `scripts/*.py` files unless debugging a traceback; invoke scripts strictly via documented CLI flags.
