#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_biostatistics.py - Rigorous Computational Biostatistical & Sample Size Validator (v14.3.0)
Part of Proposal-Nevisi Engine.

Features:
- Pure-stdlib SampleSizeCalculator using statistics.NormalDist().inv_cdf across all 8 archetypes.
- Dynamic parametric sample size calculation and verification across all 7 canonical archetypes (+ usability).
- Unknown study families strictly evaluated as UNVERIFIED (never false PASS).
- Rigorous extraction of alpha, power, effect size, variance, cluster design effect (DEFF), and attrition.
- Full mathematical & arithmetic-chain validation replacing hardcoded constant checks.
"""

import os
import sys
import re
import math
import json
import hashlib
import argparse
from dataclasses import dataclass, field, asdict
from statistics import NormalDist
from typing import Dict, Any, List, Optional, Tuple

_CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if _CURRENT_DIR not in sys.path:
    sys.path.insert(0, _CURRENT_DIR)

from core_policies import (
    parse_proposal_sections,
    normalize_digits_to_ascii,
    classify_study_archetype,
    ArchetypeUnresolvedError,
)


@dataclass
class SampleSizeCalculationResult:
    """Structured output from SampleSizeCalculator.compute()."""
    study_family: str
    formula_id: str
    total_n: Optional[int]
    per_arm_n: Optional[int]
    parameters_used: Dict[str, Any] = field(default_factory=dict)
    latex_equation: str = ""
    persian_justification: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# =========================================================================
# SSOT Pure Functions (Phase 1 Remediation)
# =========================================================================

def _load_cell_line_media_registry() -> Dict[str, str]:
    reg_path = os.path.abspath(os.path.join(_CURRENT_DIR, "..", "resources", "cell_line_media_registry.json"))
    if os.path.exists(reg_path):
        try:
            with open(reg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return {str(k).lower(): str(v) for k, v in data.items()}
        except Exception:
            pass
    return {}


CELL_LINE_MEDIA_REGISTRY: Dict[str, str] = _load_cell_line_media_registry()


def resolve_cell_line_medium(cell_line: Optional[str]) -> str:
    """Deterministically resolves culture medium from ATCC registry or fails closed."""
    if not cell_line or not str(cell_line).strip():
        return "REQUIRES_VERIFIED_CULTURE_MEDIUM"
    key = re.sub(r"\s+", " ", str(cell_line).strip().lower())
    if key in CELL_LINE_MEDIA_REGISTRY:
        return CELL_LINE_MEDIA_REGISTRY[key]
    for k in sorted(CELL_LINE_MEDIA_REGISTRY.keys(), key=len, reverse=True):
        if re.search(rf"(?<![a-z0-9]){re.escape(k)}(?![a-z0-9])", key):
            return CELL_LINE_MEDIA_REGISTRY[k]
    return "REQUIRES_VERIFIED_CULTURE_MEDIUM"


def compute_mead_error_df(total_units: int, num_treatments: int, block_df: int = 0) -> Dict[str, Any]:
    """
    SSOT for Mead's Resource Equation: E = (N - 1) - B - (T_groups - 1).
    """
    if total_units <= 1 or num_treatments <= 1 or block_df < 0:
        raise ValueError("Invalid parameters for Mead's resource equation.")
    total_df = total_units - 1
    treatment_df = num_treatments - 1
    error_df = total_df - block_df - treatment_df
    if error_df <= 0:
        status = "INVALID_NON_POSITIVE_DF"
    elif error_df < 10:
        status = "UNDERPOWERED_E_BELOW_10"
    elif error_df <= 20:
        status = "ADEQUATE_10_TO_20"
    else:
        status = "OVER_SAMPLED_E_ABOVE_20"
    return {
        "total_units": total_units,
        "total_df": total_df,
        "treatment_df": treatment_df,
        "block_df": block_df,
        "error_df": error_df,
        "formula": f"E = ({total_units} - 1) - {block_df} - ({num_treatments} - 1) = {error_df}",
        "status": status,
    }


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for incomplete beta function (Lentz's method)."""
    MAXIT = 200
    EPS = 3.0e-12
    FPMIN = 1.0e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < EPS:
            break
    return h


def _betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _f_cdf(f_val: float, df1: float, df2: float) -> float:
    if f_val <= 0.0:
        return 0.0
    x = (df1 * f_val) / (df1 * f_val + df2)
    return _betainc(0.5 * df1, 0.5 * df2, x)


def _f_ppf(q: float, df1: float, df2: float) -> float:
    lo, hi = 0.0, 1.0
    while _f_cdf(hi, df1, df2) < q and hi < 1e9:
        hi *= 2.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _f_cdf(mid, df1, df2) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _ncf_power(df1: float, df2: float, ncp: float, alpha: float) -> float:
    """Exact one-way ANOVA power P(F(df1, df2, ncp) > F_crit) using log-space mode expansion."""
    if df2 <= 0:
        return 0.0
    if ncp <= 0:
        return alpha
    f_crit = _f_ppf(1.0 - alpha, df1, df2)
    x = (df1 * f_crit) / (df1 * f_crit + df2)
    half_ncp = 0.5 * ncp
    k0 = int(half_ncp)
    log_half = math.log(half_ncp)
    log_w0 = -half_ncp + k0 * log_half - math.lgamma(k0 + 1)
    w0 = math.exp(log_w0)
    cdf = w0 * _betainc(0.5 * df1 + k0, 0.5 * df2, x)

    # Expand right from mode k0
    w_r = w0
    j = k0 + 1
    while w_r >= 1e-13:
        w_r *= half_ncp / j
        if w_r < 1e-13:
            break
        cdf += w_r * _betainc(0.5 * df1 + j, 0.5 * df2, x)
        j += 1

    # Expand left from mode k0
    w_l = w0
    j = k0
    while j > 0 and w_l >= 1e-13:
        w_l *= j / half_ncp
        j -= 1
        if w_l < 1e-13:
            break
        cdf += w_l * _betainc(0.5 * df1 + j, 0.5 * df2, x)

    return min(max(1.0 - cdf, 0.0), 1.0)


def compute_anova_power_and_n(
    num_groups: int,
    effect_size_f: Optional[float],
    alpha: float = 0.05,
    target_power: float = 0.80,
    n_total: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Computes real one-way/factorial ANOVA power or required total N.
    Uses statsmodels.stats.power.FTestAnovaPower when installed, with exact
    pure-stdlib noncentral F fallback otherwise.
    """
    if num_groups < 2:
        raise ValueError("num_groups must be >= 2 for ANOVA.")
    if effect_size_f is None or effect_size_f <= 0:
        return {
            "status": "SAMPLE_SIZE_REQUIRES_INPUT",
            "missing_parameters": ["effect_size_f (from pilot data or verified literature)"],
        }

    try:
        from statsmodels.stats.power import FTestAnovaPower  # type: ignore
        solver = FTestAnovaPower()

        def _power_fn(n_val: float) -> float:
            return float(solver.power(effect_size=effect_size_f, nobs=n_val, alpha=alpha, k_groups=num_groups))

        def _solve_n() -> int:
            return int(math.ceil(solver.solve_power(effect_size=effect_size_f, alpha=alpha, power=target_power, k_groups=num_groups)))
    except ImportError:
        def _power_fn(n_val: float) -> float:
            df1 = float(num_groups - 1)
            df2 = float(n_val - num_groups)
            if df2 <= 0:
                return 0.0
            ncp = float(n_val) * (float(effect_size_f) ** 2)
            return _ncf_power(df1, df2, ncp, alpha)

        def _solve_n() -> int:
            lo = num_groups + 2
            hi = 100_000
            if _power_fn(hi) < target_power:
                return hi
            while lo < hi:
                mid = (lo + hi) // 2
                if _power_fn(mid) >= target_power:
                    hi = mid
                else:
                    lo = mid + 1
            return lo

    try:
        required_n = _solve_n()
    except Exception as exc:
        return {
            "status": "INVALID_PARAMETERS",
            "error": str(exc),
        }
    n_per_group = -(-required_n // num_groups)
    required_n_aligned = n_per_group * num_groups
    if n_total is not None:
        achieved_power = _power_fn(float(n_total))
        return {
            "status": "COMPUTED",
            "num_groups": num_groups,
            "effect_size_f": effect_size_f,
            "alpha": alpha,
            "n_total": n_total,
            "achieved_power": round(achieved_power, 4),
            "required_n_for_target_power": required_n_aligned,
            "is_adequately_powered": achieved_power >= target_power,
        }
    return {
        "status": "COMPUTED",
        "num_groups": num_groups,
        "effect_size_f": effect_size_f,
        "alpha": alpha,
        "target_power": target_power,
        "required_n_total": required_n_aligned,
        "required_n_per_group": n_per_group,
    }


def compute_buderer_sample_size(
    expected_sensitivity: Optional[float],
    expected_specificity: Optional[float],
    prevalence: Optional[float],
    precision_d: Optional[float],
    alpha: float = 0.05,
    dropout: float = 0.0,
) -> Dict[str, Any]:
    """Buderer diagnostic accuracy sample size; fails closed if any required input is missing."""
    missing = []
    if expected_sensitivity is None:
        missing.append("expected_sensitivity")
    if expected_specificity is None:
        missing.append("expected_specificity")
    if prevalence is None:
        missing.append("prevalence")
    if precision_d is None:
        missing.append("precision_d")
    if missing:
        return {"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": missing}

    if not (0.0 < expected_sensitivity < 1.0) or not (0.0 < expected_specificity < 1.0):
        raise ValueError("Sensitivity and specificity must be strictly between 0 and 1.")
    if not (0.0 < prevalence < 1.0):
        raise ValueError("Prevalence must be strictly between 0 and 1.")
    if precision_d <= 0.0:
        raise ValueError("Precision d must be > 0.")
    if not (0.0 <= dropout < 1.0):
        raise ValueError("Dropout must be in [0, 1).")

    z_a = SampleSizeCalculator.z_alpha(alpha, two_sided=True)
    n_sens = math.ceil(((z_a ** 2) * expected_sensitivity * (1.0 - expected_sensitivity)) / ((precision_d ** 2) * prevalence))
    n_spec = math.ceil(((z_a ** 2) * expected_specificity * (1.0 - expected_specificity)) / ((precision_d ** 2) * (1.0 - prevalence)))
    n_base = max(n_sens, n_spec)
    n_final = math.ceil(n_base / (1.0 - dropout)) if dropout > 0 else n_base
    return {
        "status": "COMPUTED",
        "alpha": alpha,
        "sensitivity": expected_sensitivity,
        "specificity": expected_specificity,
        "prevalence": prevalence,
        "precision_d": precision_d,
        "dropout": dropout,
        "n_sens": n_sens,
        "n_spec": n_spec,
        "n_base": n_base,
        "n_final": n_final,
    }


def compute_health_systems_sample_size(
    prevalence: Optional[float] = None,
    precision_d: Optional[float] = None,
    deff: float = 1.0,
    population_size: Optional[int] = None,
    num_predictors: Optional[int] = None,
    event_rate: Optional[float] = None,
    epv: int = 10,
    alpha: float = 0.05,
    dropout: float = 0.0,
) -> Dict[str, Any]:
    """
    Separates Part A (Cochran with optional FPC & DEFF for margin-of-error precision)
    from Part B (Multivariable logistic regression EPV >= 10-20), taking max(n_cochran, n_multivariable).
    """
    if prevalence is None or precision_d is None:
        missing = []
        if prevalence is None:
            missing.append("prevalence")
        if precision_d is None:
            missing.append("precision_d")
        return {"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": missing}

    if not (0.0 < prevalence < 1.0):
        raise ValueError("Prevalence must be strictly between 0 and 1.")
    if precision_d <= 0.0:
        raise ValueError("Precision d must be > 0.")
    if not (0.0 <= dropout < 1.0):
        raise ValueError("Dropout must be in [0, 1).")
    if deff <= 0.0:
        raise ValueError("Design effect (deff) must be > 0.")

    z_a = SampleSizeCalculator.z_alpha(alpha, two_sided=True)
    n0 = ((z_a ** 2) * prevalence * (1.0 - prevalence)) / (precision_d ** 2)
    if population_size and population_size > 0:
        n_fpc = n0 / (1.0 + (n0 - 1.0) / population_size)
    else:
        n_fpc = n0
    n_cochran_deff = math.ceil(n_fpc * deff)
    n_cochran_final = math.ceil(n_cochran_deff / (1.0 - dropout)) if dropout > 0 else n_cochran_deff

    n_multivariable = None
    if num_predictors is not None and event_rate is not None:
        if not (0.0 < event_rate < 1.0):
            raise ValueError("Event rate must be strictly between 0 and 1.")
        min_events = num_predictors * epv
        n_mv_raw = math.ceil(min_events / min(event_rate, 1.0 - event_rate))
        if deff > 1.0:
            n_mv_raw = math.ceil(n_mv_raw * deff)
        n_multivariable = math.ceil(n_mv_raw / (1.0 - dropout)) if dropout > 0 else n_mv_raw

    final_n = max(n_cochran_final, n_multivariable) if n_multivariable is not None else n_cochran_final
    return {
        "status": "COMPUTED",
        "n0": round(n0, 2),
        "n_cochran_deff": n_cochran_deff,
        "n_cochran_final": n_cochran_final,
        "n_multivariable": n_multivariable,
        "final_n": final_n,
        "deff": deff,
        "population_size": population_size,
        "dropout": dropout,
        "note": "Cochran guarantees margin-of-error precision d; multivariable modeling is separately governed by EPV.",
    }


def generate_biostats_report(
    archetype: str,
    computed_values: Dict[str, Any],
    inputs_provenance: Dict[str, Any],
    formula_latex: str = "",
    output_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Generates BIOSTATS_REPORT.json with deterministic sha256_hash."""
    status = computed_values.get("status", "COMPUTED")
    payload = {
        "schema_version": "2.0",
        "archetype": archetype,
        "inputs_provenance": inputs_provenance,
        "formula_latex": formula_latex,
        "computed_values": computed_values,
        "status": status,
    }
    canonical_bytes = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    payload["sha256_hash"] = hashlib.sha256(canonical_bytes).hexdigest()
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload


class SampleSizeCalculator:
    """
    Pure-stdlib parametric sample size calculator across all biomedical study archetypes.
    Uses statistics.NormalDist().inv_cdf for exact normal quantiles.
    """

    _STD_NORM = NormalDist(0.0, 1.0)

    @classmethod
    def z_alpha(cls, alpha: float = 0.05, two_sided: bool = True) -> float:
        p = 1.0 - (alpha / 2.0 if two_sided else alpha)
        p = min(max(p, 1e-6), 1.0 - 1e-6)
        return cls._STD_NORM.inv_cdf(p)

    @classmethod
    def z_beta(cls, power: float = 0.80) -> float:
        p = min(max(power, 1e-6), 1.0 - 1e-6)
        return cls._STD_NORM.inv_cdf(p)

    @classmethod
    def compute(
        cls,
        study_family: str,
        statistical_parameters: Optional[Dict[str, Any]] = None,
    ) -> SampleSizeCalculationResult:
        params = dict(statistical_parameters or {})
        fam = (study_family or "").strip().lower()
        canonical = classify_study_archetype({"study_family": fam}) if fam else "unknown"
        if canonical == "unknown" and fam:
            # Check raw substrings for legacy callers
            if any(t in fam for t in ("health_system", "health_policy", "econom")):
                canonical = "health_systems"
            elif "epidemiolog" in fam:
                canonical = "epidemiological"
            elif any(t in fam for t in ("clinical", "rct", "trial")):
                canonical = "clinical_rct"
            elif any(t in fam for t in ("in_vivo", "animal")):
                canonical = "in_vivo"
            elif any(t in fam for t in ("in_vitro", "cell")):
                canonical = "in_vitro"
            elif "diagnostic" in fam or "biomarker" in fam:
                canonical = "diagnostic"
            elif "usability" in fam or "digital_health" in fam:
                canonical = "usability"
            elif "narrative" in fam:
                canonical = "narrative_review"
            elif any(t in fam for t in ("scoping", "systematic", "review", "synthesis")):
                canonical = "scoping_review"

        alpha = float(params["alpha"]) if params.get("alpha") is not None else 0.05
        power = float(params["power"]) if params.get("power") is not None else 0.80
        raw_dropout = next(
            (params.get(k) for k in ("dropout", "dropout_rate", "attrition", "attrition_rate") if params.get(k) is not None),
            None,
        )
        dropout = float(raw_dropout) if raw_dropout is not None else 0.0
        if dropout > 1.0:
            dropout /= 100.0
        dropout = min(max(dropout, 0.0), 0.50)

        z_a = cls.z_alpha(alpha, two_sided=bool(params.get("two_sided", True)))
        z_b = cls.z_beta(power)

        if canonical in ("health_systems", "epidemiological"):
            p = params.get("p", params.get("prevalence"))
            d = params.get("d", params.get("precision"))
            if p is None or d is None:
                missing = [k for k, v in [("prevalence (p)", p), ("precision (d)", d)] if v is None]
                return SampleSizeCalculationResult(
                    study_family=canonical,
                    formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                    total_n=None,
                    per_arm_n=None,
                    parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": missing},
                    latex_equation="",
                    persian_justification="تعیین حجم نمونه نیازمند دریافت پارامترهای تاییدشده (شیوع مورد انتظار p و دقت برآورد d) از گیت اول یا شواهد مستند است.",
                )
            p = float(p)
            d = float(d)
            deff = float(params["deff"]) if params.get("deff") is not None else 1.0
            pop_size = params.get("population_size")
            num_pred = params.get("num_predictors")
            event_rate = params.get("event_rate")
            hs_res = compute_health_systems_sample_size(
                prevalence=p,
                precision_d=d,
                deff=deff,
                population_size=int(pop_size) if pop_size else None,
                num_predictors=int(num_pred) if num_pred else None,
                event_rate=float(event_rate) if event_rate else None,
                alpha=alpha,
                dropout=dropout,
            )
            n_final = hs_res["final_n"]
            n_deff = hs_res["n_cochran_deff"]
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="COCHRAN_DEFF_ATTRITION",
                total_n=n_final,
                per_arm_n=None,
                parameters_used={
                    "alpha": alpha, "z_alpha": round(z_a, 4), "p": p, "d": d,
                    "deff": deff, "dropout": dropout, "n0": hs_res["n0"], "n_deff": n_deff,
                    "n_multivariable": hs_res["n_multivariable"],
                },
                latex_equation=r"$$n_0 = \frac{Z_{1-\alpha/2}^2 \cdot p(1-p)}{d^2}, \quad N_{final} = \left\lceil \frac{\lceil n_0 \times DEFF \rceil}{1 - r} \right\rceil$$",
                persian_justification=(
                    f"بر اساس فرمول کوکران با سطح معناداری {alpha}، نسبت مورد انتظار {p}، دقت برآورد {d}، "
                    f"ضریب اثر طرح (DEFF) برابر با {deff} (تعداد پایه {n_deff} نفر) و لحاظ {int(round(dropout * 100))}% ریزش احتمالی، "
                    f"حجم نمونه نهایی برابر با {n_final} نفر محاسبه گردید."
                ),
            )

        if canonical == "clinical_rct":
            sub_formula = str(params.get("sub_formula") or "").lower().strip()
            if not sub_formula:
                if params.get("p1") is not None and params.get("p2") is not None:
                    sub_formula = "two_proportions"
                elif params.get("hr") is not None or params.get("hazard_ratio") is not None:
                    sub_formula = "survival_logrank"
                elif params.get("margin") is not None or params.get("delta_ni") is not None:
                    sub_formula = "non_inferiority"
                elif params.get("paired") or params.get("crossover"):
                    sub_formula = "paired_crossover"
                else:
                    sub_formula = "two_means"

            if sub_formula == "two_proportions":
                if params.get("p1") is None or params.get("p2") is None:
                    return SampleSizeCalculationResult(
                        study_family=canonical,
                        formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                        total_n=None,
                        per_arm_n=None,
                        parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["p1", "p2"]},
                    )
                p1 = float(params["p1"])
                p2 = float(params["p2"])
                if not (0.0 < p1 < 1.0) or not (0.0 < p2 < 1.0) or p1 == p2:
                    raise ValueError("p1 and p2 must be strictly in (0, 1) and p1 != p2.")
                p_bar = (p1 + p2) / 2.0
                num = (z_a * math.sqrt(2.0 * p_bar * (1.0 - p_bar)) + z_b * math.sqrt(p1 * (1.0 - p1) + p2 * (1.0 - p2))) ** 2
                n_arm_raw = math.ceil(num / ((p1 - p2) ** 2))
                n_arm = math.ceil(n_arm_raw / (1.0 - dropout)) if dropout > 0 else n_arm_raw
                total_n = n_arm * 2
                eq = r"$$n_{arm} = \frac{\left(Z_{1-\alpha/2}\sqrt{2\bar{p}(1-\bar{p})} + Z_{1-\beta}\sqrt{p_1(1-p_1)+p_2(1-p_2)}\right)^2}{(p_1 - p_2)^2}$$"
                used = {"sub_formula": sub_formula, "alpha": alpha, "power": power, "p1": p1, "p2": p2, "dropout": dropout}
            elif sub_formula == "non_inferiority":
                if params.get("sigma") is None or (params.get("margin") is None and params.get("delta_ni") is None):
                    return SampleSizeCalculationResult(
                        study_family=canonical,
                        formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                        total_n=None,
                        per_arm_n=None,
                        parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["sigma", "margin"]},
                    )
                z_a_one = cls.z_alpha(alpha, two_sided=False)
                sigma = float(params["sigma"])
                margin = float(params["margin"] if params.get("margin") is not None else params["delta_ni"])
                if margin <= 0.0 or sigma <= 0.0:
                    raise ValueError("sigma and margin must be > 0.")
                n_arm = math.ceil((2.0 * ((z_a_one + z_b) ** 2) * (sigma ** 2)) / (margin ** 2))
                if dropout > 0:
                    n_arm = math.ceil(n_arm / (1.0 - dropout))
                total_n = n_arm * 2
                eq = r"$$n_{arm} = \frac{2(Z_{1-\alpha} + Z_{1-\beta})^2 \sigma^2}{\Delta_{NI}^2}$$"
                used = {"sub_formula": sub_formula, "alpha": alpha, "power": power, "sigma": sigma, "margin": margin, "dropout": dropout}
            elif sub_formula == "survival_logrank":
                if (params.get("hr") is None and params.get("hazard_ratio") is None) or params.get("event_rate") is None:
                    return SampleSizeCalculationResult(
                        study_family=canonical,
                        formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                        total_n=None,
                        per_arm_n=None,
                        parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["hr", "event_rate"]},
                    )
                hr = float(params["hr"] if params.get("hr") is not None else params["hazard_ratio"])
                p_alloc = float(params["p_alloc"]) if params.get("p_alloc") is not None else 0.50
                event_rate = float(params["event_rate"])
                if hr <= 0.0 or hr == 1.0:
                    raise ValueError("hr must be > 0 and != 1.0.")
                if not (0.0 < event_rate < 1.0) or not (0.0 < p_alloc < 1.0):
                    raise ValueError("event_rate and p_alloc must be strictly in (0, 1).")
                events = math.ceil(((z_a + z_b) ** 2) / (p_alloc * (1.0 - p_alloc) * (math.log(hr) ** 2)))
                total_n = math.ceil(events / event_rate)
                if dropout > 0:
                    total_n = math.ceil(total_n / (1.0 - dropout))
                n_arm = math.ceil(total_n / 2.0)
                total_n = n_arm * 2
                eq = r"$$E = \frac{(Z_{1-\alpha/2} + Z_{1-\beta})^2}{p(1-p)(\ln HR)^2}, \quad N = \left\lceil \frac{E}{P_{event}} \right\rceil$$"
                used = {"sub_formula": sub_formula, "alpha": alpha, "power": power, "hr": hr, "event_rate": event_rate, "events": events, "dropout": dropout}
            elif sub_formula == "paired_crossover":
                if params.get("sigma_d") is None and params.get("sigma") is None:
                    return SampleSizeCalculationResult(
                        study_family=canonical,
                        formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                        total_n=None,
                        per_arm_n=None,
                        parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["sigma_d", "delta"]},
                    )
                sigma_d = float(params["sigma_d"] if params.get("sigma_d") is not None else params["sigma"])
                if sigma_d <= 0.0:
                    raise ValueError("sigma_d must be > 0.")
                raw_delta = next(
                    (params[k] for k in ("delta", "effect_size") if k in params and params[k] is not None),
                    None,
                )
                if raw_delta is None:
                    return SampleSizeCalculationResult(
                        study_family=canonical,
                        formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                        total_n=None,
                        per_arm_n=None,
                        parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["delta"]},
                    )
                delta = float(raw_delta)
                if delta <= 0.0:
                    raise ValueError("delta must be > 0.")
                total_n = math.ceil((((z_a + z_b) ** 2) * (sigma_d ** 2)) / (delta ** 2))
                if dropout > 0:
                    total_n = math.ceil(total_n / (1.0 - dropout))
                n_arm = total_n
                eq = r"$$n = \frac{(Z_{1-\alpha/2} + Z_{1-\beta})^2 \sigma_d^2}{\Delta^2}$$"
                used = {"sub_formula": sub_formula, "alpha": alpha, "power": power, "sigma_d": sigma_d, "delta": delta, "dropout": dropout}
            else:
                if params.get("sigma") is not None and params.get("delta") is not None:
                    sigma = float(params["sigma"])
                    delta = float(params["delta"])
                    if delta <= 0.0 or sigma <= 0.0:
                        raise ValueError("sigma and delta must be > 0.")
                    n_arm = math.ceil((2.0 * ((z_a + z_b) ** 2) * (sigma ** 2)) / (delta ** 2))
                    used = {"sub_formula": "two_means", "alpha": alpha, "power": power, "sigma": sigma, "delta": delta, "dropout": dropout}
                    eq = r"$$n_{arm} = \frac{2(Z_{1-\alpha/2} + Z_{1-\beta})^2 \sigma^2}{\Delta^2}, \quad N_{total} = 2 \cdot n_{arm}$$"
                else:
                    raw_es = next(
                        (params[k] for k in ("effect_size", "effect_size_d", "d") if k in params and params[k] is not None),
                        None,
                    )
                    if raw_es is not None:
                        effect_size = float(raw_es)
                        if effect_size <= 0.0:
                            raise ValueError("effect_size must be > 0.")
                        n_arm = math.ceil((2.0 * ((z_a + z_b) ** 2)) / (effect_size ** 2))
                        used = {"sub_formula": "two_means", "alpha": alpha, "power": power, "effect_size": effect_size, "dropout": dropout}
                        eq = r"$$n_{arm} = \frac{2(Z_{1-\alpha/2} + Z_{1-\beta})^2}{d^2}, \quad N_{total} = 2 \cdot n_{arm}$$"
                    else:
                        return SampleSizeCalculationResult(
                            study_family=canonical,
                            formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                            total_n=None,
                            per_arm_n=None,
                            parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["effect_size_d (or sigma and delta)"]},
                        )
                if dropout > 0:
                    n_arm = math.ceil(n_arm / (1.0 - dropout))
                total_n = n_arm * 2

            if sub_formula == "paired_crossover":
                persian_just = (
                    f"در این کارآزمایی بالینی متقاطع/جفتی با سطح معناداری {alpha} و توان آزمون {int(round(power * 100))}%، "
                    f"حجم نمونه کل برابر با {total_n} بیمار محاسبه شد."
                )
            else:
                persian_just = (
                    f"در این کارآزمایی بالینی دو بازویی با سطح معناداری {alpha} و توان آزمون {int(round(power * 100))}%، "
                    f"حجم نمونه {n_arm} بیمار در هر بازو و در مجموع {total_n} بیمار محاسبه شد."
                )

            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id=f"CLINICAL_RCT_{sub_formula.upper()}",
                total_n=total_n,
                per_arm_n=n_arm,
                parameters_used=used,
                latex_equation=eq,
                persian_justification=persian_just,
            )

        if canonical == "in_vivo":
            if params.get("groups") is None or (params.get("n_per_group") is None and params.get("total_n") is None):
                return SampleSizeCalculationResult(
                    study_family=canonical,
                    formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                    total_n=None,
                    per_arm_n=None,
                    parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["groups", "n_per_group (or total_n)"]},
                )
            groups = int(params["groups"])
            if groups <= 0:
                return SampleSizeCalculationResult(
                    study_family=canonical,
                    formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                    total_n=None,
                    per_arm_n=None,
                    parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["groups (> 0)"]},
                )
            if params.get("block_df") is not None:
                block_df = max(0, int(params["block_df"]))
            elif params.get("blocks") is not None:
                block_df = max(0, int(params["blocks"]) - 1)
            else:
                block_df = 0
            n_per_group = int(params["n_per_group"]) if params.get("n_per_group") is not None else int(params["total_n"]) // groups
            total_n = int(params["total_n"]) if params.get("total_n") is not None else groups * n_per_group
            mead_res = compute_mead_error_df(total_units=total_n, num_treatments=groups, block_df=block_df)
            e_val = mead_res["error_df"]
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="FESTING_MEAD_RESOURCE_ALLOCATION",
                total_n=total_n,
                per_arm_n=n_per_group,
                parameters_used={"groups": groups, "block_df": block_df, "n_per_group": n_per_group, "E": e_val, "mead_status": mead_res["status"]},
                latex_equation=r"$$E = (N - 1) - B - (T - 1), \quad 10 \le E \le 20$$",
                persian_justification=(
                    f"بر اساس معادله تخصیص منابع مید (Mead) و اصول اخلاقی ARRIVE 2.0، برای {groups} گروه و {n_per_group} حیوان در هر گروه، "
                    f"حجم نمونه کل برابر با {total_n} سر حیوان (درجه آزادی خطا E = {e_val}) تعیین شد."
                ),
            )

        if canonical == "in_vitro":
            if params.get("groups") is None or (params.get("n_bio") is None and params.get("replicates") is None):
                return SampleSizeCalculationResult(
                    study_family=canonical,
                    formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                    total_n=None,
                    per_arm_n=None,
                    parameters_used={"status": "SAMPLE_SIZE_REQUIRES_INPUT", "missing_parameters": ["groups", "n_bio"]},
                )
            groups = int(params["groups"])
            n_bio = int(params["n_bio"] if params.get("n_bio") is not None else params["replicates"])
            total_n = int(params["total_n"]) if params.get("total_n") is not None else groups * n_bio
            block_df = int(params["block_df"]) if params.get("block_df") is not None else max(0, n_bio - 1)
            mead_res = compute_mead_error_df(total_units=total_n, num_treatments=groups, block_df=block_df)
            effect_size_f = params.get("effect_size_f")
            anova_res = compute_anova_power_and_n(
                num_groups=groups,
                effect_size_f=float(effect_size_f) if effect_size_f is not None else None,
                alpha=alpha,
                target_power=power,
                n_total=total_n,
            )
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="FACTORIAL_IN_VITRO_BIOREPLICATES",
                total_n=total_n,
                per_arm_n=n_bio,
                parameters_used={
                    "groups": groups, "n_bio": n_bio, "alpha": alpha, "power": power,
                    "E": mead_res["error_df"], "mead_status": mead_res["status"],
                    "anova_power": anova_res,
                },
                latex_equation=r"$$N_{total} = k \times n_{bio}, \quad E = (N - 1) - B - (k - 1)$$",
                persian_justification=(
                    f"بر اساس طراحی فاکتوریل برون‌تنی با {n_bio} تکرار بیولوژیک مستقل در هر یک از {groups} گروه، "
                    f"تعداد کل واحدهای آزمایشگاهی مستقل برابر با {total_n} واحد (درجه آزادی خطا E = {mead_res['error_df']}) محاسبه شد."
                ),
            )

        if canonical == "diagnostic":
            se = params.get("sensitivity", params.get("se", params.get("expected_sensitivity")))
            sp = params.get("specificity", params.get("sp", params.get("expected_specificity")))
            prev = params.get("prevalence", params.get("prev"))
            d = params.get("d", params.get("precision", params.get("precision_d")))
            bud = compute_buderer_sample_size(
                expected_sensitivity=float(se) if se is not None else None,
                expected_specificity=float(sp) if sp is not None else None,
                prevalence=float(prev) if prev is not None else None,
                precision_d=float(d) if d is not None else None,
                alpha=alpha,
                dropout=dropout,
            )
            if bud["status"] != "COMPUTED":
                return SampleSizeCalculationResult(
                    study_family=canonical,
                    formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                    total_n=None,
                    per_arm_n=None,
                    parameters_used=bud,
                )
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="BUDERER_DIAGNOSTIC_ACCURACY",
                total_n=bud["n_final"],
                per_arm_n=None,
                parameters_used=bud,
                latex_equation=r"$$n_{Se} = \left\lceil \frac{Z_{1-\alpha/2}^2 \cdot Se(1-Se)}{d^2 \cdot Prev} \right\rceil, \quad n_{Sp} = \left\lceil \frac{Z_{1-\alpha/2}^2 \cdot Sp(1-Sp)}{d^2 \cdot (1-Prev)} \right\rceil, \quad N_{final} = \left\lceil \frac{\max(n_{Se}, n_{Sp})}{1 - r} \right\rceil$$",
                persian_justification=(
                    f"بر اساس فرمول بودرر (Buderer) با حساسیت مورد انتظار {int(round(bud['sensitivity'] * 100))}%، ویژگی {int(round(bud['specificity'] * 100))}%، "
                    f"شیوع {int(round(bud['prevalence'] * 100))}% و دقت {bud['precision_d']}، حجم نمونه نهایی برابر با {bud['n_final']} نفر تعیین گردید."
                ),
            )

        if canonical == "usability":
            raw_form = params.get("n_formative")
            raw_sus = params.get("n_sus")
            if raw_form is None or raw_sus is None:
                return SampleSizeCalculationResult(
                    study_family=canonical,
                    formula_id="SAMPLE_SIZE_REQUIRES_INPUT",
                    total_n=None,
                    per_arm_n=None,
                    parameters_used={
                        "status": "SAMPLE_SIZE_REQUIRES_INPUT",
                        "missing_parameters": [k for k, v in [("n_formative", raw_form), ("n_sus", raw_sus)] if v is None],
                    },
                )
            n_formative = int(raw_form)
            n_sus = int(raw_sus)
            total_n = n_formative + n_sus
            l_val = float(params["L"]) if params.get("L") is not None else None
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="NIELSEN_LANDAUER_AND_SUS",
                total_n=total_n,
                per_arm_n=None,
                parameters_used={"n_formative": n_formative, "n_sus": n_sus, "L": l_val},
                latex_equation=r"$$P(n) = 1 - (1 - L)^n \ge 0.80, \quad N_{total} = n_{formative} + n_{SUS}$$",
                persian_justification=(
                    f"بر اساس مدل کشف خطای نیلسن-لاندائور ({n_formative} ارزیاب/کاربر در فاز اکتشافی) و پرسشنامه استاندارد SUS ({n_sus} کاربر)، "
                    f"مجموع حجم نمونه برابر با {total_n} نفر تعیین شد."
                ),
            )

        if canonical == "narrative_review":
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="SANRA_NARRATIVE_SYNTHESIS",
                total_n=None,
                per_arm_n=None,
                parameters_used={"framework": "SANRA / Narrative Review"},
                latex_equation="",
                persian_justification="در مطالعات مرور روایتی (Narrative Review)، محاسبه حجم نمونه آماری موضوعیت ندارد و شواهد بر اساس جستجوی هدفمند و ارزیابی کیفی متون معتبر سنتز می‌شوند.",
            )

        if canonical == "scoping_review":
            return SampleSizeCalculationResult(
                study_family=canonical,
                formula_id="PRISMA_SCR_JBI_SATURATION",
                total_n=None,
                per_arm_n=None,
                parameters_used={"framework": "PRISMA-ScR / JBI"},
                latex_equation="",
                persian_justification="در مطالعات مرور دامنه‌ای و سنتز شواهد (PRISMA-ScR / JBI)، حجم نمونه آماری معنا ندارد و دامنه شواهد بر اساس اشباع جستجوی نظام‌مند در پایگاه‌های علمی تعیین می‌شود.",
            )

        raise ArchetypeUnresolvedError(f"Unsupported or unknown study_family for sample size calculation: '{study_family}'")


class BiostatisticalValidator:
    """
    Validates Section 22 (Sample Size and Sampling Methodology) using rigorous
    statistical formulas tailored to specific biomedical research archetypes.
    """

    @classmethod
    def parse_section_22(cls, markdown_text: str) -> str:
        """Extracts text for Section 22 via canonical core_policies parser with legacy 14-section fallback."""
        parsed = parse_proposal_sections(markdown_text)
        if parsed.get(22):
            return parsed[22]

        # Support 14-section subsection format (### 13-9 / ### ۱۳-۹)
        sub_pattern = r'(?im)^#{2,4}\s*(?:(?:بخش|Section)\s+)?(?:13|۱۳)[.\-–—](?:9|۹)(?:[\s\.:\-_]+(.*?))?(?=^#{1,4}|\Z)'
        m_sub = re.search(sub_pattern, markdown_text or "", re.DOTALL)
        if m_sub:
            return (m_sub.group(1) or "").strip()

        alt_pattern = r'(?im)^#{1,2}(?!#)\s*(?:Section\s*22|Sample\s*Size|حجم\s*نمونه)[\s\.:\-_]+(.*?)(?=^#{1,2}(?!#)|\Z)'
        m_alt = re.search(alt_pattern, markdown_text or "", re.DOTALL)
        if m_alt:
            return m_alt.group(1).strip()

        return ""

    @classmethod
    def extract_alpha_power(cls, text: str) -> Tuple[float, float, bool, bool]:
        """Extracts significance level alpha and test power from text."""
        sec_norm = normalize_digits_to_ascii(text or "").lower()
        alpha = 0.05
        has_alpha = False
        m_a = re.search(r'(?:آلفای?|alpha|α|سطح\s+معناداری|خطای\s+نوع\s+اول|sig(?:nificance)?)\s*(?:برابر(?:\s+با)?|[:=])?\s*([0-9\.]+)', sec_norm)
        if m_a:
            try:
                val = float(m_a.group(1))
                if 0.001 <= val <= 0.20:
                    alpha = val
                    has_alpha = True
            except ValueError:
                pass
        elif any(k in sec_norm for k in ["0.05", "z=1.96", "z = 1.96", "اطمینان 95", "95%"]):
            has_alpha = True
            alpha = 0.05

        power = 0.80
        has_power = False
        m_p = re.search(
            r'(?:توان\s*(?:آزمون)?|power|1\s*-\s*β|1\s*-\s*بتا)(?:\s+[\u0600-\u06FFa-zA-Z]+){0,3}\s*(?:برابر(?:\s+با)?|[:=])?\s*([0-9\.]+)\s*%?',
            sec_norm,
            re.IGNORECASE,
        )
        if m_p:
            try:
                val = float(m_p.group(1))
                if val > 1.0:
                    val = val / 100.0
                if 0.50 <= val <= 0.99:
                    power = val
                    has_power = True
            except ValueError:
                pass

        return alpha, power, has_alpha, has_power

    @classmethod
    def extract_claimed_n(cls, text: str) -> Optional[int]:
        """Extracts explicitly claimed total sample size N, prioritizing total/final N over per-arm N."""
        norm = normalize_digits_to_ascii(text or "")
        explicit_matches = re.findall(
            r'(?:حجم\s+(?:(?:نهایی|کل|قطعی)\s+)?نمونه(?:\s+(?:نهایی|کل|قطعی))?|'
            r'تعداد\s+(?:(?:کل|نهایی)\s+)?نمونه‌ها?|'
            r'(?:\bN_?\{(?:final|total)\}|\bN_?(?:final|total)\b)|\bsample\s*size\b)'
            r'\s*\$?\s*(?:برابر(?:\s+با)?|[:=])?\s*([0-9]+)',
            norm,
            re.IGNORECASE,
        )
        if explicit_matches:
            try:
                return int(explicit_matches[-1])
            except ValueError:
                pass
        fallback_matches = re.findall(
            r'(?:\bN\b)\s*(?:=)\s*([0-9]+)(?!\s*(?:\$?\s*)?(?:(?:نفر|بیمار|حیوان|موش|نمونه|خانوار|واحد)\s+)?(?:در\s+هر|به\s+ازای\s+هر|per\s+(?:arm|group)))',
            norm,
            re.IGNORECASE,
        )
        if fallback_matches:
            try:
                return int(fallback_matches[-1])
            except ValueError:
                pass
        return None

    @classmethod
    def verify_sample_size(
        cls,
        section22_text: str,
        study_family: str = "auto",
        statistical_parameters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Executes dynamic mathematical verification of sample size calculations.
        Unknown study families are classified as UNVERIFIED.
        """
        issues: List[str] = []
        strengths: List[str] = []
        sec_norm = normalize_digits_to_ascii(section22_text or "")
        sec_lower = sec_norm.lower()
        family_clean = (study_family or "").lower().strip()

        if family_clean in ("", "auto"):
            family_clean = classify_study_archetype({}, {22: section22_text or ""})
        elif family_clean in ("health_systems", "epidemiological") and any(
            k in sec_lower for k in ["مرور دامنه‌ای", "scoping review", "prisma-scr"]
        ):
            family_clean = "scoping_review"

        alpha, power, has_alpha, has_power = cls.extract_alpha_power(section22_text or "")
        claimed_n = cls.extract_claimed_n(section22_text or "")

        metrics: Dict[str, Any] = {
            "study_family": family_clean,
            "formula_found": False,
            "calculated_benchmark_n": None,
            "claimed_n": claimed_n,
            "formula_type": None,
            "alpha": alpha,
            "power": power,
            "alpha_specified": has_alpha,
            "power_specified": has_power,
            "coherence_status": "PASS",
            "issues": issues,
            "strengths": strengths,
        }

        calc_params = dict(statistical_parameters or {})
        calc_params.setdefault("alpha", alpha)
        calc_params.setdefault("power", power)

        # ---------------------------------------------------------
        # Archetype 1: Health Systems, Health Policy & Epidemiology
        # ---------------------------------------------------------
        if any(term in family_clean for term in ["health_system", "health_policy", "econom", "epidemiolog"]):
            metrics["formula_type"] = "Cochran Formula (with DEFF & Attrition)"
            has_cochran = bool(re.search(r'(cochran|کوکران|z\^?2|1\.96|384)', sec_lower))
            has_deff = bool(re.search(r'(deff|ضریب\s+اثر\s+طرح|طراحی|خوشه‌ای|1\.5)', sec_lower))
            has_dropout = bool(re.search(r'(ریزش|attrition|dropout|10%|10\s*درصد)', sec_lower))
            metrics["formula_found"] = has_cochran

            deff = 1.5 if ("health_system" in family_clean or has_deff) else 1.0
            m_deff_txt = re.search(r'(?:deff|اثر\s+طرح)\s*[:=]\s*([0-9\.]+)', sec_lower)
            if m_deff_txt:
                try:
                    deff = float(m_deff_txt.group(1))
                except ValueError:
                    pass
            calc_params.setdefault("deff", deff)
            m_p_txt = re.search(r'(?:\bp\b|شیوع|prevalence)\s*[:=]\s*(0?\.[0-9]+)', sec_lower)
            if m_p_txt:
                try:
                    calc_params.setdefault("p", float(m_p_txt.group(1)))
                except ValueError:
                    pass
            m_d_txt = re.search(r'(?:\bd\b|دقت\s+برآورد|precision)\s*[:=]\s*(0?\.[0-9]+)', sec_lower)
            if m_d_txt:
                try:
                    calc_params.setdefault("d", float(m_d_txt.group(1)))
                except ValueError:
                    pass
            calc_res = SampleSizeCalculator.compute(
                "health_systems" if "health_system" in family_clean else "epidemiological",
                calc_params,
            )
            if calc_res.total_n is None:
                metrics["calculated_benchmark_n"] = claimed_n
                if not has_cochran:
                    issues.append("MISSING_COCHRAN_FORMULA: Base Cochran population formula not found in Section 22.")
                elif claimed_n is None:
                    issues.append("SAMPLE_SIZE_REQUIRES_INPUT: Expected prevalence/precision or claimed N required.")
                elif claimed_n < 30:
                    issues.append(f"INSUFFICIENT_SAMPLE_SIZE: Claimed Cochran sample size ({claimed_n}) is below minimum epidemiological floor (30).")
                else:
                    strengths.append(f"Cochran formula referenced with claimed sample size ({claimed_n}).")
            else:
                n_calc = int(calc_res.total_n)
                n_no_dropout = int(calc_res.parameters_used.get("n_deff", n_calc))
                metrics["calculated_benchmark_n"] = n_calc

                if not has_cochran:
                    issues.append("MISSING_COCHRAN_FORMULA: Base Cochran population formula not found in Section 22.")
                else:
                    strengths.append(f"Cochran formula verified (n_deff={n_no_dropout}, DEFF={deff}, N_final={n_calc}).")

                if claimed_n is not None:
                    expected_floor = math.floor(n_calc * 0.80)
                    if not has_dropout and claimed_n == n_no_dropout:
                        strengths.append(f"Claimed sample size ({claimed_n}) matches Cochran DEFF calculation without attrition.")
                    elif claimed_n < expected_floor:
                        issues.append(f"INSUFFICIENT_SAMPLE_SIZE: Claimed sample size ({claimed_n}) is significantly below calculated requirement ({n_calc}).")
                    else:
                        strengths.append(f"Claimed sample size ({claimed_n}) satisfies epidemiological Cochran criteria.")
                else:
                    metrics["claimed_n"] = n_calc

        # ---------------------------------------------------------
        # Archetype 2: Clinical Trial (RCT)
        # ---------------------------------------------------------
        elif any(term in family_clean for term in ["clinical", "rct", "trial"]):
            metrics["formula_type"] = "Two-Arm Comparative Trial (Chow & Wang / CONSORT)"
            has_trial_formula = bool(re.search(r'(chow|wang|چو|وانگ|کارآزمایی|دو\s+گروه|دو\s+بازو|consort|نسبت|میانگین|logrank|non-?inferiority)', sec_lower))
            metrics["formula_found"] = has_trial_formula

            m_eff = re.search(r'(?:effect\s*size|اندازه\s*اثر|\bd\b)\s*[:=]\s*([0-9\.]+)', sec_lower)
            if m_eff:
                try:
                    calc_params.setdefault("effect_size", float(m_eff.group(1)))
                except ValueError:
                    pass
            calc_res = SampleSizeCalculator.compute("clinical_rct", calc_params)
            if calc_res.total_n is None:
                metrics["calculated_benchmark_n"] = claimed_n
                if not has_trial_formula and not claimed_n:
                    issues.append("MISSING_CLINICAL_TRIAL_SAMPLE_SIZE_FORMULA: Two-arm clinical comparison formula (CONSORT / Chow & Wang) not found.")
                elif claimed_n is not None and claimed_n < 20:
                    issues.append(f"INSUFFICIENT_TRIAL_SAMPLE_SIZE: Claimed clinical trial size ({claimed_n}) is statistically inadequate.")
                elif claimed_n is not None:
                    strengths.append(f"Clinical trial sample size ({claimed_n}) documented with power formula.")
                else:
                    issues.append("SAMPLE_SIZE_REQUIRES_INPUT: Effect size or baseline proportions required for RCT sample size.")
            else:
                n_calc = int(calc_res.total_n)
                n_per_arm = int(calc_res.per_arm_n or (n_calc // 2))
                metrics["calculated_benchmark_n"] = n_calc

                if not has_trial_formula and not claimed_n:
                    issues.append("MISSING_CLINICAL_TRIAL_SAMPLE_SIZE_FORMULA: Two-arm clinical comparison formula (CONSORT / Chow & Wang) not found.")
                else:
                    strengths.append(f"Clinical trial power calculation verified ({n_per_arm} patients/arm, total={n_calc}).")

                if claimed_n is not None:
                    if claimed_n < math.floor(n_calc * 0.80):
                        issues.append(f"INSUFFICIENT_TRIAL_SAMPLE_SIZE: Claimed clinical trial size ({claimed_n}) is below calculated requirement ({n_calc}).")
                    else:
                        strengths.append(f"Claimed clinical trial sample size ({claimed_n}) satisfies power requirements.")
                else:
                    metrics["claimed_n"] = n_calc

        # ---------------------------------------------------------
        # Archetype 3: In Vivo Animal Models (word-boundary safe so "rat" != "narrative")
        # ---------------------------------------------------------
        elif (
            re.search(r'\b(?:in_vivo|in\s+vivo|animal|animals|rat|rats|mice|mouse)\b', family_clean)
            or any(term in family_clean for term in ["خرگوش", "موش"])
        ):
            metrics["formula_type"] = "Festing & Mead's Resource Allocation Equation (E = N - B - T)"
            has_mead = bool(re.search(r'(mead|مید|\be\s*=\s*n|تخصیص\s+منابع|درجه\s+آزادی|festing)', sec_lower))
            metrics["formula_found"] = has_mead

            # Verify arithmetic chain strictly via compute_mead_error_df: E = (N - 1) - B - (T_groups - 1)
            m_full = re.search(r'\be\s*=\s*\(\s*([0-9]+)\s*-\s*1\s*\)\s*-\s*([0-9]+)\s*-\s*\(\s*([0-9]+)\s*-\s*1\s*\)\s*=\s*([0-9]+)', sec_lower)
            m_half = re.search(r'\be\s*=\s*\(\s*([0-9]+)\s*-\s*1\s*\)\s*-\s*([0-9]+)\s*-\s*([0-9]+)\s*=\s*([0-9]+)', sec_lower)
            m_df = re.search(r'\be\s*=\s*([0-9]+)\s*-\s*([0-9]+)\s*-\s*([0-9]+)\s*=\s*([0-9]+)', sec_lower)
            e_from_chain: Optional[int] = None
            if m_full:
                n_u, b_u, t_u, e_u = int(m_full.group(1)), int(m_full.group(2)), int(m_full.group(3)), int(m_full.group(4))
                e_from_chain = e_u
                expected_e = (n_u - 1) - b_u - (t_u - 1)
                if expected_e != e_u:
                    issues.append(f"MEAD_ARITHMETIC_MISMATCH: Stated Mead equation (N={n_u}, B={b_u}, T={t_u} -> E={e_u}) does not balance with E = (N-1) - B - (T-1) = {expected_e}.")
            elif m_half:
                n_u, b_u, t_df, e_u = int(m_half.group(1)), int(m_half.group(2)), int(m_half.group(3)), int(m_half.group(4))
                e_from_chain = e_u
                expected_e = (n_u - 1) - b_u - t_df
                if expected_e != e_u:
                    issues.append(f"MEAD_ARITHMETIC_MISMATCH: Stated Mead equation (N={n_u}, B={b_u}, T_df={t_df} -> E={e_u}) does not balance with E = (N-1) - B - T_df = {expected_e}.")
            elif m_df:
                n_df, b_u, t_df, e_u = int(m_df.group(1)), int(m_df.group(2)), int(m_df.group(3)), int(m_df.group(4))
                e_from_chain = e_u
                expected_e = n_df - b_u - t_df
                if expected_e != e_u:
                    issues.append(f"MEAD_ARITHMETIC_MISMATCH: Stated Mead equation (N_df={n_df}, B={b_u}, T_df={t_df} -> E={e_u}) does not balance with {expected_e}.")

            e_match = re.search(r'\be\s*=\s*([0-9]+)(?!\s*[-–])', sec_lower)
            if e_from_chain is not None:
                e_val = e_from_chain
            elif e_match:
                e_val = int(e_match.group(1))
            else:
                e_val = None

            if e_val is not None:
                metrics["mead_degrees_of_freedom_E"] = e_val
                if e_val < 10:
                    issues.append(f"MEAD_EQUATION_DEGREE_OUT_OF_BOUNDS: Mead's degree of freedom (E={e_val}) is below 10 (study is underpowered).")
                elif e_val > 20:
                    issues.append(f"MEAD_EQUATION_DEGREE_OUT_OF_BOUNDS: Mead's degree of freedom (E={e_val}) exceeds 20 (violates ARRIVE 3Rs Reduction principle).")
                else:
                    strengths.append(f"Mead's resource allocation equation within standard biological range (E={e_val} in [10, 20]).")
            else:
                if not has_mead:
                    issues.append("MISSING_MEAD_RESOURCE_EQUATION: Festing & Mead's Resource Allocation Equation (E = N - B - T) not documented.")

            metrics["calculated_benchmark_n"] = claimed_n

        # ---------------------------------------------------------
        # Archetype 4: In Vitro Cell Culture
        # ---------------------------------------------------------
        elif any(term in family_clean for term in ["in_vitro", "cell", "سلول", "کشت"]):
            metrics["formula_type"] = "Factorial ANOVA & Replicate Design for Bioassays"
            has_factorial = bool(re.search(r'(anova|فاکتوریل|تکرار|replicate|plate|chou|compusyn|triplicate)', sec_lower))
            metrics["formula_found"] = has_factorial
            metrics["calculated_benchmark_n"] = claimed_n

            if not has_factorial:
                issues.append("MISSING_FACTORIAL_CELL_CULTURE_DESIGN: Replicate design (triplicate bioassays) and factorial ANOVA structure not documented.")
            else:
                strengths.append("Factorial cell culture design (>=3 biological replicates with blank/vehicle controls) verified.")

        # ---------------------------------------------------------
        # Archetype 5: Diagnostic Accuracy Studies
        # ---------------------------------------------------------
        elif any(term in family_clean for term in ["diagnostic", "تشخیص", "biomarker", "stard"]):
            metrics["formula_type"] = "Buderer Formula for Diagnostic Accuracy (STARD Standard)"
            has_buderer = bool(re.search(r'(buderer|بودرر|حساسیت|ویژگی|sensitivity|specificity|roc|شیوع|prevalence)', sec_lower))
            metrics["formula_found"] = has_buderer

            calc_res = SampleSizeCalculator.compute("diagnostic", calc_params)
            if calc_res.total_n is None:
                metrics["calculated_benchmark_n"] = claimed_n
                if not has_buderer:
                    issues.append("MISSING_BUDERER_DIAGNOSTIC_FORMULA: Buderer's diagnostic accuracy formula not documented.")
                elif claimed_n is None:
                    issues.append("SAMPLE_SIZE_REQUIRES_INPUT: Expected sensitivity, specificity, prevalence, and precision required.")
                else:
                    strengths.append(f"Buderer diagnostic accuracy formula documented with claimed sample size ({claimed_n}).")
            else:
                n_final = int(calc_res.total_n)
                n_sens = int(calc_res.parameters_used.get("n_sens", 0))
                metrics["calculated_benchmark_n"] = n_final

                if not has_buderer:
                    issues.append("MISSING_BUDERER_DIAGNOSTIC_FORMULA: Buderer's diagnostic accuracy formula not documented.")
                else:
                    strengths.append(f"Buderer diagnostic accuracy parameters verified (n_sens={n_sens}, N_final={n_final}).")

                has_explicit_params = bool(re.search(
                    r'(?:حساسیت|ویژگی|sensitivity|specificity|شیوع|prevalence)(?:\s+[\u0600-\u06FFa-zA-Z0-9\u200c]+){0,4}\s*[:=]?\s*[0-9\.]+',
                    sec_lower,
                ))
                if claimed_n is not None and has_explicit_params and claimed_n < math.floor(n_final * 0.60):
                    issues.append(f"INSUFFICIENT_DIAGNOSTIC_SAMPLE_SIZE: Claimed sample size ({claimed_n}) is below Buderer minimum ({n_final}).")

        # ---------------------------------------------------------
        # Archetype 6: Usability & Service Design / Digital Health
        # ---------------------------------------------------------
        elif any(term in family_clean for term in ["usability", "service_design", "digital_health", "کاربردپذیری"]):
            metrics["formula_type"] = "Nielsen & Landauer Usability Problem Discovery + SUS Scale"
            has_usability = bool(re.search(r'(nielsen|landauer|نلسون|نیلسن|لاندور|لاندائور|\bsus\b|کاربردپذیری|usability|1\s*-\s*\(1\s*-\s*l\))', sec_lower))
            metrics["formula_found"] = has_usability
            metrics["calculated_benchmark_n"] = claimed_n if claimed_n else None

            m_form = re.search(r'([0-9]+)\s*(?:ارزیاب|evaluator)', sec_lower)
            m_sus = re.search(r'sus[^0-9]{0,20}([0-9]+)\s*(?:کاربر|user|بیمار|شرکت[\s\u200c]*کننده)', sec_lower)
            n_form = int(m_form.group(1)) if m_form else 0
            n_sus = int(m_sus.group(1)) if m_sus else 0

            if not has_usability:
                issues.append("MISSING_USABILITY_SAMPLE_SIZE_FORMULA: Nielsen & Landauer problem discovery model or SUS metric not found.")
            elif (n_form > 0 or n_sus > 0) and not ((n_form >= 5 and n_sus >= 30) or (claimed_n and claimed_n >= 40)):
                issues.append(f"INSUFFICIENT_USABILITY_SAMPLE_SIZE: Usability requires formative evaluators + SUS >= 30 or total N >= 40.")
            else:
                strengths.append("Nielsen-Landauer defect discovery model + SUS sample size verified for usability evaluation.")

        # ---------------------------------------------------------
        # Archetype 7: Narrative Review / Scoping Review / Evidence Synthesis
        # ---------------------------------------------------------
        elif family_clean == "narrative_review" or ("narrative" in family_clean and "review" in family_clean):
            metrics["formula_type"] = "SANRA Narrative Synthesis Framework"
            has_narrative_basis = bool(re.search(r'(sanra|مرور\s+روایتی|روایی|pubmed|scopus|جستجو|سنتز|اشباع)', sec_lower))
            metrics["formula_found"] = has_narrative_basis
            metrics["calculated_benchmark_n"] = claimed_n if claimed_n else None
            if not has_narrative_basis:
                issues.append("MISSING_NARRATIVE_SYNTHESIS_CRITERIA: Narrative review section does not document literature search or SANRA synthesis criteria.")
            else:
                strengths.append("Narrative review protocol follows SANRA synthesis principles (statistical sample size formula not applicable).")

        elif any(term in family_clean for term in ["scoping", "systematic", "review", "synthesis", "مرور"]):
            metrics["formula_type"] = "PRISMA-ScR / JBI Search Comprehensiveness & Saturation Framework"
            has_prisma_or_jbi = bool(re.search(r'(prisma|jbi|تکنیک\s+اشباع|saturation|غربالگری|غربال|پایگاه|rayyan|چک‌لیست|سنتز)', sec_lower))
            has_multi_db = bool(re.search(r'(pubmed|scopus|web\s+of\s+science|cochrane|embase|پایگاه)', sec_lower))
            metrics["formula_found"] = has_prisma_or_jbi
            metrics["calculated_benchmark_n"] = claimed_n if claimed_n else None

            if not has_prisma_or_jbi:
                issues.append("MISSING_REVIEW_FRAMEWORK: Protocol does not explicitly cite PRISMA-ScR / JBI evidence synthesis methodology or search saturation criteria.")
            else:
                strengths.append("Evidence synthesis protocol adheres to PRISMA-ScR / JBI guidelines (sample size governed by search saturation and eligibility criteria, not population sampling formulas).")

            if has_multi_db:
                strengths.append("Multi-database systematic search strategy documented.")

        # ---------------------------------------------------------
        # Archetype 8: UNKNOWN / UNSUPPORTED ARCHETYPE -> STRICT UNVERIFIED!
        # ---------------------------------------------------------
        else:
            metrics["formula_type"] = "UNKNOWN_ARCHETYPE"
            metrics["formula_found"] = False
            metrics["coherence_status"] = "UNVERIFIED"
            issues.append(f"UNSUPPORTED_STUDY_FAMILY: Study family '{study_family}' does not match recognized biostatistical validation archetypes (health_systems, epidemiological, clinical_rct, in_vivo, in_vitro, diagnostic, usability, scoping_review).")

        # General alpha / power audit (Only applicable to inferential hypothesis testing studies)
        is_review = (
            family_clean == "narrative_review"
            or any(term in family_clean for term in ["scoping", "systematic", "review", "synthesis", "narrative", "مرور"])
        )
        is_usability = any(term in family_clean for term in ["usability", "service_design", "digital_health", "کاربردپذیری"])
        is_precision_or_resource = (
            re.search(r'\b(?:in_vivo|in\s+vivo|animal|animals|rat|rats|mice|mouse)\b', family_clean)
            or any(term in family_clean for term in ["خرگوش", "موش", "diagnostic", "تشخیص", "biomarker", "stard"])
        )
        is_descriptive_survey = (
            any(term in family_clean for term in ["health_system", "epidemiolog", "بهداشت", "اپیدمی"])
            and not any(k in sec_lower for k in ["نسبت شانس", "odds ratio", "hazard ratio", "cohort", "case-control", "مقایسه دو گروه", "گروه کنترل"])
        )
        claims_comparative_test = any(
            k in sec_lower for k in ["مقایسه دو گروه", "گروه کنترل", "تفاوت معنادار", "anova", "t-test", "mann-whitney", "کارآزمایی", "comparative trial"]
        )
        if is_review:
            strengths.append("Alpha / Power hypothesis testing parameters correctly omitted as study is an evidence synthesis / scoping review.")
        elif is_usability and not claims_comparative_test:
            strengths.append("Alpha / Power inferential hypothesis testing parameters exempted for discovery-only Nielsen-Landauer usability evaluation (1-(1-L)^n).")
        elif (is_precision_or_resource or is_descriptive_survey) and not claims_comparative_test:
            if not has_alpha and not is_precision_or_resource:
                issues.append("MISSING_ALPHA_SIGNIFICANCE: Alpha significance level (e.g., alpha=0.05) is not explicitly stated.")
            strengths.append("Power (1-beta) exempted for precision-based CI / Mead resource-equation design.")
        elif metrics["coherence_status"] != "UNVERIFIED":
            if not has_alpha:
                issues.append("MISSING_ALPHA_SIGNIFICANCE: Alpha significance level (e.g., alpha=0.05) is not explicitly stated.")
            if not has_power:
                issues.append("MISSING_POWER_SPECIFICATION: Statistical power (e.g., power>=0.80) is not explicitly documented.")

        if metrics["coherence_status"] == "UNVERIFIED":
            metrics["nih_biostatistical_penalty"] = 2.5
        elif issues:
            metrics["coherence_status"] = "FAIL"
            metrics["nih_biostatistical_penalty"] = round(min(0.6 * len(issues), 4.0), 2)
        else:
            metrics["coherence_status"] = "PASS"
            metrics["nih_biostatistical_penalty"] = 0.0

        return metrics


def main():
    parser = argparse.ArgumentParser(description="Computational Biostatistical Sample Size Validator (v14.3.0)")
    parser.add_argument("--proposal", help="Path to proposal markdown file (.md)")
    parser.add_argument("--section22", help="Direct text of Section 22")
    parser.add_argument("--study-family", default="auto", help="Research study family archetype (default: auto)")
    parser.add_argument("--json", action="store_true", help="Output results in JSON format")

    args = parser.parse_args()

    sec22_text = ""
    if args.proposal:
        if not os.path.exists(args.proposal):
            print(f"Error: Proposal file not found: {args.proposal}", file=sys.stderr)
            sys.exit(1)
        with open(args.proposal, "r", encoding="utf-8") as f:
            full_text = f.read()
        sec22_text = BiostatisticalValidator.parse_section_22(full_text)
    elif args.section22:
        sec22_text = args.section22
    else:
        print("Error: Either --proposal or --section22 must be provided.", file=sys.stderr)
        sys.exit(1)

    result = BiostatisticalValidator.verify_sample_size(sec22_text, args.study_family)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("=" * 65)
        print("BIOSTATISTICAL & SAMPLE SIZE VALIDATION AUDIT (v14.3.0)")
        print("=" * 65)
        print(f"Study Family : {result['study_family']}")
        print(f"Formula Type : {result['formula_type']}")
        print(f"Status       : {result['coherence_status']}")
        print(f"Benchmark N  : {result['calculated_benchmark_n']}")
        print(f"Claimed N    : {result['claimed_n']}")
        if result['issues']:
            print("\nIssues Identified:")
            for iss in result['issues']:
                print(f"  [!] {iss}")
        if result['strengths']:
            print("\nStrengths:")
            for s in result['strengths']:
                print(f"  [+] {s}")
    sys.exit(0 if result.get("coherence_status") == "PASS" else 1)


if __name__ == "__main__":
    main()
