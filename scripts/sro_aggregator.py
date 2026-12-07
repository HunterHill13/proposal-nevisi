#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sro_aggregator.py - Layer 3 Zero-Token Python SRO Aggregator (Phase 5 Remediation)

Replaces the LLM SRO agent with deterministic Python aggregation:
- Reads outputs from the 2 parallel critics + DETERMINISTIC_GATE_REPORT.json
- Deduplicates defects by (sec, code, normalized_quote_or_issue_fingerprint)
- Computes weighted NIH-scale score (1.0 - 9.0) with strict fail-closed semantics
- Enforces stopping rule: weighted_score <= 2.0 and blocker_count == 0
- Enforces hard cap: MAX_REVISION_ROUNDS = 2
- Emits REVISION_PATCH_PLAN.json
"""

import json
import os
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    from core_policies import normalize_digits_to_ascii
except ImportError:
    from scripts.core_policies import normalize_digits_to_ascii

MAX_REVISION_ROUNDS: int = 2
APPROVAL_SCORE_THRESHOLD: float = 2.0

_SEV_RANK: Dict[str, int] = {"Blocker": 3, "Major": 2, "Minor": 1}


def _extract_all_secs(val: Any) -> List[int]:
    """Extracts one or more section IDs from int, '22-23', or 'ALL'."""
    if val is None or isinstance(val, bool):
        return [0]
    if isinstance(val, int):
        return [val] if 0 <= val <= 28 else [0]
    s = normalize_digits_to_ascii(str(val)).strip()
    if not s or s.upper() == "ALL":
        return [0]
    m_range = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", s)
    if m_range:
        a, b = int(m_range.group(1)), int(m_range.group(2))
        if 1 <= a <= b <= 28:
            return list(range(a, b + 1))
    nums = [int(m.group(0)) for m in re.finditer(r"\d+", s) if 1 <= int(m.group(0)) <= 28]
    return nums if nums else [0]


def _coerce_sec(val: Any) -> int:
    return _extract_all_secs(val)[0]


def _normalize_sev(val: Any) -> str:
    """Normalize severity strings case-insensitively to Blocker / Major / Minor."""
    s = str(val or "Major").strip().lower()
    if s in {"blocker", "critical", "fatal"}:
        return "Blocker"
    if s == "minor":
        return "Minor"
    return "Major"


def _defect_fingerprint(d: Dict[str, Any]) -> str:
    """Normalized quote or issue fingerprint for collision-safe deduplication."""
    raw = str(d.get("quote") or d.get("issue") or "").strip().lower()
    return re.sub(r"\s+", " ", raw)[:120]


def should_skip_critic_on_delta(
    prev_critic_report: Optional[Dict[str, Any]],
    sections_to_patch: List[Any],
    critic_sections: set,
) -> bool:
    """
    Delta Re-Critique Gate: returns True when a critic already scored <= 2.0
    with 0 Blockers in the prior round AND none of its monitored sections were patched.
    """
    if not isinstance(prev_critic_report, dict):
        return False
    score = prev_critic_report.get("score")
    if not isinstance(score, (int, float)) or isinstance(score, bool) or score > APPROVAL_SCORE_THRESHOLD:
        return False
    defects = prev_critic_report.get("defects") or []
    if any(_normalize_sev(d.get("sev")) == "Blocker" or _coerce_sec(d.get("sec", 0)) == 0 for d in defects):
        return False
    patched_strs = {str(s) for s in (sections_to_patch or [])}
    monitored_strs = {str(s) for s in (critic_sections or set())}
    return patched_strs.isdisjoint(monitored_strs)


def aggregate_study_section(
    critic_reports: Sequence[Dict[str, Any]],
    deterministic_gate_report: Optional[Dict[str, Any]] = None,
    current_round: int = 1,
    output_path: Optional[str] = None,
    deterministic_only: bool = False,
    min_critics: int = 1,
) -> Dict[str, Any]:
    """Aggregates critic + deterministic gate defects with 0 LLM tokens (fail-closed)."""
    defect_index: Dict[Tuple[int, str, str], int] = {}
    merged_defects: List[Dict[str, Any]] = []

    expanded_patch_secs: set = set()

    def _add_defect(d: Dict[str, Any]) -> None:
        raw_secs = _extract_all_secs(d.get("sec", 0))
        expanded_patch_secs.update(s for s in raw_secs if s > 0)
        sec = raw_secs[0]
        code = str(d.get("code", "UNKNOWN"))
        sev = _normalize_sev(d.get("sev", "Major"))
        fp = _defect_fingerprint(d)
        key = (sec, code, fp)
        entry = {
            "sec": sec,
            "sev": sev,
            "code": code,
            "quote": str(d.get("quote", "")),
            "issue": str(d.get("issue", "")),
            "fix": str(d.get("fix", "")),
        }
        if key not in defect_index:
            defect_index[key] = len(merged_defects)
            merged_defects.append(entry)
        else:
            existing_idx = defect_index[key]
            if _SEV_RANK.get(sev, 0) > _SEV_RANK.get(merged_defects[existing_idx]["sev"], 0):
                merged_defects[existing_idx] = entry

    if deterministic_gate_report:
        for d in deterministic_gate_report.get("defects", []):
            _add_defect(d)

    scores: List[float] = []
    out_of_range_score = False
    for rep in critic_reports:
        sc = rep.get("score")
        if isinstance(sc, (int, float)) and not isinstance(sc, bool):
            f_sc = float(sc)
            if f_sc < 1.0 or f_sc > 9.0:
                out_of_range_score = True
                f_sc = min(9.0, max(1.0, f_sc))
            scores.append(f_sc)
        for d in rep.get("defects", []):
            _add_defect(d)

    blocker_count = sum(1 for d in merged_defects if d["sev"] == "Blocker")
    det_major_count = sum(
        1 for d in (deterministic_gate_report or {}).get("defects", [])
        if _normalize_sev(d.get("sev", "Major")) == "Major"
    )
    global_defects_present = any(d["sec"] == 0 for d in merged_defects)
    sections_to_patch = sorted(expanded_patch_secs)

    missing_critic_score = len(scores) < len(critic_reports)
    insufficient_critics = (not deterministic_only) and (len(scores) < min_critics)
    if deterministic_only:
        weighted_score: Optional[float] = round(sum(scores) / len(scores), 2) if scores else None
        approved = False
        stop_reason = (
            "DETERMINISTIC_GATE_PASSED_PENDING_CRITICS"
            if blocker_count == 0
            else "DETERMINISTIC_GATE_FAILED"
        )
    elif not scores or missing_critic_score or insufficient_critics:
        weighted_score = round(sum(scores) / len(scores), 2) if scores else None
        approved = False
        stop_reason = "CRITICS_PENDING_OR_MISSING"
    elif out_of_range_score:
        weighted_score = round(max(scores), 2)
        approved = False
        stop_reason = "MAX_REVISION_ROUNDS_REACHED" if current_round >= MAX_REVISION_ROUNDS else "REVISION_REQUIRED"
    else:
        base_score = (sum(scores) / len(scores)) + (0.3 * det_major_count)
        weighted_score = round(min(9.0, max(base_score, 2.5 if blocker_count > 0 else base_score)), 2)
        approved = (weighted_score <= APPROVAL_SCORE_THRESHOLD) and (max(scores) <= 2.5) and (blocker_count == 0)
        cap_reached = (current_round >= MAX_REVISION_ROUNDS) and not approved
        stop_reason = (
            "APPROVED_FUNDABLE"
            if approved
            else ("MAX_REVISION_ROUNDS_REACHED" if cap_reached else "REVISION_REQUIRED")
        )

    plan = {
        "schema_version": "2.0",
        "llm_tokens_used": 0,
        "current_round": current_round,
        "max_revision_rounds": MAX_REVISION_ROUNDS,
        "weighted_score": weighted_score,
        "blocker_count": blocker_count,
        "approved": approved,
        "stop_reason": stop_reason,
        "global_defects_present": global_defects_present,
        "sections_to_patch": sections_to_patch,
        "defects": merged_defects,
    }
    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)
    return plan


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Zero-Token Python SRO Aggregator CLI")
    parser.add_argument("--critics", nargs="*", default=[], help="Paths to Layer-2 critic JSON reports")
    parser.add_argument("--gate", default="", help="Path to DETERMINISTIC_GATE_REPORT.json")
    parser.add_argument("--round", type=int, default=1, help="Current revision round (1 or 2)")
    parser.add_argument("--min-critics", type=int, default=2, help="Minimum critic reports required for approval")
    parser.add_argument("--output", required=True, help="Output path for REVISION_PATCH_PLAN.json")
    args = parser.parse_args(argv)

    critic_reports: List[Dict[str, Any]] = []
    for cp in args.critics:
        if not cp:
            continue
        if not os.path.exists(cp):
            print(json.dumps({"error": f"MISSING_CRITIC_FILE: {cp}"}, ensure_ascii=False))
            return 2
        with open(cp, "r", encoding="utf-8") as f:
            critic_reports.append(json.load(f))

    gate_rep: Optional[Dict[str, Any]] = None
    if args.gate:
        if not os.path.exists(args.gate):
            print(json.dumps({"error": f"MISSING_GATE_FILE: {args.gate}"}, ensure_ascii=False))
            return 2
        with open(args.gate, "r", encoding="utf-8") as f:
            gate_rep = json.load(f)

    plan = aggregate_study_section(
        critic_reports,
        deterministic_gate_report=gate_rep,
        current_round=args.round,
        min_critics=args.min_critics,
        output_path=args.output,
        deterministic_only=(len(critic_reports) == 0),
    )
    print(json.dumps({
        "approved": plan.get("approved", False),
        "stop_reason": plan.get("stop_reason"),
        "weighted_score": plan.get("weighted_score"),
        "blocker_count": plan.get("blocker_count", 0),
        "sections_to_patch": plan.get("sections_to_patch", []),
    }, ensure_ascii=False))
    return 0 if plan.get("approved") else 1


if __name__ == "__main__":
    raise SystemExit(main())
