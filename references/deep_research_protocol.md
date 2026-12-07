# Deep Literature Research & Full-Text Grounding Protocol (`v14.3.9`)

This protocol governs multi-database evidence discovery, live metadata verification, full-text retrieval, and fail-closed epistemic grounding in `scripts/scientific_search_adapter.py`, `scripts/mesh_query_expander.py`, and `scripts/run_research_pipeline.py`.

## 1. Zero-Bias Dual-Path Search & MeSH Expansion
- **MeSH Thesaurus (`123` descriptors across `8` categories):** Use phrase-first matching (`MeSHQueryExpander`) capped at `<= 3` semantic `AND` blocks. Unmapped pure-Persian topics fail closed with `UnmappedTopicKeywordsError`.
- **Dual-Path Retrieval:**
  - **Route A (Efficacy / Primary Evidence):** PubMed E-utilities + Europe PMC (`(MESH:"..." OR KW:"...")`) + OpenAlex.
  - **Route B (Negative / Safety / Null Evidence):** Dedicated search for null results, adverse events, and contradictions. If zero negative records exist, inject an explicit Publication Bias epistemic caveat into `ProposalResearchDossier`.

## 2. Fail-Closed Verification & Full-Text Grounding
- **Live Verification (`LiveReferenceVerificationGate`):** Verify PMIDs/DOIs against PubMed/Crossref with `>= 0.65` title similarity, `>= 10`-char asserted titles, and non-empty verified authors. Reject dummy DOIs (`10.1000/*`, `10.9999/*`) and `VERIFIED_FIXTURE` cache entries in `online`/`auto` mode.
- **Full-Text Cascade (`FullTextRetrievalEngine`):** Europe PMC JATS XML -> PMC BioC JSON/XML (with `<!DOCTYPE`/`<!ENTITY` XML guard) -> OpenAlex OA URL.
- **Tier B Abstract-Only Quota (`<= 15%`):** Only landmark/guideline papers or paywalled primary clinical/cohort studies (when Tier A >= 13) qualify for `abstract_only_justification`.
- **Reference Portfolio Bounds:** `15 <= final_references <= 25` (`MAX_FINAL_REFERENCES = 25`), zero reference padding (`NO_QUOTA_FILLING = True`).
