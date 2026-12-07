# Proposal-Nevisi 🔬📄
### Universal Evidence-Driven Medical Research, 3-Layer Lean Verification & Autonomous Proposal Pipeline (v14.3.9)
### موتور خودکار و جامع پژوهش زیست‌پزشکی، معماری ممیزی سه‌لایه چابک، جستجوی دومسیره ضدسوگیری، تزاروس ۱۲۳ عنوانی MeSH، ممیزی تطبیقی QUADAS-2/STROBE/PRISMA-ScR و تدوین پروپوزال‌های علوم پزشکی (نسخه ۱۴.۳.۹)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-brightgreen.svg)](https://www.python.org/)
[![Version: 14.3.9](https://img.shields.io/badge/Version-14.3.9-blue.svg)](VERSION)
[![Unified Tests: 724 Passed](https://img.shields.io/badge/Unified%20Tests-724%20Passed-success.svg)](#unified-multi-tier-test-harness)
[![Master Release Gate: Passed](https://img.shields.io/badge/Master%20Gate-100%25%20Verified-success.svg)](#master-release-gate-43-criteria)
[![Pajooheshyar 28 Sections Compliant](https://img.shields.io/badge/Pajooheshyar-28%20Sections%20Complete-teal.svg)](#layer-2-structural-compliance)
[![Native OMML Equations](https://img.shields.io/badge/DOCX%20Math-Native%20OMML%20XML-purple.svg)](#layer-4-formatting--typesetting)
[![3-Layer Lean Audit](https://img.shields.io/badge/3--Layer%20Lean%20Audit-2%20Parallel%20Critics-purple.svg)](#egm-powered-grant-study-section)
[![MeSH Thesaurus: 123 Descriptors](https://img.shields.io/badge/MeSH%20Thesaurus-123%20Descriptors%20in%208%20Categories-blue.svg)](#mesh-thesaurus-expansion)
[![Zero Bias: Dual--Path Search](https://img.shields.io/badge/Zero%20Bias-Dual--Path%20Search%20%26%20Epistemic%20Caveat-darkgreen.svg)](#zero-bias-dual-path-search)
[![Closed-Loop Critic-Refine](https://img.shields.io/badge/Closed--Loop-Iterative%20Remediation-orange.svg)](#iterative-remediation-engine)
[![Author Manuscript Standard: Verified](https://img.shields.io/badge/Author%20Manuscript%20Standard-Zero%20AI%20Leakage-green.svg)](#scientific-academic-humanizer)

---

> **Language / زبان:** [English Documentation](#english) | [مستندات فارسی](#فارسی)

---

<a name="english"></a>
## English Documentation (v14.3.9)

**Proposal-Nevisi (v14.3.9)** is an autonomous, publication-grade academic research proposal drafting framework and **Topic-Agnostic Medical Literature & Proposal Engine**. Built upon foundational architectures from AIPOCH (`aipoch/medical-research-skills`), K-Dense (`K-Dense-AI/claude-scientific-writer`), and the SciFact claim-evidence framework (AllenAI / Wadden et al.), **v14.3.9 integrates:**
- **Zero-Bias Dual-Path Search & Symmetrical Block Inheritance:** Combines clinical 3-block `AND` queries with a complementary 2-block basic-science query + citation snowballing (`audit_boolean_set_inclusion`, `audit_dual_path_block_symmetry`), cross-database Scopus/WoS portability (`validate_cross_database_portability`), and proprietary-code bias checks.
- **Expanded MeSH Thesaurus (123 MeSH thesaurus entries / 123 unique MeSH descriptors across 8 categories):** Strictly capped at `<= 3` top-level `AND` blocks, plus Section 11 ↔ Section 13 query coverage verification.
- **Full 7-Archetype Polymorphism (+ Usability):** Health Systems, Epidemiological, Clinical RCT, Animal In Vivo, Cell Culture In Vitro, Diagnostic Accuracy, Scoping Review (`PRISMA-ScR/JBI`), Narrative Review (`SANRA`), and Digital Health Usability (`Nielsen-Landauer/SUS`), with fail-closed `unknown` handling.
- **3-Layer Lean Verification Architecture (`MAX_REVISION_ROUNDS = 2`):** Layer 1 zero-token Python gate (`deterministic_proposal_gate.py`) -> Layer 2 two parallel context-sliced zero-context critics (`scientific-methodology-critic`, `claim-evidence-entailment-auditor`) -> Layer 3 zero-token Python SRO aggregator (`sro_aggregator.py`) and surgical section patcher (`section_patcher.py`).
- **Zero-Skip Post-Edit Hygiene Gates:** Deterministic checks for Vancouver monotonic order, `[1-3]` range compression, 6-author & Sentence-case formatting, uncited empirical claims, Section 11 type-unit/acronym linting, cross-section terminology consistency (`verify_cross_section_consistency.py`), temporal/structural parity, and intra-sentence phrase echo removal.
- **Production Word Compiler (`docx_builder.py`):** Native OMML equations (`<m:oMath>`, `<m:f>`), non-presumptive dynamic cover metadata, word-safe truncation, inline backtick stripping, Latin-extended (`\u00C0-\u024F`) bidi token preservation, and explicit `<w:bidi w:val="0"/>` LTR isolation for Section 28 English references.

It completely eliminates AI literature hallucination, Frankenstein/chimera methodology stitching, cross-cancer epidemiology overfitting, DOI digit drift, biostatistical sample-size drift, and abstract-only truncation through an immutable research dossier, cohesive methodology subagents, live Crossref/PubMed verification, iterative surgical patching, and post-draft blind grant peer review.

---

### End-to-End System Architecture & 3-Layer Lean Audit Flow

```mermaid
flowchart TD
    subgraph Stage1 ["۱. مرحله اول: پژوهش و تدوین مشخصات پیش از نگارش (Stage 1: Pre-Draft Research & Blueprint)"]
        A["کاربر: عنوان پژوهش به فارسی + کلیدواژه‌های انگلیسی"] --> B["MeSHQueryExpander<br>• نگاشت به سرعنوان‌های MeSH<br>• فیلتر ۱۰۰٪ کاراکترهای غیرلاتین"]
        B --> S1["ساب‌ایجنت ۱: ارزیابی کمی شواهد (Evidence & Quantitative RCS Subagent)<br>• جستجوی چندمرحله‌ای PubMed / Europe PMC / OpenAlex<br>• امتیازدهی PaperQA2 RCS (0-10) و استخراج مقادیر کمی (AOR, CHE, IC50, p-value)<br>• بار بیماری (GLOBOCAN / WHO GBD / نظام سلامت) + تدوین farsi_synthesis_summary"]
        B --> S2["ساب‌ایجنت ۲: متدولوژی ضد کیمرا (Methodology & Anti-Chimera Subagent)<br>• مطالعه مرجع اصلی (Primary Anchor Protocol) در ۷ کهن‌الگو + کاربردپذیری (STROBE/CONSORT/ARRIVE/GCCP/STARD/WHO/PRISMA-ScR/SUS)<br>• جدول متغیرهای بخش ۱۱ + کنترل‌های اختصاصی و مشخصات مدل/جامعه<br>• قفل ریاضی حجم نمونه (کوکران و DEFF / چو و وانگ / معادله مید E=19 / Buderer / Nielsen / اشباع شواهد)"]
        S1 & S2 --> SPEC["ادغام عمیق بدون اتلاف در فایل مشخصات طرح<br>PROPOSAL_SPEC.json (--spec-file Deep-Merge)"]
    end

    subgraph InnerLoop ["۲. حلقه بهینه‌سازی درونی: استخراج، ادغام و پلمپ شواهد (Inner Loop)"]
        SPEC --> D["ScientificSearchAdapter + حفظ کامل مقالات ساب‌ایجنت"]
        D --> D1["NCBI PubMed (E-Search, E-Summary, E-Fetch XML)"]
        D --> D2["Europe PMC & OpenAlex REST API"]
        D1 & D2 --> E["FullTextRetrievalEngine (واکشی متن کامل JATS XML)"]
        E --> F["LiveDoiCrossrefVerifier (ممیزی برخط DOI در Crossref)"]
        F --> G["Quantitative Grounding + MethodologyResearchSubagent Wiring"]
        G --> H["پلمپ تغییرناپذیر پرونده پژوهش<br>PROPOSAL_RESEARCH_DOSSIER.json / .md<br>(ARA Seal Level 2 - ممیزی ۶ بعدی)"]
    end

    subgraph OuterLoop ["۳. حلقه نگارش بیرونی: تدوین ۲۸ بخش پژوهشیار (Outer Loop)"]
        H --> I["ProposalGenerator (موتور تدوین ۲۸ بخشی)"]
        I --> J1["بخش ۲: بیان مسئله + بار بیماری متناسب با موضوع (GLOBOCAN / WHO GBD / نظام سلامت) و سرچ منفی"]
        I --> J2["بخش ۳: مرور منابع + سنتز گراف دانش زمانی (TKG) در ۳ اپوک تاریخی + شاخص‌های کمی"]
        I --> J3["بخش ۱۱ و ۱۵: جدول کامل متغیرها (همگام با بخش ۶) + جامعه یا مدل هدف"]
        I --> J4["بخش ۲۲: حجم نمونه همگام با فرمول ریاضی معتبر (کوکران و DEFF / چو و وانگ / معادله مید)"]
        I --> J5["بخش ۲۷ و ۲۸: متدولوژی استاندارد اجرایی و منابع ونکوور با ارقام معتبر"]
    end

    subgraph RemediationLoop ["۴. چرخه بسته داوری ۳-لایه و اصلاح جراحی تا ۲ راند (3-Layer Lean Critique Loop — Max 2 Rounds)"]
        J1 & J2 & J3 & J4 & J5 --> R1["Layer 1 Gate + 2 Sliced Critics + Python SRO (NIH 1-9)"]
        R1 --> R2{"آیا نیاز به اصلاح دارد؟<br>(Blocker > 0 یا نمره > 2.0)"}
        R2 -- "بله (نقص بحرانی یا ضعف ساختاری)" --> R3["Surgical Section Patcher<br>• پچ جراحی صرفاً بخش‌های معیوب<br>• اصلاح پیوسته تا سقف ۲ راند (MAX_REVISION_ROUNDS=2)"]
        R3 --> R1
        R2 -- "خیر (اجماع کامل نمادین)" --> DRAFT["تولید پیش‌نویس کامل ۲۸ بخشی<br>proposal.md"]
    end

    subgraph Stage2 ["۵. مرحله دوم: ۲ داور ایزوله برش‌خورده و ممیزی نهایی (Stage 2: 2 Parallel Sliced Critics & Release Gate)"]
        DRAFT --> CIT["ساب‌ایجنت ۳: ممیز استنادات و اعداد (Citation & Claim-Span Verifier)<br>• تطبیق تک‌تک استنادات [n] در بخش ۲ و ۳ با چکیده واقعی منبع در بخش ۲۸<br>• کشف هرگونه خطای انتساب (Citation Drift) یا عدد فاقد پشتوانه"]
        DRAFT --> BLIND["ساب‌ایجنت ۴: داور کور گرنت (Post-Draft Blind Adversarial Reviewer)<br>• مطالعه خط‌به‌خط فایل واقعی proposal.md در تمام ۲۸ بخش<br>• ممیزی تطابق بیولوژیک، اپیدمیولوژیک و آماری بین بخش‌های ۶، ۱۱، ۱۳، ۱۹، ۲۲ و ۲۷"]
        CIT & BLIND --> BCHECK{"تایید هر دو ساب‌ایجنت ممیز؟<br>(0 خطای علمی / 0 خطای استنادی)"}
        BCHECK -- "خیر (کشف خطای معنایی/استنادی - تا ۲ راند)" --> BPATCH["اصلاح جراحی PROPOSAL_SPEC.json و بازتولید"]
        BPATCH --> I
        BCHECK -- "بله (APPROVED_FUNDABLE)" --> L["Master Release Gate (۴۳ معیار کنترل کیفیت)"]
    end

    subgraph Artifacts ["۶. اسناد نهایی تولیدشده (Final Output Artifacts)"]
        L --> M1["proposal.docx (سند ورد با فرمول‌های بومی OMML)"]
        L --> M2["proposal.md (متن کامل ۲۸ بخشی)"]
        L --> M3["PROPOSAL_RESEARCH_DOSSIER (پلمپ پرونده شواهد)"]
        L --> M4["MOCK_GRANT_REVIEW & REVISION_AUDIT_TRAIL"]
    end
```

---

### EGM-Powered Academic Grant Study Section (Elephant-Goldfish Model Hybrid Architecture)

Version 13.0 incorporates Google's **Elephant-Goldfish Model (EGM)** into academic biomedical grant proposal drafting:
* **The Elephant (Deep-Context Drafting Engine):** Ingests comprehensive literature, user specifications, and methodological invariants to synthesize all 28 canonical Pajooheshyar sections with Native OMML math equations.
* **The Goldfish (3-Layer Lean Isolated Review):** Dispatches **2 parallel, stateless critics** with **zero prior conversation history** on sliced inputs (`CRITIC_SLICE_METHODOLOGY.json` and `CRITIC_SLICE_EVIDENCE.json`), backed by Layer 1 zero-token `deterministic_proposal_gate.py` and Layer 3 zero-token `sro_aggregator.py` (`MAX_REVISION_ROUNDS = 2`):
  1. `scientific-methodology-critic`: Audits Sections `1, 2, 4, 5, 6-10, 11-27` against `BIOSTATS_REPORT.json` and compact `PROPOSAL_SPEC.json`, returning Defect-Only English JSON.
  2. `claim-evidence-entailment-auditor`: Audits Sections `2, 3, 4, 28` against `EVIDENCE_CARDS.json` (`<= 6K` tokens), enforcing zero citation drift and exact PubMed metadata entailment.
  3. `sro_aggregator.py`: Zero-token Python SRO that deduplicates findings, enforces `MAX_REVISION_ROUNDS = 2`, and emits `REVISION_PATCH_PLAN.json` for surgical patching via `section_patcher.py`.
* **Two-Tier Hybrid Architecture:** Combines fast deterministic Python AST/regex linters (Tier 1: < 3 seconds) with deep cognitive subagent review (Tier 2).
* **Closed-Loop 2-Iteration Lean Remediation:** Recursively refines flawed drafts up to **2 surgical rounds** (`max_iterations = 2`, `MAX_REVISION_ROUNDS = 2`) until consensus is achieved with zero critical flaws.

---

### Multi-Domain Polymorphism: 9 Research Archetypes Matrix (v14.3.9)

Proposal-Nevisi is **100% topic- and domain-agnostic**, automatically adapting its 28-section schema, reporting guidelines, sample size formulas, and statistical models across **9 distinct biomedical research archetypes**:

| Research Archetype (`study_family`) | Target Population / Model | Reporting Guideline | Sample Size Formula (Sec 22) | Primary Statistical Analysis Plan (Sec 23) |
| :--- | :--- | :--- | :--- | :--- |
| **Health Systems & Policy** (`health_systems`) | Patient households, clinical registries, HIS data | WHO Guidelines / CHE / OOP | Cochran with Design Effect ($DEFF=1.5, n=642$) | Multivariable Logistic Regression (AOR), Kakwani Index (Stata/R) |
| **Observational Epidemiology** (`epidemiological`) | Population cohorts, community controls | STROBE Statement | Cochran Prevalence Formula ($n=428$) | Multivariable Logistic / Cox Proportional Hazards Regression (SPSS/R) |
| **Human Clinical Trial** (`clinical_rct`) | Eligible patient cohorts meeting criteria | CONSORT 2010 / ICH-GCP | Chow & Wang Superiority/Equivalence ($n=128$) | Intention-to-Treat (ITT), Mixed-Effects Models & ANCOVA |
| **In Vivo Animal Study** (`in_vivo`) | Standardized laboratory rodents | ARRIVE 2.0 Guidelines | Mead's Resource Equation ($E=N-B-T$) | Repeated Measures ANOVA, Kaplan-Meier / Log-Rank Survival |
| **In Vitro Laboratory** (`in_vitro`) | ATCC authenticated cell lines | OECD GCCP & MIQE | Mead's Equation ($E=19, B=2$) & Factorial G*Power | Two-Way Factorial ANOVA, Chou-Talalay Median-Effect & CI |
| **Diagnostic & Biomarker** (`diagnostic`) | Prospective clinical suspected cases | STARD 2015 Statement | Buderer Diagnostic Accuracy Formula | Sensitivity, Specificity, ROC-AUC Curve, Youden's Index |
| **Scoping Review / Evidence Mapping** (`scoping_review`) | Peer-reviewed literature corpus (PCC) | PRISMA-ScR / JBI | Saturation / Comprehensive Database Capture (No Cochran/Power Formula) | Descriptive Mapping, Evidence Gap Matrix & Narrative Charting |
| **Narrative Review** (`narrative_review`) | Peer-reviewed scientific literature | SANRA Quality Scale | Thematic Literature Saturation (No Parametric Sample Size) | Structured Narrative & Mechanistic Synthesis |
| **Usability & Digital Health** (`usability`) | Clinical end-users & UX evaluators | Nielsen Heuristics & SUS | Nielsen-Landauer Discovery Curve ($N \ge 5\text{--}15$) / SUS Cohort | SUS Composite Scoring (0–100), Task Completion & Heuristic Severity |

---

### Temporal Knowledge Graph & GraphRAG Synthesis Engine (Pillar 9 - v13.0)

To resolve **LLM context degradation, chronological forgetting, and citation hallucination**, Proposal-Nevisi integrates a native, zero-dependency `TemporalKnowledgeGraph` engine (`scripts/temporal_knowledge_graph.py`) inspired by Graphify and Litmaps:

1. **Three Historical Epochs:**
   - `FOUNDATIONAL_LANDMARK` ($\le 2018$): First-principles theoretical papers, seminal mathematical models, and cornerstone guidelines.
   - `INTERMEDIATE_VALIDATION` ($2019-2022$): Replication cohorts, method standardization, and intermediate clinical trials.
   - `CONTEMPORARY_FRONTIER` ($2023-2026$): State-of-the-art evidence, active clinical gaps, and current guidelines.
2. **Directed Chronological Citation Edges:** Tracks both forward citation propagation and backward intellectual lineage, strictly preventing chronological anachronisms.
3. **GraphRAG Synthesis Injection:** Automatically compiles a synthesized chronological narrative directly into Section 3 (Literature Review), ensuring historical depth and zero temporal drift.
4. **Exported Artifacts:** Produces `TEMPORAL_KNOWLEDGE_GRAPH.md` (interactive visual markdown summary) and `TEMPORAL_KNOWLEDGE_GRAPH.json` (computable graph with epoch node partitions).

---

### Benchmark Comparison: Frontier AI Deep Research & GitHub Scientific Skills

Full primary-source benchmark details are documented in [`docs/DEEP_RESEARCH_BENCHMARK_AND_SUBAGENT_ARCHITECTURE.md`](docs/DEEP_RESEARCH_BENCHMARK_AND_SUBAGENT_ARCHITECTURE.md).

| Architecture / Framework | Core Paradigm | Key Strength Adopted in `proposal-nevisi` |
| :--- | :--- | :--- |
| **Anthropic Claude Multi-Agent Research** | Lead Orchestrator + Parallel Subagents + Dedicated `CitationAgent` | 3-Layer Lean split: Zero-Token Deterministic Gate + 2 Parallel Zero-Context Critics + Zero-Token SRO Aggregator |
| **OpenAI ChatGPT (o3) Deep Research** | ReAct Browsing + Python Code Execution + Backtracking | Live multi-database retrieval + deterministic Python biostatistical & Crossref verification |
| **Perplexity Deep Research** | Iterative Query Decomposition + Multi-Hop Retrieval | 16-layer MeSH Boolean query expansion + negative search log (`0 hits` proof) |
| **FutureHouse `PaperQA2`** | Gather $\rightarrow$ RCS Score (0–10) $\rightarrow$ Quote-Grounded Cite | Quantitative passage & pathway extraction (`IC50`, doses, $p$-values) + `farsi_synthesis_summary` preservation |
| **Sakana AI `AI-Scientist-v2`** | Multi-Round Automated Peer Review + Reflexion | Closed-loop **2-iteration** lean 3-layer remediation (`MAX_REVISION_ROUNDS = 2`) |
| **Stanford `STORM` / `Co-STORM`** | Multi-Perspective Persona Questioning | 2-Critic Parallel Evaluation (Scientific Methodology + Claim-Evidence Entailment) + Zero-Token SRO |
| **K-Dense `claude-scientific-writer` & AIPOCH** | Structured IMRaD/Grant Templates + PICO/EQUATOR | 28-section Pajooheshyar completeness + ARRIVE 2.0 / MIQE / ToxRTool / Native Word OMML |

---

### 10-Pillar Adversarial Review Immunization Matrix (v14.3.9)

```mermaid
flowchart LR
    subgraph Flaws ["نقایص رصدشده در داوری‌های خارجی"]
        F1["لغزش ارقام انتهای DOI"]
        F2["خطای چک‌سام آمار جهانی GLOBOCAN"]
        F3["اعمال اشتباه RoB-2 بالینی روی سلول"]
        F4["خلط معادله مید با توان آماری (B=1)"]
        F5["جهش مستقیم به ترکیب چو-تالالای"]
        F6["محیط‌های کشت سلولی جنریک"]
        F7["ادعای گزاف کیهانی نوآوری"]
        F8["اکتفا به mRNA کاسپاز ۳ برای مرگ"]
        F9["برون‌یابی سلولی به سمیت بالینی"]
        F10["تعمیم یک رده سلولی به کل بیماری"]
    end

    subgraph Pillars ["۱۰ ستون ایمن‌سازی ساختاری در نسخه v14.3.9"]
        P1["استعلام زنده Crossref و تطابق عنوانی > 40%"]
        P2["ثبت دقیق ۲,۴۸۰,۳۰۱ ابتلا و ۱,۸۱۷,۱۷۲ مرگ (Bray 2024)"]
        P3["سنجش اختصاصی برون‌تن با ابزار ToxRTool / NTP OHAT"]
        P4["درجات آزادی بلوک B=2, E=19 + تحلیل توان فاکتوریل G*Power"]
        P5["پروتکل دو فازی: منحنی تک‌دارویی قبل از محاسبه CI"]
        P6["تطابق با شناسنامه رسمی ATCC (مانند F-12K / EMEM)"]
        P7["مقیدسازی ادعای نوآوری به استراتژی رسمی سرچ منفی (0 Hits)"]
        P8["سنجش کاسپاز ۳ فعال (Cleaved) و فلوسایتومتری Annexin V/PI"]
        P9["مهار برون‌یابی داده‌های برون‌تن به بالین بیمار"]
        P10["تبیین ناهمگونی ژنتیکی رده سلولی (وضعیت KRAS و p53)"]
    end

    F1 --> P1
    F2 --> P2
    F3 --> P3
    F4 --> P4
    F5 --> P5
    F6 --> P6
    F7 --> P7
    F8 --> P8
    F9 --> P9
    F10 --> P10
```

---

### Key Architectural Pillars in v14.3.9:

1. **Two-Loop Autonomous Cognitive Architecture:**
   - **Inner Optimization Loop (Research & Grounding):** Executes live literature discovery across PubMed and Europe PMC, retrieves full-text JATS XML, extracts verbatim grounded passages, detects cross-study contradictions, and immutably seals findings into `PROPOSAL_RESEARCH_DOSSIER.json` and `.md`.
   - **Outer Synthesis Loop (Proposal Drafting):** Synthesizes all 28 canonical sections required by Iranian biomedical universities (Pajooheshyar format), strictly bound to the sealed dossier without parametric memory hallucination.
2. **Methodology Research Subagent (`scripts/methodology_research_subagent.py`):**
   - **Anti-Chimera Protocol Engine:** Prevents the critical failure mode where AI stitches incompatible protocol details from disparate studies. Enforces cohesive protocols aligned with OECD GCCP (Good Cell Culture Practice), MIQE guidelines for RT-qPCR (mandating dual reference genes, e.g., GAPDH + ACTB), and photometric interference mitigation (Cell-Free Blank & 570/630 nm spectrophotometry for tetrazolium/MTT assays).
   - **Biostatistical Coherence ($E=19$):** Resolves degrees of freedom contradictions by enforcing Mead's Resource Equation ($E = N - T = 23 - 4 = 19 \in [10, 20]$) coupled with independent G*Power Factorial ANOVA power analysis ($1 - \beta = 85.2\%$).
3. **Live Crossref DOI Title Verification (`scripts/generic_reference_auditor.py`):**
   - Connects in real-time to `api.crossref.org/works/{doi}`.
   - Calculates title sequence similarity; if similarity < 40%, emits `CRITICAL_DOI_MISMATCH` and rejects drifted DOIs.
4. **100% Academic Persian Synthesis (`synthesize_findings_persian`):**
   - Eradicates raw English sentence leakage in Section 3 (Literature Review) by transforming biomedical actions (inhibition, apoptosis, ROS modulation, migration, viability) into high-register Persian scholarly prose.
5. **Adversarial Mock Grant Study Section (`scripts/mock_grant_review_panel.py`):**
   - **Reviewer 1 (Scientific Significance & Semantic Drift):** Audits model drift (ensuring unrelated tissue data is not attributed to target models), verifies updated GLOBOCAN 2022/2024 epidemiology (2,480,301 cases, 1,817,172 deaths), and mandates a formal negative Boolean search strategy log (`0 hits`) to substantiate novelty claims.
   - **Reviewer 2 (Methodology & Biostatistics):** Verifies replicate design (biological vs technical), sample size mathematical justification, cell-free blank interference controls, and 2-phase Chou-Talalay curves.
   - **Reviewer 3 (Bioethics & Biosafety):** Audits Iranian 31-Principle Biomedical Ethics Code and BSL-2 compliance.
6. **Native Word OMML Equations (`scripts/native_omml_math_engine.py`):**
   - Converts LaTeX formulas directly into Microsoft Word native Office Math Markup Language (`<m:oMath>`), eliminating raw LaTeX leakage in `.docx` files.
7. **Persian Medical Typography Linter (`scripts/persian_medical_typography_linter.py`):**
   - Strictly enforces Persian Zero-Width Non-Joiner (ZWNJ), Persian numerals in prose, and bilingual expansion for medical acronyms on first mention.
8. **3-Layer Lean Audit & Python SRO (`scripts/deterministic_proposal_gate.py`, `scripts/sro_aggregator.py`):**
   - Implements Layer 1 zero-token deterministic gate, Layer 2 two parallel sliced critics (`scientific-methodology-critic` & `claim-evidence-entailment-auditor`), and Layer 3 zero-token Python SRO up to 2 surgical rounds (`MAX_REVISION_ROUNDS = 2`).
9. **Temporal Knowledge Graph & GraphRAG Synthesis (`scripts/temporal_knowledge_graph.py`):**
   - Constructs a 3-epoch chronological knowledge graph ($\le 2018$, $2019-2022$, $2023-2026$) tracking directed citation lineages, eliminating literature hallucination, forgetting, and anachronisms.

---

### Quick Start / CLI Usage

Run the master autonomous research pipeline:

```powershell
uv run python scripts/run_research_pipeline.py --topic "Your Biomedical Research Topic in Persian" --keywords "Agent1, Agent2, Target Condition" --output-dir "./output"
```

#### Example Invocation:
```powershell
uv run python scripts/run_research_pipeline.py `
  --topic "مقایسه اثر همزمان فوکوئیدان با پمترکسد بر مهار رشد سلول‌های سرطان ریه" `
  --keywords "Fucoidan, Pemetrexed, Non-Small Cell Lung Carcinoma" `
  --study-family "in_vitro" `
  --output-dir "./output"
```

#### Generated Artifacts:
- `proposal.docx`: Publication-grade Microsoft Word proposal with native OMML formulas, styled tables, and zero duplicate headings.
- `proposal.md`: Complete 28-section Markdown proposal.
- `PROPOSAL_RESEARCH_DOSSIER.json` & `.md`: Sealed immutable evidence records with full-text passages and audit logs.
- `MOCK_GRANT_REVIEW_REPORT.md` & `.json`: Grant panel score and detailed critique.
- `REVISION_AUDIT_TRAIL.md` & `.json`: Closed-loop iterative surgical remediation audit trail across all reviewer rounds.
- `EQUATOR_COMPLIANCE_AUDIT.md` & `.json`: ARRIVE 2.0 / MIQE compliance scorecards.
- `RISK_OF_BIAS_MITIGATION_REPORT.md` & `.json`: ToxRTool / NTP OHAT / RoB-2 domain assessments.

---

<a name="master-release-gate-43-criteria"></a>
### Master Release Gate (43 Production Criteria)

The engine enforces 43 fail-closed release criteria before approving proposals:
1. Static analysis leakage audit: 0 hardcoded biological entities in core scripts (`test_hard_code_leakage.py`).
2. Single source of truth version synchronization (`VERSION`, `project_metadata.json`, `core_policies.py`).
3. Two-Loop Research Dossier immutability and pass/fail sealing.
4. 28 canonical Pajooheshyar section completeness.
5. Mandatory mathematical sample size formulas (Mead's Equation, Cohen's $d$, Cochran).
6. 100% Native OMML XML generation without raw LaTeX delimiter leakage.
7. 100% Vancouver citation re-indexing by appearance order.
8. Zero tolerance for orphaned claims or unreferenced citations.

---

<a name="unified-multi-tier-test-harness"></a>
### Unified Multi-Tier Test Harness

The engine includes **724+ active tests** passing (**100% Pass Rate**) verified dynamically via Python's `unittest` test discovery:

```powershell
uv run python tests/run_all_tests.py
```

- **Suite 1: Static Analysis Hard-Code Leakage Audit (`test_hard_code_leakage.py`)** - 42 tests verifying zero hardcoded entities.
- **Suite 2: Two-Loop Dossier & Master Pipeline Suite (`test_two_loop_dossier.py`)** - E2E verification of research dossier, epistemic auditor, and orchestrator.
- **Suite 3: Multi-Domain Generalization Suite (`test_generalization.py`)** - Validates across 12 distinct biomedical domains.
- **Suite 4: Adversarial Stress Scenarios & Negative Rejection Tests (`test_adversarial_scenarios.py`)** - 114 stress tests.
- **Suite 5: Mutation Testing Layer (`test_mutations.py`)** - 10 deliberate scientific defects with 100% kill score.
- **Suite 6: v11.4.1 Adversarial Immunization Suite (`test_v114_adversarial_immunization.py`)** - 11 tests verifying DOI Crossref verification, ToxRTool quality assessment, GLOBOCAN checksums, Mead degrees of freedom, and Chou-Talalay two-phase protocol.
- **Suite 7: Closed-Loop Iterative Remediation Suite (`test_iterative_remediation_engine.py`)** - 3 tests auditing surgical section patching, multi-round convergence, and fail-closed consensus gating.
- **Suite 8: Scientific Academic Humanizer & Persian Typography Engine Suite (`test_scientific_academic_humanizer.py`)** - 8 tests verifying `DataInvariantGate` fail-closed entity locking, 30+ Persian AI cliches eradication, and sentence length burstiness calibration ($\sigma \ge 8.0$).
- **Suite 9: Dossier Persistence & CLI Suite (`test_dossier_persistence_and_cli.py`)** - 3 tests verifying round-trip JSON serialization, CLI runner for mock grant reviews, and section patcher.
- **Suite 10: Cognitive Study Section & Academic Voice Suite (`test_v140_cognitive_study_section.py`)** - Audits the active 3-layer agent manifests, biostatistical verification script, and humanizer burstiness.
- **Suite 11: v14.2.0 Seven-Archetype Polymorphism & Forensic Suite (`test_v142_seven_archetypes_and_forensic_fixes.py`)** - 8 tests verifying all 7 archetypes + usability across all modules, fail-closed unknown handling, subheading immunity, 3-branch callouts, dynamic cover metadata, and MeSH `<= 3` block cap.
- **Additional Suites (50 `test_*.py` modules total):** Property invariants, strict schema audits (`additionalProperties: false`), EQUATOR compliance, RoB mitigation, OMML math engines, and typography linters.

---

<a name="فارسی"></a>
## مستندات فارسی (نسخه ۱۴.۳.۹)

پلتفرم **پروپوزال‌نویسی (`Proposal-Nevisi` نسخه ۱۴.۳.۹)** یک موتور خودکار، مبتنی بر شواهد واقعی (Evidence-Driven) و کاملاً مستقل از موضوع (Topic-Agnostic) برای پژوهش، داوری علمی و تدوین پروپوزال‌های علوم پزشکی در **۲۸ بخش رسمی سامانه پژوهشیار** است.

### روند گام‌به‌گام کار در `proposal-nevisi v14.3.9`
1. **تشخیص کهن‌الگو و پارامترهای طرح (`core_policies.py`):** انطباق خودکار با ۹ کهن‌الگوی پژوهشی (شامل `narrative_review` با چارچوب `SANRA` و `scoping_review` با `PRISMA-ScR/JBI`) بدون هیچ‌گونه پیش‌فرض‌گذاری نادرست.
2. **طراحی جستجوی دومسیره و پرتابل (`mesh_query_expander.py`):** ساخت کوئری‌های MeSH (سقف `<= 3` بلوک `AND`) همراه با مسیر مکمل دوبلوکی برای مقالات بنیادی علوم پایه، بررسی تقارن بلوک اول، تست شمول منطقی، سازگاری با Scopus/WoS و مهار سوگیری کدهای تجاری.
3. **پژوهش زنده و راستی‌آزمایی استنادها (`run_research_pipeline.py`):** استعلام برخط PubMed، Europe PMC، OpenAlex و Crossref، ساخت گراف استنادات و پرونده شواهد پلمپ‌شده (`PROPOSAL_RESEARCH_DOSSIER.json`).
4. **ممیزی بیواستاتیک و هم‌سنجی واحدها (`verify_biostatistics.py` و `generic_comparability_engine.py`):** بررسی فرمول حجم نمونه متناسب با کهن‌الگو و جلوگیری از مقایسه عددی واحدهای ناسازگار (مانند دوز جرمی در برابر تیتر ویروسی).
5. **نگارش، انسانی‌سازی و گیت‌های پسا-ویرایش (`ProposalReadinessGate`):** بررسی خودکار ترتیب یکنواخت ونکوور، فشرده‌سازی `[1-3]`، فرمت ۶ نویسنده اول و `Sentence case`، ادعاهای بدون منبع، هم‌خوانی اصطلاحات بین بخش‌ها (`verify_cross_section_consistency.py`)، لینتر جدول متغیرهای بخش ۱۱، تطابق زمانی و ساختاری (`بخش ۱۲ ↔ ۲۷`) و حذف تکرار عبارت درون‌جمله‌ای.
6. **داوری ۳-لایه چابک و کامپایل رسمی Word (`docx_builder.py`):** ممیزی لایه ۱ پایتونی + ۲ داور موازی برش‌خورده (`scientific-methodology-critic` و `claim-evidence-entailment-auditor`) + SRO پایتونی با سقف ۲ راند (تا آستانه $\le 2.0$) و تولید فایل `.docx` با جلد پویای «پیشنهاد طرح پژوهشی»، معادلات بومی OMML، پاک‌سازی بکتیک‌ها، حفظ نام‌های لاتین آکسان‌دار و رندر چپ‌به‌راست (`<w:bidi w:val="0"/>`) مراجع بخش ۲۸.

---

### راهنمای اجرای سریع (خط فرمان)

اجرای کامل پایپ‌لاین تحقیق، ادغام خروجی ساب‌ایجنت‌ها و نگارش پروپوزال:

```powershell
# ۱. اجرای کامل همراه با فایل مشخصات ساب‌ایجنت‌های مرحله اول (PROPOSAL_SPEC.json)
uv run python scripts/run_research_pipeline.py `
  --topic "بررسی اثر هم‌افزایی متفورمین و بربرین بر القای آپوپتوز در رده سلولی سرطان کولورکتال" `
  --keywords "Metformin, Berberine, Colorectal Neoplasms" `
  --spec-file "./output/PROPOSAL_SPEC.json" `
  --max-iterations 2 `
  --burstiness-target 8.5 `
  --output-dir "./output"

# ۲. بازتولید سریع و بازبینی در مرحله دوم بدون تکرار سرچ پاب‌مد (--reuse-dossier)
uv run python scripts/run_research_pipeline.py `
  --topic "بررسی اثر هم‌افزایی متفورمین و بربرین بر القای آپوپتوز در رده سلولی سرطان کولورکتال" `
  --spec-file "./output/PROPOSAL_SPEC.json" `
  --reuse-dossier `
  --output-dir "./output"

# ۳. ارزیابی مستقیم و مستقل فایل مارک‌داون با هیئت داوران گرنت (NIH 1-9)
uv run python scripts/mock_grant_review_panel.py "./output/proposal.md"

# ۴. کامپایل مستقیم فایل Word با فرمول‌های بومی OMML ریاضی
uv run python scripts/docx_builder.py "./output/proposal.md" "./output/proposal.docx"
```

#### اسناد خروجی تولیدشده در پوشه خروجی:
1. `proposal.docx`: فایل نهایی Word پروپوزال شامل ۲۸ بخش کامل پژوهشیار، فرمول‌های بومی OMML، جداول متغیرها و بدون هرگونه تکیه‌کلام هوش مصنوعی.
2. `proposal.md`: متن کامل پروپوزال به فرمت مارک‌داون یکپارچه.
3. `PROPOSAL_RESEARCH_DOSSIER.json` و `.md`: پرونده شواهد پلمپ‌شده شامل قطعات استخراج‌شده از متن کامل مقالات.
4. `MOCK_GRANT_REVIEW_REPORT.md` و `.json`: کارنامه داوری گرنت به سبک NIH.
5. `REVISION_AUDIT_TRAIL.md` و `.json`: کارنامه دورهای بازبینی و پچ‌های جراحی هیئت داوران تا سقف ۲ راند (`MAX_REVISION_ROUNDS = 2`).
6. `HUMANIZATION_AUDIT_REPORT.md` و `.json`: کارنامه ممیزی ضدتشخیص هوش مصنوعی، پالایش کلیشه‌ها و انحراف معیار طول جملات.
7. `EQUATOR_COMPLIANCE_AUDIT.md` و `.json`: کارنامه انطباق با گایدلاین‌های بین‌المللی پژوهش (ARRIVE, MIQE, GCCP).
8. `RISK_OF_BIAS_MITIGATION_REPORT.md` و `.json`: جدول جامع مهار سوگیری‌های مطالعاتی (ToxRTool / RoB-2 / SYRCLE).

---

### ۲۸ بخش رسمی سامانه پژوهشیار (وزارت بهداشت)

۱. **موضوع** (عنوان فارسی و انگلیسی پیشنهادی طرح)  
۲. **بیان مسئله** (Problem Statement تحلیلی با بار بیماری بین‌المللی/ملی و استعلام جستجوی منفی)  
۳. **مرور بر منابع** (پیشینه پژوهش با سنتز گراف دانش زمانی در ۳ دوره تاریخی و تحلیل نقادانه فارسی)  
۴. **اهمیت و ضرورت تحقیق** (توجیه علمی، بالینی، سیاست‌گذاری و اقتصادی)  
۵. **تعریف واژه‌ها (واژه‌های بولد و علمی که نیازمند توضیح هستند)** (تعاریف نظری و عملیاتی متغیرها و اصطلاحات کلیدی)  
۶. **اهداف جزئی** (اهداف اختصاصی مرحله‌ای و سنجش‌پذیر)  
۷. **اهداف کلی** (هدف غایی و تعیین‌کننده طرح)  
۸. **اهداف کاربردی** (کاربردهای ملموس در نظام سلامت، بالین و صنعت داروسازی)  
۹. **فرضیات و سوالات پژوهش** (فرضیه‌ها و پرسش‌های پژوهشی متناظر با اهداف)  
۱۰. **دستاوردها** (خروجی‌های دانشی، مقالات علمی، شواهد سیاستی یا دانش فنی)  
۱۱. **جدول متغیرها** (مستقل، وابسته، مداخله‌گر/مخدوش‌گر، نوع، مقیاس و نقش متدولوژیک)  
۱۲. **جدول زمان‌بندی و مراحل اجرا** (گانت چارت فازبندی‌شده زمانی)  
۱۳. **روش اجرا** (چارچوب کلی متدولوژی متناظر با گایدلاین‌های جهانی STROBE/CONSORT/ARRIVE/GCCP/WHO)  
۱۴. **نوع مطالعه** (نظام سلامت، مشاهده‌ای، کارآزمایی بالینی، مدل حیوانی، سلولی برون‌تن یا تشخیصی)  
۱۵. **جامعه مورد مطالعه** (جمعیت انسانی، بیماران، مدل حیوانی استاندارد یا رده سلولی احراز هویت شده)  
۱۶. **محل انجام مطالعه** (مراکز تحقیقاتی، بیمارستان‌ها، دانشگاه یا فیلد پژوهش)  
۱۷. **معیارهای ورود به مطالعه** (شرایط احراز نمونه‌ها، بیماران یا مدل‌ها)  
۱۸. **معیارهای خروج از مطالعه** (شرایط حذف، انصراف یا افت شاخص‌ها)  
۱۹. **ابزارهای گردآوری اطلاعات** (پرسشنامه‌های استاندارد، سامانه‌های اطلاعاتی HIS، کیت‌ها و تجهیزات آزمایشگاهی)  
۲۰. **تعیین اعتبار ابزار گردآوری** (روایی صوری، محتوایی، سازه و کالیبراسیون تجهیزات)  
۲۱. **تعیین پایایی / قابلیت اعتماد ابزار گردآوری** (پایایی، آلفای کرونباخ، قابلیت تکرارپذیری، پایایی آزمون-بازآزمون یا تکرارهای زیستی)  
۲۲. **حجم نمونه و روش محاسبه آن** (فرمول ریاضی استاندارد کوکران/چو و وانگ/معادله مید با توان آماری شفاف)  
۲۳. **روش تجزیه و تحلیل داده‌ها** (مدل‌های رگرسیون، ANOVA فاکتوریل، تحلیل بقا، مدل‌های برهم‌کنش و نرم‌افزارها)  
۲۴. **ملاحظات اخلاقی و کدهای اخلاق زیستی** (کد اخلاق، رضایت آگاهانه، محرمانگی داده‌ها و منشور ۳۱ گانه کشوری)  
۲۵. **نحوه رعایت نکات امنیتی و حفاظت پروژه** (سطح ایمنی زیستی BSL، مدیریت پسماند یا امنیت داده‌ها AES-256)  
۲۶. **مشکلات و محدودیت‌ها** (چالش‌های اجرایی، عوامل مخدوش‌گر، مرزهای تعمیم‌پذیری و راهکارهای مهار)  
۲۷. **روش انجام طرح، شیوه اجرایی مراحل طرح و چگونگی جمع‌آوری اطلاعات** (پروتکل گام‌به‌گام اجرایی و کنترل‌های روش)  
۲۸. **منابعی که استفاده شد (انگلیسی یا فارسی)** (فهرست کامل منابع بر اساس سبک ونکوور و به ترتیب ظهور در متن)

---

### وضعیت آزمون‌های کنترل کیفیت نرم‌افزاری

سیستم دارای **۷۲۴+ تست فعال** است که همگی با **۱۰۰٪ قبولی** پاس می‌شوند:

```powershell
uv run python tests/run_all_tests.py
```

- **تست ضد نشت و تعمیم‌پذیری کامل (`test_hard_code_leakage.py`):** صفر بودن کلمات سخت‌کدشده زیستی در ۴۲ آزمون استاتیک.
- **تست چرخه بسته داوری و اصلاح پیوسته (`test_iterative_remediation_engine.py`):** ۳ تست ممیزی پچ‌های جراحی، همگرایی نمره داوری و فیوز Fail-Closed.
- **تست ایمن‌سازی ده‌گانه داوری (`test_v114_adversarial_immunization.py`):** ۱۱ تست اعتبارسنجی ارقام DOI، ارزیابی ToxRTool، چک‌سام گلوبوکان و درجات آزادی مید.
- **تست پلمپ پرونده شواهد (`test_two_loop_dossier.py`):** بررسی تغییرناپذیری شواهد پس از پلمپ.
- **تست‌های خصمانه و جهش نرم‌افزاری (`test_adversarial_scenarios.py` و `test_mutations.py`):** کشتن ۱۰۰٪ جهش‌های عمدی در منطق بیولوژیک.
- **تست‌های هاردنینگ ستون‌های ۱ تا ۵ (`test_v91_hardening.py` و `test_v92_hardening.py`):** اعتبارسنجی گیت‌های ضد کیمرا، تداخل تترازولیوم، کنترل بلانک و عدم نشت لاتک.

---

## مجوز (License)
این پروژه تحت مجوز [MIT License](LICENSE) منتشر شده است.
