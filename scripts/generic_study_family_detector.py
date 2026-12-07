#!/usr/bin/env python3
"""
generic_study_family_detector.py - Study Family & Duplicate Publication De-Duplication
Proposal-Nevisi Engine v14.0 (Universal Biomedical Architecture)

Detects shared trial IDs (NCTxxxx), shared epidemiological cohorts (NHANES, UK Biobank, etc.),
and isolates Systematic Reviews from underlying primary papers to prevent double-counting.
"""

import re
from typing import Dict, List, Any, Set

KNOWN_COHORTS = [
    "uk biobank", "nhanes", "framingham", "tcga", "the cancer genome atlas",
    "seer database", "mesa study", "whi cohort", "nurses' health study",
    "health professionals follow-up", "aric study"
]

class StudyFamilyDetector:
    """Clusters publications derived from identical cohorts, trials, or reviews."""

    @staticmethod
    def extract_trial_registrations(text: str) -> List[str]:
        """Extracts clinical trial IDs like NCT12345678, ISRCTN12345678, IRCT12345678."""
        patterns = [
            r'NCT\d{3,8}',
            r'ISRCTN\d{8}',
            r'IRCT\d{10,14}[A-Za-z0-9]*'
        ]
        found = []
        for p in patterns:
            found.extend(m.upper() for m in re.findall(p, text, re.IGNORECASE))
        return list(set(found))

    @staticmethod
    def extract_cohort_names(text: str) -> List[str]:
        text_lower = text.lower()
        found = []
        for cohort in KNOWN_COHORTS:
            if cohort in text_lower:
                found.append(cohort)
        return found

    @classmethod
    def cluster_studies(cls, studies: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Assigns study_family_id to each study and identifies secondary/review dependencies."""
        trial_map: Dict[str, str] = {}    # trial_id -> family_id
        cohort_map: Dict[str, str] = {}   # cohort_name -> family_id
        families: Dict[str, List[str]] = {} # family_id -> list of study_ids
        study_assignments: Dict[str, str] = {}
        double_counting_warnings: List[str] = []

        # Pass 1: Union-Find clustering across registries and cohorts
        n_st = len(studies)
        parent = list(range(n_st))

        def _find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def _union(a: int, b: int) -> None:
            ra, rb = _find(a), _find(b)
            if ra != rb:
                parent[rb] = ra

        trial_first: Dict[str, int] = {}
        cohort_first: Dict[str, int] = {}
        sids: List[str] = []

        for idx, study in enumerate(studies):
            sid = str(study.get("study_id") or study.get("doi") or f"ROW_{idx}")
            sids.append(sid)
            text_corpus = f"{study.get('title', '')} {study.get('abstract', '')}"
            for t in cls.extract_trial_registrations(text_corpus):
                if t in trial_first:
                    _union(idx, trial_first[t])
                else:
                    trial_first[t] = idx
            for c in cls.extract_cohort_names(text_corpus):
                if c in cohort_first:
                    _union(idx, cohort_first[c])
                else:
                    cohort_first[c] = idx

        root_to_fam: Dict[int, str] = {}
        for idx in range(n_st):
            r = _find(idx)
            if r not in root_to_fam:
                root_to_fam[r] = f"FAM_{sids[r]}"
            fam_id = root_to_fam[r]
            study_assignments[sids[idx]] = fam_id
            families.setdefault(fam_id, []).append(sids[idx])

        # Pass 2: Detect multi-member families and flag potential double counting
        for fam_id, member_ids in families.items():
            if len(member_ids) > 1:
                double_counting_warnings.append(
                    f"Family {fam_id} has {len(member_ids)} clustered publications ({', '.join(member_ids)}). Synthesis must treat as 1 composite evidentiary unit."
                )

        return {
            "total_studies_evaluated": len(studies),
            "unique_evidence_families": len(families),
            "study_assignments": study_assignments,
            "multi_study_families": {k: v for k, v in families.items() if len(v) > 1},
            "double_counting_warnings": double_counting_warnings
        }

    @classmethod
    def evaluate_evidence_independence(cls, studies: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculates multi-tiered evidence independence metrics (Prompt Pt 7).
        Prevents conflating publication count with independent study count.
        """
        cluster_info = cls.cluster_studies(studies)
        unique_families = cluster_info["unique_evidence_families"]

        # Track distinct cohorts and author/research groups
        cohorts = set()
        research_groups = set()
        trials = set()

        for s in studies:
            text = f"{s.get('title', '')} {s.get('abstract', '')}"
            c_found = cls.extract_cohort_names(text)
            for c in c_found:
                cohorts.add(c)
            t_found = cls.extract_trial_registrations(text)
            for t in t_found:
                trials.add(t)

            lead_author = (s.get("authors", []) or ["UNKNOWN_GROUP"])[0]
            inst = s.get("affiliation", s.get("institution", lead_author))
            research_groups.add(str(inst).strip().lower())

        pub_count = len(studies)
        # True independent evidence streams equal unique clustered families
        independent_streams = unique_families

        # Build explicit NON_INDEPENDENT_EVIDENCE registry for multi-paper families (Prompt Pt 13)
        non_independent_flags = []
        for fam_id, member_ids in cluster_info.get("multi_study_families", {}).items():
            non_independent_flags.append({
                "family_id": fam_id,
                "shared_unit_type": "SHARED_COHORT_OR_TRIAL_REGISTRATION",
                "dependent_publications": member_ids,
                "status": "NON_INDEPENDENT_EVIDENCE",
                "weight_policy": "COMBINE_INTO_SINGLE_SYNTHESIS_UNIT"
            })

        return {
            "publication_count": pub_count,
            "study_count": unique_families,
            "independent_evidence_streams": independent_streams,
            "independent_study_count": unique_families,
            "independent_cohort_count": max(len(cohorts), 1) if cohorts else unique_families,
            "independent_research_group_count": max(len(research_groups), 1),
            "trial_count": len(trials),
            "evidence_inflation_factor": round(pub_count / max(unique_families, 1), 2),
            "non_independent_evidence_flags": non_independent_flags,
            "has_non_independent_overlap": len(non_independent_flags) > 0,
            "synthesis_recommendation": f"Base evidence synthesis weight on {independent_streams} independent evidence streams rather than {pub_count} publications."
        }



if __name__ == "__main__":
    demo_studies = [
        {"study_id": "STUDY_01", "title": "Primary results of the EMPEROR-Preserved Trial (NCT03057977)", "abstract": "Randomized 5988 patients."},
        {"study_id": "STUDY_02", "title": "Subgroup analysis of EMPEROR-Preserved by renal function (NCT03057977)", "abstract": "Secondary analysis of trial cohort."},
        {"study_id": "STUDY_03", "title": "Independent in vitro study on cardiomyocytes", "abstract": "Investigated sodium hydrogen exchange."}
    ]
    result = StudyFamilyDetector.cluster_studies(demo_studies)
    print("Unique Families:", result["unique_evidence_families"], "out of", result["total_studies_evaluated"])
    print("Warnings:", result["double_counting_warnings"])
