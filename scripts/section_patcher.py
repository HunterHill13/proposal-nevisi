#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
section_patcher.py - Surgical Single-Section Patcher (Phase 5 Remediation)

Maintains structured proposal_sections.json (keys "1".."28"), deterministically
renders proposal.md, and patches ONLY sections listed in REVISION_PATCH_PLAN.json.
Supports atomic writes and CLI (--init, --patch, --render).
"""

import argparse
import json
import os
import sys
import tempfile
import warnings
from typing import Dict, Optional

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

try:
    from core_policies import SECTION_SPECS, parse_proposal_sections
except ImportError:
    from scripts.core_policies import SECTION_SPECS, parse_proposal_sections


def _atomic_write_text(path: str, content: str) -> None:
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".part", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp_path, abs_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def render_proposal_markdown(sections: Dict[str, str]) -> str:
    """Deterministically renders proposal.md from proposal_sections.json ("1".."28")."""
    preamble = str(sections.get("_preamble") or sections.get("0") or sections.get(0) or "").strip()
    parts: list[str] = [preamble, ""] if preamble else ["# پیشنهاد طرح پژوهشی دانشگاهی (ساختار ۲۸ بخشی پژوهشیار)", ""]
    for sid in sorted(SECTION_SPECS.keys()):
        spec = SECTION_SPECS[sid]
        body = str(sections.get(str(sid)) or sections.get(sid) or "").strip()
        parts.append(f"## {sid}. {spec.fa_title}")
        parts.append(body)
        parts.append("")
        parts.append("---")
        parts.append("")
    return "\n".join(parts).strip() + "\n"


def apply_section_patches(
    sections: Dict[str, str],
    patched_sections: Dict[str, str],
    sections_json_path: Optional[str] = None,
    proposal_md_path: Optional[str] = None,
) -> Dict[str, str]:
    """Replaces ONLY the patched section keys in proposal_sections.json and re-renders proposal.md."""
    updated = {str(k): ("" if v is None else str(v)) for k, v in sections.items()}
    valid_keys = {str(i) for i in range(1, 29)}
    for k, v in patched_sections.items():
        key_str = str(k)
        if key_str not in valid_keys:
            raise ValueError(f"Invalid section key '{k}'; must be 1..28.")
        if updated and key_str not in updated:
            warnings.warn(f"Patch targets previously absent section key '{key_str}'.", UserWarning)
        if v is None:
            continue
        updated[key_str] = str(v).strip()

    if sections_json_path:
        _atomic_write_text(sections_json_path, json.dumps(updated, ensure_ascii=False, indent=2))

    if proposal_md_path:
        _atomic_write_text(proposal_md_path, render_proposal_markdown(updated))

    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description="Surgical 28-section proposal patcher")
    parser.add_argument("--init", metavar="PROPOSAL_MD", help="Initialize proposal_sections.json from proposal.md")
    parser.add_argument("--patch", metavar="PATCH_JSON", help="JSON file mapping section keys ('1'..'28') to new text")
    parser.add_argument("--render", action="store_true", help="Render proposal.md from proposal_sections.json")
    parser.add_argument("--sections-json", default="proposal_sections.json", help="Path to proposal_sections.json")
    parser.add_argument("--output-md", default="proposal.md", help="Path to rendered proposal.md")
    args = parser.parse_args()

    if args.init:
        with open(args.init, "r", encoding="utf-8") as f:
            parsed = parse_proposal_sections(f.read())
        sections = {str(k): v for k, v in parsed.items()}
        apply_section_patches(sections, {}, sections_json_path=args.sections_json)
        print(f"Initialized {len(sections)} sections -> {args.sections_json}")
        return

    if not os.path.exists(args.sections_json):
        print(f"Error: {args.sections_json} not found.", file=sys.stderr)
        sys.exit(1)

    with open(args.sections_json, "r", encoding="utf-8") as f:
        current = json.load(f)

    if args.patch:
        with open(args.patch, "r", encoding="utf-8") as f:
            patches = json.load(f)
        current = apply_section_patches(
            current,
            patches,
            sections_json_path=args.sections_json,
            proposal_md_path=args.output_md if args.render else None,
        )
        print(f"Patched {len(patches)} section(s) -> {args.sections_json}")
    elif args.render:
        _atomic_write_text(args.output_md, render_proposal_markdown(current))
        print(f"Rendered -> {args.output_md}")


if __name__ == "__main__":
    main()
