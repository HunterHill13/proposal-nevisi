#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
token_tracker.py - LLM Token Telemetry & Reporting (Phase 5 Remediation)

Records stage, model_tier, input_tokens, cached_tokens, and output_tokens
into RUN_TOKEN_REPORT.json and prints a concise summary table.
"""

import json
import os
import tempfile
from typing import Any, Dict, List, Optional


class TokenTracker:
    def __init__(self, budget_ceiling_tokens: int = 120000) -> None:
        self.budget_ceiling_tokens: int = max(0, int(budget_ceiling_tokens))
        self.events: List[Dict[str, Any]] = []

    def record(
        self,
        stage: str,
        model_tier: str,
        input_tokens: int,
        cached_tokens: int = 0,
        output_tokens: int = 0,
    ) -> None:
        in_tok = max(0, int(input_tokens or 0))
        cached_tok = min(in_tok, max(0, int(cached_tokens or 0)))
        self.events.append({
            "stage": stage,
            "model_tier": model_tier,
            "input_tokens": in_tok,
            "cached_tokens": cached_tok,
            "output_tokens": max(0, int(output_tokens or 0)),
        })

    def summary(self) -> Dict[str, Any]:
        tot_in = sum(max(0, int(e.get("input_tokens") or 0)) for e in self.events)
        tot_cached = sum(max(0, int(e.get("cached_tokens") or 0)) for e in self.events)
        tot_out = sum(max(0, int(e.get("output_tokens") or 0)) for e in self.events)
        total = tot_in + tot_out
        return {
            "budget_ceiling_tokens": self.budget_ceiling_tokens,
            "total_input_tokens": tot_in,
            "total_cached_tokens": tot_cached,
            "total_output_tokens": tot_out,
            "total_tokens": total,
            "within_budget": total <= self.budget_ceiling_tokens,
            "events": list(self.events),
        }

    def save(self, output_path: str) -> Dict[str, Any]:
        rep = self.summary()
        abs_path = os.path.abspath(output_path)
        parent = os.path.dirname(abs_path)
        os.makedirs(parent, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".part", dir=parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(rep, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, abs_path)
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise
        return rep


def main(argv: Optional[List[str]] = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="LLM Token Telemetry Tracker CLI")
    parser.add_argument("--report", required=True, help="Path to RUN_TOKEN_REPORT.json")
    parser.add_argument("--record-stage", default="", help="Stage name to record")
    parser.add_argument("--model-tier", default="tier_fast_cheap", help="Model tier used")
    parser.add_argument("--in", dest="input_tokens", type=int, default=0, help="Input tokens")
    parser.add_argument("--cached", dest="cached_tokens", type=int, default=0, help="Cached input tokens")
    parser.add_argument("--out", dest="output_tokens", type=int, default=0, help="Output tokens")
    parser.add_argument("--budget-cap", type=int, default=None, help="Token budget ceiling")
    args = parser.parse_args(argv)

    existing_events: List[Dict[str, Any]] = []
    existing_cap: Optional[int] = None
    if os.path.exists(args.report):
        with open(args.report, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if isinstance(existing, dict):
            existing_events = list(existing.get("events") or [])
            if existing.get("budget_ceiling_tokens") is not None:
                existing_cap = int(existing["budget_ceiling_tokens"])

    effective_cap = (
        int(args.budget_cap)
        if args.budget_cap is not None
        else (existing_cap if existing_cap is not None else 120000)
    )
    tracker = TokenTracker(budget_ceiling_tokens=effective_cap)
    tracker.events = existing_events

    if args.record_stage:
        tracker.record(
            stage=args.record_stage,
            model_tier=args.model_tier,
            input_tokens=args.input_tokens,
            cached_tokens=args.cached_tokens,
            output_tokens=args.output_tokens,
        )

    rep = tracker.save(args.report)
    print(json.dumps({
        "total_tokens": rep["total_tokens"],
        "budget_ceiling_tokens": rep["budget_ceiling_tokens"],
        "within_budget": rep["within_budget"],
    }, ensure_ascii=False))
    return 0 if rep["within_budget"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
