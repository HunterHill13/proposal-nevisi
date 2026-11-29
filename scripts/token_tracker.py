#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
token_tracker.py - LLM Token Telemetry & Reporting (Phase 5 Remediation)

Records stage, model_tier, input_tokens, cached_tokens, and output_tokens
into RUN_TOKEN_REPORT.json and prints a concise summary table.
"""

import json
import os
from typing import Any, Dict, List, Optional


class TokenTracker:
    def __init__(self, budget_ceiling_tokens: int = 120000) -> None:
        self.budget_ceiling_tokens: int = int(budget_ceiling_tokens)
        self.events: List[Dict[str, Any]] = []

    def record(
        self,
        stage: str,
        model_tier: str,
        input_tokens: int,
        cached_tokens: int = 0,
        output_tokens: int = 0,
    ) -> None:
        self.events.append({
            "stage": stage,
            "model_tier": model_tier,
            "input_tokens": int(input_tokens),
            "cached_tokens": int(cached_tokens),
            "output_tokens": int(output_tokens),
        })

    def summary(self) -> Dict[str, Any]:
        tot_in = sum(e["input_tokens"] for e in self.events)
        tot_cached = sum(e["cached_tokens"] for e in self.events)
        tot_out = sum(e["output_tokens"] for e in self.events)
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
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=2)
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
    parser.add_argument("--budget-cap", type=int, default=120000, help="Token budget ceiling")
    args = parser.parse_args(argv)

    tracker = TokenTracker(budget_ceiling_tokens=args.budget_cap)
    if os.path.exists(args.report):
        with open(args.report, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if isinstance(existing, dict):
            tracker.events = list(existing.get("events") or [])
            if existing.get("budget_ceiling_tokens"):
                tracker.budget_ceiling_tokens = int(args.budget_cap or existing["budget_ceiling_tokens"])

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
