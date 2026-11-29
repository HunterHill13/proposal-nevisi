# Academic Style, Sentence Cadence & Persian Medical Typography Checklist (`v14.3.9`)

This reference defines the non-negotiable academic humanization and Persian medical typography standards enforced by `scripts/scientific_academic_humanizer.py` and `scripts/persian_medical_typography_linter.py`.

## 1. Six-Layer Academic Humanization Standard
1. **Lexical Hygiene:** Eliminate AI filler phrases (*"شایان ذکر است"*, *"بر کسی پوشیده نیست"*, *"نقش بسزایی دارد"*, *"بدون شک"*, *"چشم‌انداز نوین"*) using domain-neutral scholarly transitions (`PersianAIClicheEngine`).
2. **Sentence Cadence (Burstiness $\sigma \ge 8.0$):** Vary sentence length naturally across narrative sections (`2, 3, 4, 13, 26, 27`). Rhythm calibration splits long compound sentences only when variance strictly increases and `DataInvariantGate` passes.
3. **Archetype-Appropriate Operational Grounding:** Match prose to the resolved study archetype without injecting cellular/oncology terminology into non-oncology studies.
4. **Zero Premature Certainty:** Replace absolute proof claims with calibrated epistemic verbs (*"نشان می‌دهد"*, *"بیانگر آن است"*, *"هم‌راستا با"*).
5. **Naturalized Lists & Prose:** Avoid mechanical bullet padding in narrative sections; preserve headings, blockquotes, tables, and display math verbatim.
6. **Clean Author Manuscript Delivery (`HARD-06`):** Never include AI meta-disclosures or self-referential model boilerplate in the generated proposal.

## 2. Data Invariant & Persian Typography Rules
- **Multiset Invariant Lock (`DataInvariantGate`):** Every number, percentage, statistical token (`p < 0.05`, `IC50`, `CI`), citation `[n]`, PMID, DOI, and biomedical unit must match the source text as an exact multiset (`collections.Counter`).
- **Stateless Typography Linting:** `PersianMedicalTypographyLinter.lint()` normalizes ZWNJ (`می‌شود`, `ها`, `ای`), localizes prose digits while masking English parentheticals `(IC50 = 12.5 uM)`, standards (`CONSORT 2010`), math spans (`$...$`, `$$...$$`), URLs, DOIs, and citations `[1]`.
