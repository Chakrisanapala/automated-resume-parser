"""Explainable Resume-to-Job-Description Matching & Multi-Method Comparison.

Explicitly avoids sensitive personal attributes (name, email, phone, gender, age) in scoring.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.nlp.jd_analyzer import analyze_job_description
from backend.app.nlp.taxonomy import RELATED_SKILL_CLUSTERS


def _bm25_similarity_pct(cand_doc: str, jd_doc: str) -> float:
    """Compute a normalized BM25-style lexical relevance score (0-100) between resume and JD."""
    cand_tokens = re.findall(r"[a-z0-9_+.#]+", cand_doc.lower())
    jd_tokens = re.findall(r"[a-z0-9_+.#]+", jd_doc.lower())
    if not cand_tokens or not jd_tokens:
        return 0.0
    tf = Counter(cand_tokens)
    avg_dl = max(len(cand_tokens), 120)
    dl = len(cand_tokens)
    k1 = 1.5
    b = 0.75
    score = 0.0
    unique_jd = set(jd_tokens)
    for term in unique_jd:
        f = tf.get(term, 0)
        if f > 0:
            idf = math.log(1.0 + 1.0)
            score += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * (dl / avg_dl)))
    max_possible = max(len(unique_jd) * math.log(2.0) * 1.6, 1e-6)
    return round(max(0.0, min(100.0, (score / max_possible) * 100.0)), 2)


def score_candidate_against_jd(
    candidate: dict[str, Any],
    jd_title: str,
    jd_text: str,
    min_experience_years: float = 0.0,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compute an explainable, job-criteria-only alignment score (0-100) with evidence."""
    w = weights or {"skills": 0.50, "semantic": 0.25, "experience": 0.15, "education_projects": 0.10}
    total_w = sum(w.values()) or 1.0
    w = {k: v / total_w for k, v in w.items()}

    jd_struct = analyze_job_description(jd_title, jd_text, min_experience_years)
    req_skills = jd_struct["required_skills"]
    pref_skills = jd_struct["preferred_skills"]
    jd_all = set(jd_struct["all_skills"])
    jd_by_cat = jd_struct["skills_by_category"]

    cand_skills = list(candidate.get("skills") or [])
    cand_set = set(cand_skills)

    matched_required = sorted(set(req_skills) & cand_set)
    matched_preferred = sorted(set(pref_skills) & cand_set)
    matched_skills = sorted(jd_all & cand_set)
    missing_skills = sorted(jd_all - cand_set)
    extra_skills = sorted(cand_set - jd_all)

    partially_matched = []
    for miss in missing_skills:
        rel = [r for r in RELATED_SKILL_CLUSTERS.get(miss, []) if r in cand_set]
        if rel:
            partially_matched.append({"missing": miss, "related_present": rel})

    req_cov = (len(matched_required) / len(req_skills) * 100.0) if req_skills else 50.0
    pref_cov = (len(matched_preferred) / len(pref_skills) * 100.0) if pref_skills else req_cov
    skill_score = 0.75 * req_cov + 0.25 * pref_cov if jd_all else 50.0

    # TF-IDF Cosine + BM25 relevance — strictly excludes PII (name/email/phone/links)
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

    bm25_pct = _bm25_similarity_pct(cand_doc, jd_doc)
    semantic_pct = round(0.55 * tfidf_pct + 0.45 * bm25_pct, 2)

    # Experience alignment
    eff_min_exp = jd_struct["min_experience_years"]
    cand_exp = float(candidate.get("experience_years") or 0.0)
    if eff_min_exp <= 0:
        exp_score = 100.0
    elif cand_exp >= eff_min_exp:
        exp_score = 100.0
    else:
        exp_score = max(0.0, (cand_exp / eff_min_exp) * 100.0)

    # Education & Projects/Certs alignment
    jd_edu = set(jd_struct["education_requirements"])
    cand_edu = set(candidate.get("education") or [])
    edu_score = 100.0 if (not jd_edu or (jd_edu & cand_edu)) else 40.0
    has_projects = bool(candidate.get("projects"))
    has_certs = bool(candidate.get("certifications"))
    proj_cert_score = (60.0 if has_projects else 20.0) + (40.0 if has_certs else 20.0)
    edu_proj_score = 0.5 * edu_score + 0.5 * proj_cert_score

    overall = round(
        w.get("skills", 0.5) * skill_score
        + w.get("semantic", 0.25) * semantic_pct
        + w.get("experience", 0.15) * exp_score
        + w.get("education_projects", 0.10) * edu_proj_score,
        2,
    )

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

    evidence_map = candidate.get("evidence_snippets") or {}
    requirement_explanations = [
        {
            "requirement": sk,
            "type": "Mandatory" if sk in req_skills else "Preferred",
            "status": "Matched" if sk in cand_set else ("Partial" if any(p["missing"] == sk for p in partially_matched) else "Missing"),
            "evidence": evidence_map.get(sk, "No explicit resume line matched." if sk not in cand_set else "Skill detected in resume."),
        }
        for sk in (req_skills + pref_skills)
    ]

    recommendations = []
    if missing_skills:
        recommendations.append(f"Priority skill gaps for '{jd_title}': {', '.join(missing_skills[:5])}.")
    if eff_min_exp > 0 and cand_exp < eff_min_exp:
        recommendations.append(
            f"Candidate has {cand_exp} yrs vs {eff_min_exp} yrs target; highlight project depth."
        )
    if candidate.get("context_notes"):
        recommendations.append("Some matched skills appear only in coursework context; add project evidence.")
    if not recommendations:
        recommendations.append("Strong alignment across required technical skills, experience, and project evidence.")

    return {
        "candidate_id": candidate.get("id"),
        "candidate_name": candidate.get("name"),
        "jd_title": jd_title,
        "overall_score": overall,
        "breakdown": {
            "skill_coverage_pct": round(skill_score, 2),
            "required_skill_coverage_pct": round(req_cov, 2),
            "preferred_skill_coverage_pct": round(pref_cov, 2),
            "tfidf_similarity_pct": round(tfidf_pct, 2),
            "bm25_relevance_pct": round(bm25_pct, 2),
            "semantic_relevance_pct": semantic_pct,
            "experience_alignment_pct": round(exp_score, 2),
            "education_project_pct": round(edu_proj_score, 2),
            "weights": {k: round(v, 3) for k, v in w.items()},
        },
        "method_comparison": {
            "keyword_only_pct": round(skill_score, 2),
            "tfidf_only_pct": round(tfidf_pct, 2),
            "bm25_only_pct": round(bm25_pct, 2),
            "hybrid_explainable_pct": overall,
        },
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "partially_matched": partially_matched,
        "extra_skills": extra_skills[:12],
        "category_breakdown": category_breakdown,
        "requirement_explanations": requirement_explanations,
        "recommendations": recommendations,
        "disclaimer": (
            "Score reflects transparent document-to-job alignment based solely on skills, experience, "
            "and text relevance (excluding PII/protected attributes). It does not predict employability "
            "or automate hiring decisions."
        ),
    }
