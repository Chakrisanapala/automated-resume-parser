"""TalentIQ Resume Document Quality & ATS Compatibility Lab.

Evaluates document structure, readability, quantified impact, and parsing risks.
Does not claim to reproduce proprietary commercial ATS algorithms.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "analyzed", "automated",
    "engineered", "optimized", "reduced", "improved", "led", "created", "deployed",
    "evaluated", "validated", "architected", "migrated", "trained", "queried",
}


def evaluate_resume_quality(candidate: dict[str, Any]) -> dict[str, Any]:
    """Compute TalentIQ's transparent document quality & parsing compatibility assessment."""
    raw = str(candidate.get("raw_text") or "")
    sections = candidate.get("sections") or {}
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    words = re.findall(r"\b\w+\b", raw)
    word_count = len(words)

    # 1. Section Completeness (25 pts)
    expected_sections = ["skills", "experience", "education", "projects"]
    present_sections = [s for s in expected_sections if s in sections and len(sections[s]) > 15]
    section_score = round((len(present_sections) / len(expected_sections)) * 25.0, 1)

    # 2. Contact & Links Availability (15 pts)
    has_email = bool(candidate.get("email") and candidate.get("email") != "Not found")
    has_phone = bool(candidate.get("phone") and candidate.get("phone") != "Not found")
    has_links = bool((candidate.get("linkedin") and candidate["linkedin"] != "Not found") or (candidate.get("github") and candidate["github"] != "Not found"))
    contact_score = (6.0 if has_email else 0.0) + (4.0 if has_phone else 0.0) + (5.0 if has_links else 0.0)

    # 3. Quantified Achievements (20 pts)
    quant_lines = [ln for ln in lines if re.search(r"\b\d+(?:\.\d+)?%|\$\d+|\b\d+x\b|\b\d{2,}\+?\s*(?:users|rows|records|ms|hours|models|queries)", ln, re.I)]
    quant_score = round(min(20.0, len(quant_lines) * 5.0), 1)

    # 4. Action Verbs & Active Voice (15 pts)
    found_verbs = sorted({w.lower() for w in words if w.lower() in ACTION_VERBS})
    verb_score = round(min(15.0, len(found_verbs) * 2.0), 1)

    # 5. Readability & Length Balance (15 pts)
    if 250 <= word_count <= 950:
        length_score = 15.0
    elif 150 <= word_count < 250 or 950 < word_count <= 1300:
        length_score = 10.0
    else:
        length_score = 5.0

    # 6. Parsing Cleanliness & Duplicate Check (10 pts)
    line_counts = Counter(ln.lower() for ln in lines if len(ln) > 20)
    duplicates = [ln for ln, cnt in line_counts.items() if cnt > 1]
    clean_score = 10.0 if not duplicates else max(4.0, 10.0 - 2.0 * len(duplicates))

    total_score = round(section_score + contact_score + quant_score + verb_score + length_score + clean_score, 1)

    recommendations: list[dict[str, str]] = []
    missing_secs = [s for s in expected_sections if s not in present_sections]
    if missing_secs:
        recommendations.append({
            "area": "Section Structure",
            "issue": f"Missing or thin sections: {', '.join(missing_secs)}.",
            "evidence": f"Detected sections: {', '.join(sections.keys()) or 'header only'}.",
            "action": "Add clear standard headings (Experience, Projects, Skills, Education) for reliable ATS parsing.",
        })
    if len(quant_lines) < 3:
        recommendations.append({
            "area": "Quantified Impact",
            "issue": f"Only {len(quant_lines)} quantified achievement lines detected.",
            "evidence": quant_lines[0][:120] if quant_lines else "No %, latency, scale, or count metrics found.",
            "action": "Quantify impact in bullets (e.g., 'Reduced SQL query latency by 35%' or 'Analyzed 50,000+ rows').",
        })
    if len(found_verbs) < 5:
        recommendations.append({
            "area": "Action Verbs",
            "issue": f"Only {len(found_verbs)} strong engineering/analytics action verbs found.",
            "evidence": ", ".join(found_verbs) or "None detected.",
            "action": "Start bullet points with strong verbs like Built, Designed, Automated, Analyzed, Optimized.",
        })
    if duplicates:
        recommendations.append({
            "area": "Duplicate Content",
            "issue": f"Detected {len(duplicates)} repeated line(s).",
            "evidence": duplicates[0][:120],
            "action": "Remove duplicated text blocks that can inflate or confuse keyword parsers.",
        })
    if word_count < 200 or word_count > 1200:
        recommendations.append({
            "area": "Length & Density",
            "issue": f"Resume word count is {word_count} words (recommended 250-950 for 1-2 pages).",
            "evidence": f"Total extracted words: {word_count}.",
            "action": "Tighten verbose descriptions or expand thin project/experience descriptions.",
        })

    return {
        "candidate_id": candidate.get("id"),
        "candidate_name": candidate.get("name"),
        "overall_quality_score": total_score,
        "word_count": word_count,
        "components": {
            "section_completeness_25": section_score,
            "contact_links_15": contact_score,
            "quantified_impact_20": quant_score,
            "action_verbs_15": verb_score,
            "readability_length_15": length_score,
            "parsing_cleanliness_10": clean_score,
        },
        "present_sections": present_sections,
        "quantified_examples": quant_lines[:5],
        "action_verbs_found": found_verbs[:12],
        "duplicate_lines_count": len(duplicates),
        "recommendations": recommendations,
        "disclaimer": (
            "This is TalentIQ's own transparent document quality and parsing compatibility assessment, "
            "not a simulation of any proprietary commercial ATS."
        ),
    }
