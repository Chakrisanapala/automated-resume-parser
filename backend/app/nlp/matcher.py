"""Explainable Resume-to-Job-Description Matching & Skill-Gap Analysis.

Explicitly avoids sensitive personal attributes (name, email, phone, gender, age) in scoring.
"""

from __future__ import annotations

from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.nlp.taxonomy import extract_skills_with_categories


def score_candidate_against_jd(
    candidate: dict[str, Any],
    jd_title: str,
    jd_text: str,
    min_experience_years: float = 0.0,
) -> dict[str, Any]:
    """Compute an explainable, job-criteria-only relevance score (0-100) and skill-gap report."""
    jd_skills, jd_by_cat = extract_skills_with_categories(jd_text)
    cand_skills = list(candidate.get("skills") or [])
    cand_set = set(cand_skills)
    jd_set = set(jd_skills)

    matched_skills = sorted(cand_set & jd_set)
    missing_skills = sorted(jd_set - cand_set)
    extra_skills = sorted(cand_set - jd_set)

    # 1. Skill Coverage Score (55% weight)
    if jd_set:
        skill_score = (len(matched_skills) / len(jd_set)) * 100.0
    else:
        skill_score = 50.0

    # 2. TF-IDF Text Similarity (30% weight) — uses raw_text/skills only, never PII fields
    cand_doc = f"{' '.join(cand_skills)} {candidate.get('raw_text', '')}".strip()
    jd_doc = f"{jd_title} {jd_text}".strip()
    tfidf_pct = 0.0
    if cand_doc and jd_doc:
        try:
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=3000)
            mat = vec.fit_transform([cand_doc, jd_doc])
            sim = float(cosine_similarity(mat[0:1], mat[1:2])[0, 0])
            tfidf_pct = max(0.0, min(100.0, sim * 100.0))
        except ValueError:
            tfidf_pct = 0.0

    # 3. Experience Alignment Score (15% weight)
    cand_exp = float(candidate.get("experience_years") or 0.0)
    if min_experience_years <= 0:
        exp_score = 100.0
    elif cand_exp >= min_experience_years:
        exp_score = 100.0
    else:
        exp_score = max(0.0, (cand_exp / min_experience_years) * 100.0)

    overall = round(0.55 * skill_score + 0.30 * tfidf_pct + 0.15 * exp_score, 2)

    # Category-level gap breakdown
    category_breakdown = []
    for cat, req_list in jd_by_cat.items():
        cat_matched = [s for s in req_list if s in cand_set]
        category_breakdown.append(
            {
                "category": cat,
                "required": len(req_list),
                "matched": len(cat_matched),
                "coverage_pct": round(len(cat_matched) / len(req_list) * 100.0, 1),
            }
        )

    recommendations = []
    if missing_skills:
        top_missing = ", ".join(missing_skills[:5])
        recommendations.append(f"Priority skill gaps to address for '{jd_title}': {top_missing}.")
    if min_experience_years > 0 and cand_exp < min_experience_years:
        recommendations.append(
            f"Candidate has {cand_exp} yrs vs {min_experience_years} yrs target; highlight relevant project depth."
        )
    if not recommendations:
        recommendations.append("Strong alignment across required technical skills and experience criteria.")

    return {
        "candidate_id": candidate.get("id"),
        "candidate_name": candidate.get("name"),
        "jd_title": jd_title,
        "overall_score": overall,
        "breakdown": {
            "skill_coverage_pct": round(skill_score, 2),
            "tfidf_similarity_pct": round(tfidf_pct, 2),
            "experience_alignment_pct": round(exp_score, 2),
            "weights": {"skills": 0.55, "tfidf_similarity": 0.30, "experience": 0.15},
        },
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "extra_skills": extra_skills[:12],
        "category_breakdown": category_breakdown,
        "experience_years": cand_exp,
        "education": candidate.get("education", []),
        "recommendations": recommendations,
        "fairness_note": "Score uses job-relevant skills, text similarity, and experience only; personal attributes are excluded.",
    }
