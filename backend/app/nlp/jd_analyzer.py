"""Job Description Intelligence: extracts mandatory vs optional requirements and metadata."""

from __future__ import annotations

import re
from typing import Any

from backend.app.nlp.parser import DEGREE_PATTERNS
from backend.app.nlp.taxonomy import SKILL_TO_CATEGORY, extract_skills_with_categories

REQUIRED_CUES = re.compile(r"\b(required|must\s+have|mandatory|essential|minimum|proficient\s+in|core)\b", re.I)
PREFERRED_CUES = re.compile(r"\b(preferred|nice\s+to\s+have|bonus|plus|optional|desirable|good\s+to\s+have)\b", re.I)


def analyze_job_description(title: str, description: str, min_experience_years: float = 0.0) -> dict[str, Any]:
    """Extract structured mandatory/preferred skills, education, tools, location, and employment type."""
    all_skills, by_cat = extract_skills_with_categories(description)
    required_skills: list[str] = []
    preferred_skills: list[str] = []

    lines = [ln.strip() for ln in re.split(r"[\n.;]+", description) if ln.strip()]
    pref_text_parts: list[str] = []
    req_text_parts: list[str] = []

    for ln in lines:
        if PREFERRED_CUES.search(ln) and not REQUIRED_CUES.search(ln):
            pref_text_parts.append(ln)
        else:
            req_text_parts.append(ln)

    req_extracted, _ = extract_skills_with_categories(" ".join(req_text_parts))
    pref_extracted, _ = extract_skills_with_categories(" ".join(pref_text_parts))

    req_set = set(req_extracted)
    for sk in all_skills:
        if sk in pref_extracted and sk not in req_set:
            preferred_skills.append(sk)
        else:
            required_skills.append(sk)

    # Experience extraction if not explicitly overridden
    exp_match = re.search(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)", description, re.I)
    inferred_exp = float(exp_match.group(1)) if exp_match else 0.0
    effective_exp = min_experience_years if min_experience_years > 0 else inferred_exp

    education_reqs = [label for pat, label in DEGREE_PATTERNS if re.search(pat, description, re.I)]
    emp_type = "Not specified"
    for et in ("Full-time", "Part-time", "Internship", "Contract", "Remote", "Hybrid"):
        if re.search(rf"\b{re.escape(et)}\b", description, re.I):
            emp_type = et
            break

    loc_match = re.search(r"(?:location|based\s+in|office)\s*[:\-]\s*([A-Za-z0-9, ]{2,40})", description, re.I)
    location = loc_match.group(1).strip() if loc_match else "Not specified"

    responsibilities = [
        ln[:160]
        for ln in description.splitlines()
        if ln.strip() and len(ln.strip()) > 20 and not ln.strip().lower().startswith(("required", "preferred", "location"))
    ][:6]

    certifications = [
        c for c in ("AWS Certified", "Azure", "GCP", "PMP", "Google Data Analytics", "TensorFlow Developer")
        if c.lower() in description.lower()
    ]

    tools = [s for s in all_skills if SKILL_TO_CATEGORY.get(s) in ("Data Analytics", "Database Engineering", "DevOps", "Cloud Computing")]

    return {
        "title": title,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "all_skills": all_skills,
        "skills_by_category": by_cat,
        "min_experience_years": round(effective_exp, 1),
        "education_requirements": education_reqs,
        "certifications": certifications,
        "tools": tools,
        "employment_type": emp_type,
        "location": location,
        "responsibilities": responsibilities,
    }
