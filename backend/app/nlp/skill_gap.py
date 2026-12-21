"""Skill Gap Intelligence & Explainable Learning Roadmap."""

from __future__ import annotations

from typing import Any

from backend.app.nlp.jd_analyzer import analyze_job_description
from backend.app.nlp.taxonomy import RELATED_SKILL_CLUSTERS, SKILL_ROADMAP_META, SKILL_TO_CATEGORY


def analyze_skill_gaps(candidate: dict[str, Any], jd_title: str, jd_text: str, min_exp: float = 0.0) -> dict[str, Any]:
    """Identify mandatory/preferred gaps, transferable skills, and an ordered learning roadmap."""
    jd_struct = analyze_job_description(jd_title, jd_text, min_exp)
    cand_skills = set(candidate.get("skills") or [])
    context_notes = list(candidate.get("context_notes") or [])

    existing_relevant = [s for s in jd_struct["all_skills"] if s in cand_skills]
    missing_mandatory = [s for s in jd_struct["required_skills"] if s not in cand_skills]
    missing_preferred = [s for s in jd_struct["preferred_skills"] if s not in cand_skills]

    transferable: list[dict[str, str]] = []
    for missing in missing_mandatory + missing_preferred:
        related = [r for r in RELATED_SKILL_CLUSTERS.get(missing, []) if r in cand_skills]
        if related:
            transferable.append({"target_skill": missing, "candidate_has": ", ".join(related)})

    roadmap: list[dict[str, Any]] = []
    ordered_missing = missing_mandatory + missing_preferred
    for idx, sk in enumerate(ordered_missing[:8], start=1):
        meta = SKILL_ROADMAP_META.get(
            sk,
            {
                "prereq": [],
                "hours": 15,
                "activity": f"Complete hands-on exercises and documentation review for {sk}.",
                "project": f"Applied {sk} Mini-Project with GitHub README & Tests",
            },
        )
        priority = "High (Mandatory)" if sk in missing_mandatory else "Medium (Preferred)"
        roadmap.append(
            {
                "step": idx,
                "skill": sk,
                "category": SKILL_TO_CATEGORY.get(sk, "General"),
                "priority": priority,
                "prerequisites": meta["prereq"],
                "estimated_hours": meta["hours"],
                "practice_activity": meta["activity"],
                "project_idea": meta["project"],
            }
        )

    total_hours = sum(r["estimated_hours"] for r in roadmap)
    return {
        "candidate_id": candidate.get("id"),
        "candidate_name": candidate.get("name"),
        "jd_title": jd_title,
        "existing_relevant_skills": existing_relevant,
        "missing_mandatory_skills": missing_mandatory,
        "missing_preferred_skills": missing_preferred,
        "transferable_skills": transferable,
        "skills_needing_stronger_evidence": context_notes,
        "learning_roadmap": roadmap,
        "estimated_total_hours": total_hours,
        "assumptions_disclaimer": (
            "Learning hours assume 10-12 hrs/week of focused self-study and project work. "
            "Completing a roadmap builds verifiable skills but does not guarantee employment."
        ),
    }
