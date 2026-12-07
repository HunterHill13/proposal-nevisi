#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
biological_mechanism_adversarial_verifier.py - Universal Biological Mechanism & Mechanistic Chain Verifier
Proposal-Nevisi Engine v14.0 (Layer 1: Scientific Accuracy)

Operates across two rigorous tiers:
- Level A (Role Contradiction): Detects role inversions (e.g. Bcl-xL/Bcl-2 asserted as pro-apoptotic,
  or Bax/Bak as anti-apoptotic) against an authoritative, extensible molecular ontology.
- Level B (Contextual Mechanistic Inference): Deconstructs multi-step causal chains:
  [Agent A] -> [Molecular Target] -> [Cellular Process] -> [Interaction/Replication] -> [Phenotypic Endpoint]
  Validates evidence per edge, rejecting ungrounded causal leaps (e.g. asserting that Bcl-xL reduction
  automatically causes increased viral replication/oncolysis without direct co-culture proof).

100% General-Purpose: Zero hardcoded project subjects; uses an extensible ontology
of verified biological mechanisms and causal graph boundaries.
"""

import re
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

@dataclass
class MechanismCheckResult:
    status: str  # "VERIFIED" | "CONTRADICTED" | "UNVERIFIED" | "NOT_ESTABLISHED" | "HYPOTHETICAL"
    correction: Optional[str]
    confidence: float
    entity: Optional[str] = None
    canonical_role: Optional[str] = None
    asserted_role: Optional[str] = None
    context_section: Optional[str] = None
    scientific_rationale: Optional[str] = None
    inference_type: str = "DIRECT_ROLE_CHECK"  # "DIRECT_ROLE_CHECK" | "MULTI_STEP_INFERENCE"
    requires_llm_entailment_check: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "correction": self.correction,
            "confidence": self.confidence,
            "entity": self.entity,
            "canonical_role": self.canonical_role,
            "asserted_role": self.asserted_role,
            "context_section": self.context_section,
            "scientific_rationale": self.scientific_rationale,
            "inference_type": self.inference_type,
            "requires_llm_entailment_check": self.requires_llm_entailment_check,
        }

@dataclass
class MechanisticEdge:
    source: str
    target: str
    relation: str
    evidence_status: str  # "ESTABLISHED", "SUPPORTED_BY_DIRECT_STUDY", "SUPPORTED_BY_ANALOG", "HYPOTHETICAL", "UNSUPPORTED"
    confidence: float
    evidence_citation: Optional[str] = None
    notes: Optional[str] = None

@dataclass
class MechanisticChainAnalysis:
    chain_status: str  # "ESTABLISHED", "PARTIALLY_SUPPORTED", "HYPOTHETICAL_INFERENCE", "CONTRADICTED", "NOT_ESTABLISHED"
    edges: List[MechanisticEdge]
    unsupported_edges: List[MechanisticEdge]
    is_fully_established: bool
    scientific_summary_fa: str
    rationale: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "chain_status": self.chain_status,
            "edges": [
                {
                    "source": e.source, "target": e.target, "relation": e.relation,
                    "evidence_status": e.evidence_status, "confidence": e.confidence,
                    "citation": e.evidence_citation, "notes": e.notes
                }
                for e in self.edges
            ],
            "unsupported_edges_count": len(self.unsupported_edges),
            "is_fully_established": self.is_fully_established,
            "scientific_summary_fa": self.scientific_summary_fa,
            "rationale": self.rationale
        }


class BiologicalMechanismAdversarialVerifier:
    """Verifies biological mechanism claims and multi-step inference chains."""

    # Curated authoritative knowledge base of verified molecular mechanisms
    CANONICAL_KNOWLEDGE_BASE: Dict[str, Dict[str, Any]] = {
        # Anti-apoptotic proteins
        "bcl-xl": {
            "canonical_role": "anti-apoptotic",
            "primary_function": "INHIBIT_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis",
            "synonyms": ["bcl2l1", "bcl-x(l)", "bcl-x"],
            "expected_effects": {"apoptosis": "INHIBIT", "cell_survival": "PROMOTE", "momp": "INHIBIT"}
        },
        "bcl-2": {
            "canonical_role": "anti-apoptotic",
            "primary_function": "INHIBIT_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis",
            "synonyms": ["bcl2"],
            "expected_effects": {"apoptosis": "INHIBIT", "cell_survival": "PROMOTE", "momp": "INHIBIT"}
        },
        "mcl-1": {
            "canonical_role": "anti-apoptotic",
            "primary_function": "INHIBIT_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis",
            "synonyms": ["mcl1"],
            "expected_effects": {"apoptosis": "INHIBIT", "cell_survival": "PROMOTE", "momp": "INHIBIT"}
        },
        "survivin": {
            "canonical_role": "anti-apoptotic",
            "primary_function": "INHIBIT_APOPTOSIS",
            "pathway": "IAP Pathway",
            "synonyms": ["birc5"],
            "expected_effects": {"apoptosis": "INHIBIT", "caspase_activation": "INHIBIT", "cell_survival": "PROMOTE"}
        },
        "xiap": {
            "canonical_role": "anti-apoptotic",
            "primary_function": "INHIBIT_APOPTOSIS",
            "pathway": "IAP Pathway",
            "synonyms": ["birc4"],
            "expected_effects": {"apoptosis": "INHIBIT", "caspase_activation": "INHIBIT"}
        },

        # Pro-apoptotic pore formers and BH3-only proteins
        "bax": {
            "canonical_role": "pro-apoptotic",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis",
            "synonyms": ["bcl2l4"],
            "expected_effects": {"apoptosis": "PROMOTE", "momp": "PROMOTE", "cytochrome_c_release": "PROMOTE"}
        },
        "bak": {
            "canonical_role": "pro-apoptotic",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis",
            "synonyms": ["bak1"],
            "expected_effects": {"apoptosis": "PROMOTE", "momp": "PROMOTE", "cytochrome_c_release": "PROMOTE"}
        },
        "bad": {
            "canonical_role": "pro-apoptotic",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis (BH3-only)",
            "synonyms": ["bbcb"],
            "expected_effects": {"apoptosis": "PROMOTE", "bcl2_inhibition": "PROMOTE"}
        },
        "bim": {
            "canonical_role": "pro-apoptotic",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis (BH3-only)",
            "synonyms": ["bcl2l11"],
            "expected_effects": {"apoptosis": "PROMOTE"}
        },
        "puma": {
            "canonical_role": "pro-apoptotic",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis (BH3-only)",
            "synonyms": ["bbc3"],
            "expected_effects": {"apoptosis": "PROMOTE"}
        },
        "noxa": {
            "canonical_role": "pro-apoptotic",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis (BH3-only)",
            "synonyms": ["pmaip1"],
            "expected_effects": {"apoptosis": "PROMOTE"}
        },

        # Executioner & Initiator Caspases
        "caspase-3": {
            "canonical_role": "executioner_caspase",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Apoptosis Execution",
            "synonyms": ["casp3", "caspase 3"],
            "expected_effects": {"apoptosis": "PROMOTE", "parp_cleavage": "PROMOTE"}
        },
        "caspase-7": {
            "canonical_role": "executioner_caspase",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Apoptosis Execution",
            "synonyms": ["casp7", "caspase 7"],
            "expected_effects": {"apoptosis": "PROMOTE"}
        },
        "caspase-9": {
            "canonical_role": "initiator_caspase",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Intrinsic Apoptosis",
            "synonyms": ["casp9", "caspase 9"],
            "expected_effects": {"apoptosis": "PROMOTE", "caspase_3_activation": "PROMOTE"}
        },
        "caspase-8": {
            "canonical_role": "initiator_caspase",
            "primary_function": "PROMOTE_APOPTOSIS",
            "pathway": "Extrinsic Apoptosis",
            "synonyms": ["casp8", "caspase 8"],
            "expected_effects": {"apoptosis": "PROMOTE"}
        },

        # Tumor Suppressors & Cell Cycle Inhibitors
        "p53": {
            "canonical_role": "tumor_suppressor",
            "primary_function": "PROMOTE_APOPTOSIS_AND_ARREST",
            "pathway": "DNA Damage Response",
            "synonyms": ["tp53"],
            "expected_effects": {"apoptosis": "PROMOTE", "cell_cycle_arrest": "PROMOTE", "tumor_growth": "INHIBIT"}
        },
        "pten": {
            "canonical_role": "tumor_suppressor",
            "primary_function": "INHIBIT_SURVIVAL_PATHWAY",
            "pathway": "PI3K/AKT Regulation",
            "synonyms": ["phosphatase and tensin homolog"],
            "expected_effects": {"akt_activation": "INHIBIT", "tumor_growth": "INHIBIT", "cell_survival": "INHIBIT"}
        },
        "p21": {
            "canonical_role": "cell_cycle_inhibitor",
            "primary_function": "ARREST_CELL_CYCLE",
            "pathway": "CDK Inhibition",
            "synonyms": ["cdkn1a", "cip1", "waf1"],
            "expected_effects": {"cell_cycle_progression": "INHIBIT", "cell_cycle_arrest": "PROMOTE"}
        },
        "p27": {
            "canonical_role": "cell_cycle_inhibitor",
            "primary_function": "ARREST_CELL_CYCLE",
            "pathway": "CDK Inhibition",
            "synonyms": ["cdkn1b", "kip1"],
            "expected_effects": {"cell_cycle_progression": "INHIBIT", "cell_cycle_arrest": "PROMOTE"}
        },
        "rb": {
            "canonical_role": "tumor_suppressor",
            "primary_function": "ARREST_CELL_CYCLE",
            "pathway": "G1/S Checkpoint",
            "synonyms": ["rb1", "retinoblastoma"],
            "expected_effects": {"cell_cycle_progression": "INHIBIT", "e2f_activity": "INHIBIT"}
        },

        # Survival kinases & Cell Cycle Promoters
        "akt": {
            "canonical_role": "survival_kinase",
            "primary_function": "PROMOTE_CELL_SURVIVAL",
            "pathway": "PI3K/AKT Pathway",
            "synonyms": ["protein kinase b", "pkb", "akt1"],
            "expected_effects": {"cell_survival": "PROMOTE", "apoptosis": "INHIBIT", "bad_phosphorylation": "PROMOTE"}
        },
        "mtor": {
            "canonical_role": "cell_growth_promoter",
            "primary_function": "PROMOTE_CELL_GROWTH",
            "pathway": "mTOR Signaling",
            "synonyms": ["mechanistic target of rapamycin"],
            "expected_effects": {"cell_growth": "PROMOTE", "protein_synthesis": "PROMOTE", "autophagy": "INHIBIT"}
        },
        "cyclin d1": {
            "canonical_role": "cell_cycle_promoter",
            "primary_function": "PROMOTE_CELL_CYCLE",
            "pathway": "G1/S Transition",
            "synonyms": ["ccnd1"],
            "expected_effects": {"cell_cycle_progression": "PROMOTE", "g1_s_transition": "PROMOTE"}
        }
    }

    # Action direction keywords
    PROMOTE_KEYWORDS = [
        r'\bpromotes?\b', r'\binduces?\b', r'\bactivates?\b', r'\btriggers?\b',
        r'\benhances?\b', r'\bcauses?\b', r'\baccelerates?\b', r'\bstimulates?\b',
        r'\bmediates?\s+apoptosis\b', r'القا(?:ی)?', r'فعال‌?سازی', r'افزایش', r'تحریک', r'پیش‌?برد'
    ]

    INHIBIT_KEYWORDS = [
        r'\binhibits?\b', r'\binhibition\b', r'\bsuppresses?\b', r'\bsuppression\b', r'\bblocks?\b', r'\bprevents?\b',
        r'\battenuates?\b', r'\breduces?\b', r'\bdecreases?\b', r'مهار', r'کاهش', r'سرکوب', r'بلاک', r'جلوگیری'
    ]

    APOPTOSIS_KEYWORDS = [
        r'\bapoptosis\b', r'\bapoptotic\b', r'\bprogrammed\s+cell\s+death\b', r'آپوپتوز', r'مرگ\s+برنامه‌?ریزی‌?شده'
    ]

    # Redox & Oxidative Stress Patterns (v9.2 Pillar 4)
    REDOX_ROS_KEYWORDS = [
        r'\bros\b', r'\breactive\s+oxygen\s+species\b', r'\bh2o2\b', r'\bhydrogen\s+peroxide\b',
        r'\bsuperoxide\b', r'گونه‌های\s+فعال\s+اکسیژن', r'استرس\s+اکسیداتیو', r'رادیکال‌های\s+آزاد'
    ]

    ANTIOXIDANT_SCAVENGING_KEYWORDS = [
        r'\bantioxidant\b', r'\bscaveng(?:er|ing)\b', r'\banti-oxidant\b', r'\bquench(?:er|ing)\b',
        r'آنتی‌?اکسیدان', r'مهار\s+استرس\s+اکسیداتیو', r'پاک‌?سازی\s+رادیکال', r'کاهش\s+(?:ros|گونه‌های\s+فعال)'
    ]

    PRO_OXIDANT_INDUCTION_KEYWORDS = [
        r'\bpro-oxidant\b', r'\binduces?\s+ros\b', r'\belevat(?:es?|ing)\s+ros\b',
        r'\bgenerat(?:es?|ing)\s+ros\b', r'\baccumulat(?:es?|ion)\s+of\s+ros\b',
        r'القا(?:ی)?\s+ros', r'افزایش\s+ros', r'تولید\s+گونه‌های\s+فعال\s+اکسیژن', r'پرو-?اکسیدان'
    ]

    # Causal inference leap keywords (Level B)
    CAUSAL_LEAP_PATTERNS = [
        r'\b(?:therefore|thereby|thus|consequently|hence)\s+(?:increases?|enhances?|leads\s+to|causes?)\b',
        r'در\s+نتیجه\s+(?:باعث|منجر\s+به|افزایش)',
        r'بنابراین\s+(?:موجب|تکثیر|انکولیز)',
        r'\bleads\s+to\s+(?:increased\s+viral|enhanced\s+viral|productive\s+replication|oncolysis)\b'
    ]

    @classmethod
    def verify_biphasic_redox_polarity(
        cls,
        claim: str,
        model_type: Optional[str] = "cancer_in_vitro"
    ) -> Optional[MechanismCheckResult]:
        """Verifies biphasic redox polarity between oncology vs normal tissue cytoprotection.
        
        In transformed / cancer models:
        - Natural products / cytotoxic interventions exert antitumor activity via PRO-OXIDANT
          ROS elevation, mitochondrial damage, or apoptosis induction.
        - Asserting that a cytotoxic agent 'decreases ROS' or acts as an 'antioxidant' to kill cancer cells
          is a mechanistic paradox (antioxidant ROS reduction protects cancer cells against cytotoxic cell death).
        
        In normal tissue models:
        - Antioxidant ROS reduction is cytoprotective (reducing off-target chemotherapeutic toxicity).
        """
        claim_str = str(claim).strip()
        claim_lower = claim_str.lower()

        has_ros = any(re.search(pat, claim_lower) for pat in cls.REDOX_ROS_KEYWORDS)
        has_antioxidant = any(re.search(pat, claim_lower) for pat in cls.ANTIOXIDANT_SCAVENGING_KEYWORDS)
        has_pro_oxidant = any(re.search(pat, claim_lower) for pat in cls.PRO_OXIDANT_INDUCTION_KEYWORDS)

        if not (has_ros or has_antioxidant or has_pro_oxidant):
            return None

        # Determine if model context is oncology/cancer/transformed
        mt = str(model_type or "cancer_in_vitro").lower()
        is_normal_tissue = any(w in mt for w in ["normal", "healthy", "non-malignant", "سالم", "بافت نرمال", "cytoprotection"])
        malignancy_markers = ["cancer", "tumor", "tumour", "carcinoma", "malignant", "leukemia", "melanoma", "sarcoma", "glioma", "سرطان", "تومور", "بدخیم"]
        is_cancer_context = (not is_normal_tissue) and (any(k in mt for k in malignancy_markers) or any(k in claim_lower for k in malignancy_markers))

        _neg_re = re.compile(
            r"\b(?:not|no|never|did not|does not|failed to|without|neither|nor|unable to)\b|"
            r"(?:نمی[\s\u200c]*شود|نمی[\s\u200c]*کند|ندارد|بدون|فاقد|عدم)",
            re.IGNORECASE,
        )
        has_redox_negation = bool(_neg_re.search(claim_lower))

        if is_cancer_context and not has_redox_negation:
            asserts_ros_reduction = has_antioxidant or any(
                re.search(pat, claim_lower) for pat in [r'\b(?:decreases?|reduces?|suppresses?|lowers?)\s+ros\b', r'کاهش\s+ros', r'مهار\s+ros']
            )
            has_killing_intent = any(
                re.search(pat, claim_lower) for pat in cls.APOPTOSIS_KEYWORDS + [r'\bcytotoxic\b', r'\bdeath\b', r'\binhibit.*growth\b', r'مرگ', r'مهار\s+رشد', r'سیتوتوکسیک']
            )

            if asserts_ros_reduction and (has_killing_intent or has_ros):
                has_internal_paradox = has_antioxidant and any(
                    re.search(pat, claim_lower) for pat in [r'\b(?:increases?|elevates?|induces?)\s+ros\b', r'افزایش\s+ros']
                )
                correction = (
                    "هشدار بافت‌محور پارادوکس ردوکس در انکولوژی: کاهش گونه‌های فعال اکسیژن (ROS) در برخی مسیرهای سرطانی (مانند مهار NF-κB یا بقا) گزارش شده است، "
                    "اما در مدل‌های سیتوتوکسیک مبتنی بر استرس اکسیداتیو نیازمند تطبیق دقیق با شواهد مستقیم رده سلولی هدف است."
                )
                return MechanismCheckResult(
                    status="CONTRADICTED" if has_internal_paradox else "WARNING_REQUIRES_CONTEXT_CHECK",
                    correction=correction,
                    confidence=0.96 if has_internal_paradox else 0.72,
                    entity="ROS / Oxidative Stress",
                    canonical_role="context-dependent redox signaling in cancer",
                    asserted_role="antioxidant ROS reduction in cancer model",
                    scientific_rationale="ROS reduction in cancer cells can either suppress survival/metastasis pathways or blunt pro-oxidant cytotoxicity; requires direct cell-line verification.",
                    inference_type="BIPHASIC_REDOX_CHECK"
                )

            if has_pro_oxidant:
                return MechanismCheckResult(
                    status="VERIFIED",
                    correction=None,
                    confidence=0.95,
                    entity="ROS / Oxidative Stress",
                    canonical_role="pro-apoptotic pro-oxidant accumulation",
                    asserted_role="pro-oxidant ROS induction",
                    scientific_rationale="Pro-oxidant ROS accumulation aligns with cytotoxic apoptosis induction in malignant cell models.",
                    inference_type="BIPHASIC_REDOX_CHECK"
                )

        else:
            # Normal tissue model context
            if has_antioxidant:
                return MechanismCheckResult(
                    status="VERIFIED",
                    correction=None,
                    confidence=0.95,
                    entity="ROS / Oxidative Stress",
                    canonical_role="cytoprotection via free radical scavenging in normal tissue",
                    asserted_role="antioxidant cytoprotection",
                    scientific_rationale="Antioxidant ROS reduction provides authentic cytoprotection against toxic insult in normal non-malignant tissue.",
                    inference_type="BIPHASIC_REDOX_CHECK"
                )

        return None

    @classmethod
    def check(cls, claim: str, context_section: Optional[str] = None, model_context: Optional[str] = None) -> MechanismCheckResult:
        """
        Extracts molecular entities and asserted causal directions from claim text.
        Verifies Level A (Role Inversion) and Level B (Mechanistic Inference Leaps).
        """
        claim_str = str(claim).strip()
        claim_lower = claim_str.lower()

        # 1. Identify Target Entity in Claim
        detected_entity_key = None
        matched_kb_entry = None

        for key, entry in cls.CANONICAL_KNOWLEDGE_BASE.items():
            if re.search(r'\b' + re.escape(key) + r'\b', claim_lower):
                detected_entity_key = key
                matched_kb_entry = entry
                break
            for syn in entry.get("synonyms", []):
                if re.search(r'\b' + re.escape(syn) + r'\b', claim_lower):
                    detected_entity_key = key
                    matched_kb_entry = entry
                    break
            if detected_entity_key:
                break

        # Level B: Check for multi-step mechanistic causal leaps without direct proof
        has_causal_leap = any(re.search(pat, claim_lower) for pat in cls.CAUSAL_LEAP_PATTERNS)

        # Check Biphasic Redox Polarity Rule (v9.2 Pillar 4)
        redox_check = cls.verify_biphasic_redox_polarity(claim_str, model_type=model_context or "cancer_in_vitro")
        if redox_check is not None:
            if redox_check.status == "CONTRADICTED":
                redox_check.context_section = context_section
                return redox_check
            elif not detected_entity_key and not has_causal_leap:
                redox_check.context_section = context_section
                return redox_check

        if has_causal_leap:
            # Check if this asserts an ungrounded bridge between target modulation and viral replication/oncolysis
            if any(term in claim_lower for term in ["viral", "oncolysis", "replication", "ویروس", "تکثیر", "انکولیز"]):
                rationale = (
                    "LEVEL_B_MECHANISTIC_INFERENCE: استنتاج مکانیسمی چندمرحله‌ای شناسایی شد. "
                    "کاهش یا تغییر بیان یک پروتئین سلولی لزوماً اثبات‌کننده افزایش تکثیر یا انکولیز ویروس نیست؛ "
                    "این ادعا باید به عنوان یک فرضیه (Hypothesis) صورت‌بندی شود نه مکانیسم اثبات‌شده."
                )
                return MechanismCheckResult(
                    status="NOT_ESTABLISHED",
                    correction="این گزاره باید به صورت فرضیه مطرح شود نه حقیقت اثبات‌شده.",
                    confidence=0.90,
                    entity=detected_entity_key,
                    canonical_role=matched_kb_entry["canonical_role"] if matched_kb_entry else None,
                    asserted_role="mechanistic_causal_leap",
                    context_section=context_section,
                    scientific_rationale=rationale,
                    inference_type="MULTI_STEP_INFERENCE"
                )

        # If entity not found in structured ontology, return UNVERIFIED
        if not detected_entity_key or not matched_kb_entry:
            return MechanismCheckResult(
                status="UNVERIFIED",
                correction=None,
                confidence=0.0,
                entity=None,
                canonical_role=None,
                asserted_role=None,
                context_section=context_section,
                scientific_rationale="مولکول یا عامل بیولوژیک مورد ادعا در دانش‌نامه ساختاریافته مرجع موجود نیست؛ فاقد اعتبارسنجی قطعی.",
                inference_type="DIRECT_ROLE_CHECK"
            )

        # 2. Extract Asserted Direction regarding Apoptosis / Survival
        has_apoptosis_mention = any(re.search(pat, claim_lower) for pat in cls.APOPTOSIS_KEYWORDS)
        asserts_promotion = any(re.search(pat, claim_lower) for pat in cls.PROMOTE_KEYWORDS)
        asserts_inhibition = any(re.search(pat, claim_lower) for pat in cls.INHIBIT_KEYWORDS)

        canonical_role = matched_kb_entry["canonical_role"]
        expected_apoptosis_effect = matched_kb_entry["expected_effects"].get("apoptosis")

        # 3. Level A: Check for Role Inversion regarding Apoptosis (scoped ±5-word negation-aware)
        _neg_cue_pat = (
            r"(?:\b(?:not|no|never|did not|does not|failed to|without|neither|nor|unable to)\b"
            r"|نمی‌کند|نمیکند|نمی‌کنند|نمیکنند|ندارد|ندارند|فاقد|بدون|القا\s+نمی‌?کند|مهار\s+نمی‌?کند)"
        )
        _neg_re_local = re.compile(_neg_cue_pat, re.IGNORECASE)

        def _verb_is_negated(text: str, verb_patterns: List[str]) -> bool:
            for pat in verb_patterns:
                m = re.search(pat, text)
                if m:
                    before = text[:m.start()].split()[-5:]
                    after = text[m.end():].split()[:5]
                    window = " ".join(before + [m.group(0)] + after)
                    if _neg_re_local.search(window):
                        return True
            return False

        promo_negated = _verb_is_negated(claim_lower, cls.PROMOTE_KEYWORDS)
        inhib_negated = _verb_is_negated(claim_lower, cls.INHIBIT_KEYWORDS)
        if has_apoptosis_mention:
            # Case A: Entity is Anti-Apoptotic (expected INHIBIT), but claim asserts PROMOTE / INDUCE (unnegated)
            if expected_apoptosis_effect == "INHIBIT" and asserts_promotion and not promo_negated and not asserts_inhibition:
                correction = (
                    f"خطای وارونگی نقش بیولوژیک: پروتئین {detected_entity_key.upper()} یک عامل ضدآپوپتوز (anti-apoptotic) است "
                    f"که مانع از رخداد آپوپتوز و پرمه‌آبیلیزه شدن غشای میتوکندری (MOMP) می‌گردد، نه اینکه آپوپتوز را القا یا فعال کند."
                )
                return MechanismCheckResult(
                    status="CONTRADICTED",
                    correction=correction,
                    confidence=0.98,
                    entity=detected_entity_key,
                    canonical_role=canonical_role,
                    asserted_role="pro-apoptotic / induces apoptosis",
                    context_section=context_section,
                    scientific_rationale=f"Assertion '{claim_str}' contradicts canonical function of {detected_entity_key} ({canonical_role}).",
                    inference_type="DIRECT_ROLE_CHECK"
                )

            # Case B: Entity is Pro-Apoptotic (expected PROMOTE), but claim asserts INHIBIT (unnegated)
            if expected_apoptosis_effect == "PROMOTE" and asserts_inhibition and not inhib_negated and not asserts_promotion:
                correction = (
                    f"خطای وارونگی نقش بیولوژیک: پروتئین {detected_entity_key.upper()} یک عامل پیش‌آپوپتوز (pro-apoptotic) است "
                    f"که آپوپتوز را پیش می‌برد یا اجرا می‌کند، نه اینکه آپوپتوز را مهار کند."
                )
                return MechanismCheckResult(
                    status="CONTRADICTED",
                    correction=correction,
                    confidence=0.98,
                    entity=detected_entity_key,
                    canonical_role=canonical_role,
                    asserted_role="anti-apoptotic / inhibits apoptosis",
                    context_section=context_section,
                    scientific_rationale=f"Assertion '{claim_str}' contradicts canonical function of {detected_entity_key} ({canonical_role}).",
                    inference_type="DIRECT_ROLE_CHECK"
                )

            # Case C: Compatible claim (must also be unnegated)
            if not promo_negated and not inhib_negated and (
                (expected_apoptosis_effect == "INHIBIT" and asserts_inhibition) or
                (expected_apoptosis_effect == "PROMOTE" and asserts_promotion)
            ):
                return MechanismCheckResult(
                    status="VERIFIED",
                    correction=None,
                    confidence=0.95,
                    entity=detected_entity_key,
                    canonical_role=canonical_role,
                    asserted_role=f"consistent ({expected_apoptosis_effect.lower()} apoptosis)",
                    context_section=context_section,
                    scientific_rationale=f"Assertion aligns with canonical role: {detected_entity_key} acts as {canonical_role}.",
                    inference_type="DIRECT_ROLE_CHECK"
                )

        # 4. Multi-axis role checks (tumor suppressor / oncogene / autophagy)
        NEGATION_CUES = {
            "not", "no", "failed to", "did not", "does not", "without",
            "independent of", "lack of", "neither", "nor", "unable to",
        }
        has_negation = any(re.search(r"\b" + re.escape(cue) + r"\b", claim_lower) for cue in NEGATION_CUES)

        if not has_negation:
            # Tumor suppressor vs tumor growth promotion
            if "tumor_suppressor" in canonical_role.lower() or "tumor suppressor" in canonical_role.lower():
                if re.search(r"\b(promot|induc|activat|enhanc|driv)\w*\s+(?:tumor\s+growth|carcinogenesis|proliferation|metastasis)\b", claim_lower):
                    return MechanismCheckResult(
                        status="CONTRADICTED",
                        correction=f"خطای وارونگی نقش زیستی: {detected_entity_key.upper()} یک ژن سرکوبگر تومور (Tumor Suppressor) است و رشد تومور را مهار می‌کند، نه اینکه ترویج دهد.",
                        confidence=0.96,
                        entity=detected_entity_key,
                        canonical_role=canonical_role,
                        asserted_role="promotes tumor growth",
                        context_section=context_section,
                        scientific_rationale=f"Tumor suppressor {detected_entity_key} cannot be asserted to promote tumor growth.",
                        inference_type="DIRECT_ROLE_CHECK",
                    )
            # Autophagy inhibitor (e.g. mTOR) asserted to activate autophagy
            expected_auto = matched_kb_entry.get("expected_effects", {}).get("autophagy")
            if expected_auto == "INHIBIT" and re.search(r"\b(activat|induc|promot|enhanc)\w*\s+autophagy\b", claim_lower):
                return MechanismCheckResult(
                    status="CONTRADICTED",
                    correction=f"خطای وارونگی نقش زیستی: {detected_entity_key.upper()} مهارکننده اتوفاژی است و آن را فعال نمی‌کند.",
                    confidence=0.96,
                    entity=detected_entity_key,
                    canonical_role=canonical_role,
                    asserted_role="activates autophagy",
                    context_section=context_section,
                    scientific_rationale=f"{detected_entity_key} inhibits autophagy rather than activating it.",
                    inference_type="DIRECT_ROLE_CHECK",
                )

        # 5. Fail-Closed default when claim is outside explicit KB rules
        return MechanismCheckResult(
            status="UNVERIFIED_OUT_OF_SCOPE",
            correction=None,
            confidence=0.0,
            entity=detected_entity_key,
            canonical_role=canonical_role,
            asserted_role="out_of_scope_mechanism",
            context_section=context_section,
            scientific_rationale=f"Entity {detected_entity_key} found, but asserted mechanism is outside explicit KB rules; requires LLM entailment check.",
            inference_type="DIRECT_ROLE_CHECK",
            requires_llm_entailment_check=True,
        )

    @classmethod
    def verify_mechanistic_chain(
        cls,
        agent: str,
        target: str,
        cellular_process: str,
        interaction: Optional[str] = None,
        endpoint: Optional[str] = None,
        evidence_records: Optional[List[Dict[str, Any]]] = None,
        expected_direction: Optional[str] = None,
    ) -> MechanisticChainAnalysis:
        """
        Level B: Rigorously verifies each edge in a multi-step mechanistic causal chain:
        Edge 1: Agent -> Target (e.g. Agent_A -> Target_X suppression)
        Edge 2: Target -> Cellular Process (e.g. Target_X -> Mitochondrial permeability)
        Edge 3: Cellular Process -> Drug/Viral Interaction (e.g. Apoptosis threshold -> Interaction endpoint)
        Edge 4: Interaction -> Phenotypic Endpoint (e.g. Interaction -> Synergistic cytotoxicity)
        """
        records = evidence_records or []
        edges: List[MechanisticEdge] = []
        unsupported: List[MechanisticEdge] = []

        # Edge 1: Agent -> Target (require single-sentence, negation-free, directional evidence for ESTABLISHED)
        NEGATION_CUES = (
            "not", "no", "failed to", "did not", "does not", "without",
            "independent of", "lack of", "neither", "nor", "unable to",
        )
        _INHIBITORY_PREFIXES = ("inhibit", "suppress", "block", "downregulat")
        _ACTIVATING_PREFIXES = ("activat", "induc", "upregulat")
        exp_dir_norm = None
        if expected_direction:
            ed_l = expected_direction.strip().lower()
            if any(ed_l.startswith(p) for p in _INHIBITORY_PREFIXES) or ed_l in ("negative", "decrease", "down"):
                exp_dir_norm = "inhibit"
            elif any(ed_l.startswith(p) for p in _ACTIVATING_PREFIXES) or ed_l in ("positive", "increase", "up"):
                exp_dir_norm = "activate"

        e1_status = "UNSUPPORTED"
        e1_conf = 0.0
        e1_cit = None
        e1_relation = "modulates_expression_or_activity"
        seen_polarities: set = set()
        has_contradiction = False
        ag_l = agent.lower()
        tg_l = target.lower()
        for r in records:
            txt = (str(r.get("title", "")) + ". " + str(r.get("abstract", ""))).lower()
            if ag_l in txt and tg_l in txt:
                e1_cit = r.get("source_id") or r.get("pmid")
                # Check sentence-level co-occurrence, negation-free 5-word window, and directional verb
                sentences = re.split(r"(?<=[.!?])\s+", txt)
                matched_sentence = False
                for sent in sentences:
                    if ag_l in sent and tg_l in sent:
                        neg_pattern = re.compile(r"\b(?:" + "|".join(re.escape(c) for c in NEGATION_CUES) + r")\b", re.IGNORECASE)
                        active_dir = re.search(rf"\b{re.escape(ag_l)}\b.*?\b((?:inhibit|suppress|block|downregulat|modulat|activat|induc|upregulat)\w*)\b.*?\b{re.escape(tg_l)}\b", sent)
                        passive_dir = re.search(rf"\b{re.escape(tg_l)}\b.*?\b(?:was|were|is|are|be|been)\b.*?\b((?:inhibited|suppressed|blocked|downregulated|modulated|activated|induced|upregulated))\s+by\s+{re.escape(ag_l)}\b", sent)
                        dir_match = active_dir or passive_dir
                        if dir_match:
                            verb_l = dir_match.group(1).lower()
                            if any(verb_l.startswith(p) for p in _INHIBITORY_PREFIXES):
                                verb_polarity = "inhibit"
                            elif any(verb_l.startswith(p) for p in _ACTIVATING_PREFIXES):
                                verb_polarity = "activate"
                            else:
                                verb_polarity = "modulate"

                            verb_pos = dir_match.start(1)
                            words_before = sent[:verb_pos].split()[-5:]
                            words_after = sent[dir_match.end(1):dir_match.end()].split()[:5]
                            local_window = " ".join(words_before + [dir_match.group(1)] + words_after)
                            if neg_pattern.search(local_window):
                                e1_status = "CONTRADICTED_OR_NEGATED"
                                e1_conf = 0.0
                                has_contradiction = True
                                matched_sentence = True
                                break

                            if verb_polarity in ("inhibit", "activate"):
                                seen_polarities.add(verb_polarity)

                            if exp_dir_norm and verb_polarity in ("inhibit", "activate") and verb_polarity != exp_dir_norm:
                                e1_status = "POLARITY_MISMATCH"
                                e1_conf = 0.0
                                has_contradiction = True
                                matched_sentence = True
                                break

                            if len(seen_polarities) > 1:
                                e1_status = "POLARITY_CONFLICT"
                                e1_conf = 0.0
                                has_contradiction = True
                                matched_sentence = True
                                break

                            if not has_contradiction:
                                e1_status = "ESTABLISHED"
                                e1_conf = 0.90
                                if verb_polarity == "inhibit":
                                    e1_relation = "inhibits_expression_or_activity"
                                elif verb_polarity == "activate":
                                    e1_relation = "activates_expression_or_activity"
                            matched_sentence = True
                            break
                        elif neg_pattern.search(sent):
                            e1_status = "CONTRADICTED_OR_NEGATED"
                            e1_conf = 0.0
                            has_contradiction = True
                            matched_sentence = True
                            break
                if not matched_sentence and e1_status == "UNSUPPORTED":
                    e1_status = "COOCCURRENCE_ONLY_UNVERIFIED"
                    e1_conf = 0.25
                if has_contradiction:
                    break

        e1 = MechanisticEdge(
            source=agent,
            target=target,
            relation=e1_relation,
            evidence_status=e1_status,
            confidence=e1_conf,
            evidence_citation=e1_cit,
            notes="Direct pharmacological effect on target"
        )
        edges.append(e1)
        if e1_status != "ESTABLISHED":
            unsupported.append(e1)

        # Edge 2: Target -> Cellular Process (Canonical biological function)
        target_key = target.lower()
        kb_entry = cls.CANONICAL_KNOWLEDGE_BASE.get(target_key)
        proc_l = cellular_process.lower()
        proc_matched = False
        if kb_entry:
            expected_effects = kb_entry.get("expected_effects", {})
            proc_matched = any(k.lower() in proc_l or proc_l in k.lower() for k in expected_effects.keys())
        if kb_entry is None:
            e2_status = "UNVERIFIED_TARGET"
        elif proc_matched:
            e2_status = "ESTABLISHED"
        else:
            e2_status = "SUPPORTED_BY_ANALOG"
        e2 = MechanisticEdge(
            source=target,
            target=cellular_process,
            relation="canonical_cellular_regulation",
            evidence_status=e2_status,
            confidence=0.95 if e2_status == "ESTABLISHED" else (0.70 if e2_status == "SUPPORTED_BY_ANALOG" else 0.0),
            notes=f"Pathway: {kb_entry.get('pathway') if kb_entry else 'Unknown/Unverified Target'}"
        )
        edges.append(e2)
        if e2_status == "UNVERIFIED_TARGET":
            unsupported.append(e2)

        # Edge 3: Cellular Process -> Interaction / Viral Replication (require single-sentence co-occurrence without negation)
        if interaction:
            e3_supported = False
            e3_cit = None
            neg_e3_re = re.compile(r"\b(?:" + "|".join(re.escape(c) for c in NEGATION_CUES) + r")\b", re.IGNORECASE)
            for r in records:
                txt = (str(r.get("title", "")) + ". " + str(r.get("abstract", ""))).lower()
                for sent in re.split(r"(?<=[.!?])\s+", txt):
                    if (cellular_process.lower() in sent or target.lower() in sent) and (
                        interaction.lower() in sent
                        or any(w in sent for w in ["synerg", "combin", "interaction", "potentiate", "sensitize", "virus", "viral", "replication", "titer", "oncoly"])
                    ) and not neg_e3_re.search(sent):
                        e3_supported = True
                        e3_cit = r.get("source_id") or r.get("pmid")
                        break
                if e3_supported:
                    break

            e3 = MechanisticEdge(
                source=cellular_process,
                target=interaction,
                relation="facilitates_or_potentiates_interaction",
                evidence_status="SUPPORTED_BY_DIRECT_STUDY" if e3_supported else "HYPOTHETICAL",
                confidence=0.85 if e3_supported else 0.40,
                evidence_citation=e3_cit,
                notes="Bridge between host cellular process and viral/drug oncolysis"
            )
            edges.append(e3)
            if not e3_supported:
                unsupported.append(e3)

        # Edge 4: Interaction -> Phenotypic Endpoint
        if endpoint:
            e4_status = "SUPPORTED_BY_DIRECT_STUDY" if (len(unsupported) == 0 and len(records) > 0) else "HYPOTHETICAL"
            e4 = MechanisticEdge(
                source=interaction or cellular_process,
                target=endpoint,
                relation="results_in_phenotypic_change",
                evidence_status=e4_status,
                confidence=0.85 if e4_status == "SUPPORTED_BY_DIRECT_STUDY" else 0.45,
                notes="Terminal phenotypic manifestation"
            )
            edges.append(e4)
            if e4_status == "HYPOTHETICAL":
                unsupported.append(e4)

        is_fully_established = (len(unsupported) == 0)
        if is_fully_established:
            status = "ESTABLISHED"
            summary_fa = "تمامی یال‌های زنجیره مکانیسمی دارای شواهد مستقیم و اعتبار تجربی می‌باشند."
            rationale = "Full mechanistic chain grounded in published evidence."
        elif len(unsupported) == len(edges):
            status = "NOT_ESTABLISHED"
            summary_fa = "زنجیره مکانیسمی فاقد شواهد پشتیبان بوده و کاملاً فرضی است."
            rationale = "Entire mechanistic chain lacks empirical evidence."
        else:
            status = "HYPOTHETICAL_INFERENCE"
            summary_fa = (
                f"زنجیره مکانیسمی دارای {len(unsupported)} گسست تجربی است؛ "
                f"بخش‌هایی از زنجیره بر پایه فرضیات منطقی شکل گرفته و نمی‌تواند به عنوان مکانیسم اثبات‌شده قطعی ارائه گردد."
            )
            rationale = f"Chain contains {len(unsupported)} unverified inferential leaps."

        return MechanisticChainAnalysis(
            chain_status=status,
            edges=edges,
            unsupported_edges=unsupported,
            is_fully_established=is_fully_established,
            scientific_summary_fa=summary_fa,
            rationale=rationale
        )


biological_mechanism_adversarial_verifier = BiologicalMechanismAdversarialVerifier
