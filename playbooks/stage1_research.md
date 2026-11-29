# Stage 1 Playbook: Research, Screening & Evidence Cards

1. **Query Expansion:** Run `mesh_query_expander.py` (`<= 3` AND blocks, check `last_query_warnings` for any `DROPPED_QUERY_TERMS`).
2. **Metadata Quarantine:** `citation_graph_engine.py` sets missing `year`/`journal`/`authors` to `None`/`[]` and `citable=False` until verified.
3. **Relevance Gate:** Run `relevance_screener.py` (`Tier A` requires concept intersection across intervention + disease/model; `EXCLUDE` is dropped).
4. **Scoped Extraction & Cards:** Extract numbers only from `Abstract`/`Results` (skip `Materials and Methods`, apply `REAGENT_STOPLIST`). Build `EVIDENCE_CARDS.json` (`<= 6,000` tokens) via `build_evidence_cards.py`.
5. **Biostatistics SSOT:** Run `verify_biostatistics.py` to produce `BIOSTATS_REPORT.json`. Never fabricate numbers; return `SAMPLE_SIZE_REQUIRES_INPUT` if parameters are missing.
