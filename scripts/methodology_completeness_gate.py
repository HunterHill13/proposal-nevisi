#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
methodology_completeness_gate.py - Pajooheshyar 28-Section Completeness & Sample Size Methodology Gate
Proposal-Nevisi Engine v14.0 (Layer 2: Structural Compliance)

Enforces:
1. 28 Mandatory Sections of the official Iranian Biomedical Research Information System (Pajooheshyar).
2. Deep Sample Size Methodology Evaluation:
   - Evaluates primary endpoint, experimental unit, effect size, variance/SD, alpha, power, design.
   - If inputs are insufficient, does NOT generate a fictitious formula; emits SAMPLE_SIZE_STATUS = INSUFFICIENT_INPUTS
     and lists missing_inputs.
3. Biological vs Technical Replicates Enforcer:
   - Strictly distinguishes biological replicates (independent experimental units) from technical replicates
     (pipetting/assay triplicates).
   - Prevents pseudo-replication fallacy (4 biological x 3 technical is n = 4, NEVER n = 12).
   - Flags REPLICATION_STRUCTURE_UNDEFINED if experimental unit is ambiguous.

100% General-Purpose: Zero hardcoded project subjects.
"""

import re
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field

from core_policies import SECTION_SPECS, parse_proposal_sections

REQUIRED_SECTIONS_28 = [SECTION_SPECS[i].fa_title for i in sorted(SECTION_SPECS.keys())]
PAJOOHESHYAR_28_SECTIONS = REQUIRED_SECTIONS_28

SAMPLE_SIZE_FORMULA_PATTERNS = [
    r'\\frac',
    r'Z_\{?1',
    r'[nN]\s*=',
    r'Mead',
    r'E\s*=\s*N\s*-\s*B\s*-\s*T',
    r'resource equation',
    r'Festing|ARRIVE|Chow|کوکران|کوهن|مید|پوکاک',
    r'تکرار.*(بیولوژیک|مستقل|آزمایشگاهی)',
    r'(biological|independent)\s+replicate',
    r'\bBuderer\b',
    r'\bPRISMA(?:-ScR)?\b',
    r'\bJBI\b',
    r'اشباع\s+شواهد',
    r'اشباع\s+مفهومی',
    r'\bSANRA\b',
    r'مرور\s+روای(?:تی|ی)',
    r'(?:evidence|search)\s+saturation',
    r'Nielsen(?:-Landauer)?',
    r'1\s*-\s*\(1\s*-\s*L\)',
]

@dataclass
class SampleSizeEvaluation:
    status: str  # "ADEQUATE", "INSUFFICIENT_INPUTS", "REPLICATION_STRUCTURE_UNDEFINED", "RECOMMENDED_FORMULA_AVAILABLE"
    can_proceed: bool
    missing_inputs: List[str] = field(default_factory=list)
    experimental_unit: Optional[str] = None
    biological_replicates: Optional[int] = None
    technical_replicates: Optional[int] = None
    total_independent_n: Optional[int] = None
    recommended_formula: Optional[str] = None
    methodological_rationale_fa: str = ""
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "can_proceed": self.can_proceed,
            "missing_inputs": self.missing_inputs,
            "experimental_unit": self.experimental_unit,
            "biological_replicates": self.biological_replicates,
            "technical_replicates": self.technical_replicates,
            "total_independent_n": self.total_independent_n,
            "recommended_formula": self.recommended_formula,
            "methodological_rationale_fa": self.methodological_rationale_fa,
            "warnings": self.warnings
        }

@dataclass
class CompletenessGateResult:
    is_complete: bool
    can_proceed: bool
    missing_sections: List[str] = field(default_factory=list)
    sections_needing_formula: List[str] = field(default_factory=list)
    present_sections: List[str] = field(default_factory=list)
    sample_size_evaluation: Optional[SampleSizeEvaluation] = None
    total_required: int = 28
    compliance_score: float = 0.0
    detailed_status: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_complete": self.is_complete,
            "can_proceed": self.can_proceed,
            "missing_sections": self.missing_sections,
            "sections_needing_formula": self.sections_needing_formula,
            "present_sections": self.present_sections,
            "sample_size_evaluation": self.sample_size_evaluation.to_dict() if self.sample_size_evaluation else None,
            "total_required": self.total_required,
            "compliance_score": self.compliance_score,
            "detailed_status": self.detailed_status
        }


class MethodologyCompletenessGate:
    """Validates 28-section Pajooheshyar completeness, sample size rigor, and replicate structures."""

    @classmethod
    def evaluate_sample_size_inputs(
        cls,
        study_design: str = "in_vitro",
        primary_endpoint: Optional[str] = None,
        experimental_unit: Optional[str] = None,
        effect_size: Optional[float] = None,
        variance_or_sd: Optional[float] = None,
        alpha: Optional[float] = 0.05,
        power: Optional[float] = 0.80,
        groups_count: int = 4,
        biological_replicates: Optional[int] = None,
        technical_replicates: Optional[int] = None
    ) -> SampleSizeEvaluation:
        """
        Evaluates the epistemic adequacy of sample size parameters.
        Does NOT invent formulas when inputs are missing.
        Strictly enforces distinction between biological and technical replicates.
        """
        missing = []
        warnings = []

        if not primary_endpoint:
            missing.append("primary_endpoint")

        if not experimental_unit:
            missing.append("experimental_unit")
            warnings.append("REPLICATION_STRUCTURE_UNDEFINED: واحد آزمایشی مستقل (Experimental Unit) مشخص نشده است.")

        # Replicate pseudo-replication check
        if biological_replicates is not None and technical_replicates is not None:
            if technical_replicates > 1:
                warnings.append(
                    f"PSEUDO_REPLICATION_GUARD: تعداد {biological_replicates} تکرار بیولوژیک مستقل همراه با "
                    f"{technical_replicates} تکرار تکنیکی (فنی) تعریف شده است. "
                    f"حجم نمونه مستقل n = {biological_replicates} است و تکرارهای فنی نباید به عنوان درجات آزادی مستقل در آزمون فرض وارد شوند."
                )
            independent_n = biological_replicates
        elif biological_replicates is not None:
            independent_n = biological_replicates
        else:
            independent_n = None
            missing.append("biological_replicates")

        # Parametric input check
        has_power_params = (effect_size is not None and variance_or_sd is not None and alpha is not None and power is not None)

        if not has_power_params:
            if effect_size is None:
                missing.append("effect_size")
            if variance_or_sd is None:
                missing.append("variance_or_sd")

            # In exploratory in vitro/in vivo studies where effect size is unknown:
            if study_design in ["in_vitro", "in_vivo"]:
                rationale_fa = (
                    "وضعیت: INSUFFICIENT_INPUTS برای توان‌آزمایی پارامتریک سنتی. "
                    "به دلیل ماهیت اکتشافی (Exploratory) و فقدان مطالعات قبلی با اندازه اثر مشخص، "
                    "محاسبه بر مبنای حداقل تکرار بیولوژیک مستقل استاندارد (حداقل ۳ الی ۴ تکرار مستقل در روزهای مجزا) "
                    "یا رابطه تخصیص منابع مید (Mead's Resource Equation: E = N - B - T) صورت می‌پذیرد."
                )
                rec_formula = "E = N - B - T (10 <= E <= 20) یا حداقل n = 3-4 تکرار بیولوژیک مستقل"
            else:
                rationale_fa = (
                    "وضعیت: INSUFFICIENT_INPUTS. داده‌های کافی برای محاسبه اندازه نمونه (اندازه اثر و واریانس) وجود ندارد. "
                    "فرمول جعلی تولید نمی‌شود؛ داده‌های پایلوت برای تخمین Cohen's d الزامی است."
                )
                rec_formula = None

            return SampleSizeEvaluation(
                status="INSUFFICIENT_INPUTS",
                can_proceed=(independent_n is not None and independent_n >= 3),
                missing_inputs=missing,
                experimental_unit=experimental_unit,
                biological_replicates=biological_replicates,
                technical_replicates=technical_replicates,
                total_independent_n=independent_n,
                recommended_formula=rec_formula,
                methodological_rationale_fa=rationale_fa,
                warnings=warnings
            )

        # Full parametric inputs available
        formula_str = r"n = \frac{2(Z_{1-\alpha/2} + Z_{1-\beta})^2 \cdot \sigma^2}{\Delta^2}"
        rationale_fa = f"محاسبه بر مبنای توان آماری {int(power*100)}٪ و آلفای {alpha} با اندازه اثر {effect_size} انجام شد."

        return SampleSizeEvaluation(
            status="ADEQUATE",
            can_proceed=True,
            missing_inputs=[],
            experimental_unit=experimental_unit,
            biological_replicates=biological_replicates,
            technical_replicates=technical_replicates,
            total_independent_n=independent_n,
            recommended_formula=formula_str,
            methodological_rationale_fa=rationale_fa,
            warnings=warnings
        )

    @classmethod
    def _extract_sections_from_dict(cls, data: Dict[str, Any]) -> Dict[str, str]:
        parsed = parse_proposal_sections(data)
        extracted: Dict[str, str] = {
            SECTION_SPECS[sid].fa_title: body
            for sid, body in parsed.items()
            if sid in SECTION_SPECS
        }
        for sid, spec in SECTION_SPECS.items():
            fa = spec.fa_title
            if fa in extracted and extracted[fa]:
                continue
            if fa in data:
                extracted[fa] = str(data[fa])
                continue
            for pat in getattr(spec, "patterns", []):
                for key, val in data.items():
                    if isinstance(key, str) and re.search(pat, key, re.IGNORECASE):
                        extracted[fa] = str(val)
                        break
                if fa in extracted:
                    break

        legacy_aliases = {
            11: ["variable_table", "variables", "جدول متغیرها", "جدول_متغیرها"],
            12: ["timeline", "timeline_table", "جدول زمانبندی", "جدول_زمانبندی"],
            22: ["sample_size_calculation", "sample_size", "حجم نمونه", "حجم_نمونه"],
            28: ["references", "studies", "منابع", "فهرست منابع", "فهرست_منابع"],
        }
        for sid, keys in legacy_aliases.items():
            fa = SECTION_SPECS[sid].fa_title
            if fa not in extracted:
                for k in keys:
                    if k in data:
                        val = data[k]
                        extracted[fa] = val.get("formula", "") if isinstance(val, dict) else str(val)
                        break
        return extracted

    @classmethod
    def _extract_sections_from_markdown(cls, md_text: str) -> Dict[str, str]:
        from core_policies import normalize_digits_to_ascii
        parsed = parse_proposal_sections(md_text)
        # Support 14-section layout subsections (### 13-1 .. ### 13-14)
        sub_matches = list(re.finditer(
            r'(?m)^#{2,4}\s*(?:(?:بخش|Section)\s+)?(?:13|۱۳)[.\-–—]([0-9]+|[\u06F0-\u06F9]+)(?:[.:\s\-]+.*)?$',
            md_text,
            re.IGNORECASE,
        ))
        for i, m in enumerate(sub_matches):
            sub_val = int(normalize_digits_to_ascii(m.group(1)))
            if 1 <= sub_val <= 14:
                end_pos = sub_matches[i + 1].start() if i + 1 < len(sub_matches) else len(md_text)
                body = md_text[m.end():end_pos].strip()
                # Stop at next top-level ## heading if any
                next_h2 = re.search(r'(?m)^#{1,2}(?!#)\s+', body)
                if next_h2:
                    body = body[:next_h2.start()].strip()
                parsed[13 + sub_val] = body
        is_genuine_14 = bool(
            sub_matches
            or re.search(r'(?:^|\n)##?\s*(?:14|۱۴)[\.\-:]?\s*(?:منابع|فهرست\s*منابع|references)', md_text, re.IGNORECASE)
        )
        if parsed and max(parsed.keys()) <= 14 and is_genuine_14:
            s13 = parsed.get(13, "")
            for sec_idx in range(15, 28):
                if sec_idx not in parsed:
                    parsed[sec_idx] = s13
            if 28 not in parsed and 14 in parsed:
                parsed[28] = parsed[14]
        return {
            SECTION_SPECS[sid].fa_title: body
            for sid, body in parsed.items()
            if sid in SECTION_SPECS
        }

    @classmethod
    def validate(cls, proposal_input: Union[Dict[str, Any], str]) -> CompletenessGateResult:
        """
        Validates presence and adequacy of all 28 Pajooheshyar sections via core_policies SSOT.
        """
        if isinstance(proposal_input, dict):
            extracted = cls._extract_sections_from_dict(proposal_input)
        else:
            extracted = cls._extract_sections_from_markdown(str(proposal_input))

        missing = []
        needing_substance = []
        present = []
        details = {}

        for req_sec in REQUIRED_SECTIONS_28:
            content = extracted.get(req_sec)

            # Check presence
            if not content or len(str(content).strip()) == 0:
                missing.append(req_sec)
                details[req_sec] = "MISSING"
                continue

            content_str = str(content).strip()

            # Specific check for Sample Size Section (Section 22)
            if req_sec == SECTION_SPECS[22].fa_title:
                has_formula = any(re.search(pat, content_str, re.IGNORECASE) for pat in SAMPLE_SIZE_FORMULA_PATTERNS)
                if not has_formula:
                    needing_substance.append(req_sec)
                    details[req_sec] = "MISSING_MATHEMATICAL_FORMULA_OR_DESIGN_JUSTIFICATION"
                    continue
                else:
                    present.append(req_sec)
                    details[req_sec] = "PRESENT_METHODOLOGICALLY_EVALUATED"
                    continue

            present.append(req_sec)
            details[req_sec] = "PRESENT"

        is_complete = (len(missing) == 0 and len(needing_substance) == 0)
        can_proceed = is_complete
        score = round((len(present) / len(REQUIRED_SECTIONS_28)) * 100, 1)

        return CompletenessGateResult(
            is_complete=is_complete,
            can_proceed=can_proceed,
            missing_sections=missing,
            sections_needing_formula=needing_substance,
            present_sections=present,
            total_required=len(REQUIRED_SECTIONS_28),
            compliance_score=score,
            detailed_status=details
        )
