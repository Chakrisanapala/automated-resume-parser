"""Tests for NLP skill extraction, date-range experience parsing, PII masking, and JD matching."""

from __future__ import annotations

from backend.app.evaluation.benchmark import run_benchmark
from backend.app.nlp.matcher import score_candidate_against_jd
from backend.app.nlp.parser import mask_pii, parse_resume_text
from backend.app.nlp.taxonomy import extract_skills_with_categories


def test_symbol_and_alias_skill_extraction():
    text = "Proficient in C++, C#, Node.js, sklearn, postgres, PowerBI, and CI/CD pipelines."
    skills, by_cat = extract_skills_with_categories(text)
    for expected in ("C++", "C#", "Node.js", "scikit-learn", "PostgreSQL", "Power BI", "CI/CD"):
        assert expected in skills, f"Missing {expected} in {skills}"
    assert "Software Engineering" in by_cat
    assert "AI & Machine Learning" in by_cat


def test_date_range_experience_merges_overlaps():
    text = """
    Experience
    Data Analyst | Acme | Jan 2022 - Dec 2023
    ML Intern | Beta | Jun 2023 - Jun 2024
    """
    parsed = parse_resume_text(text)
    # Jan 2022 to Jun 2024 = ~2.4-2.5 years (not 3.0 years double-counted)
    assert 2.2 <= parsed["experience_years"] <= 2.6


def test_pii_masking_and_jd_matching():
    cand = parse_resume_text(
        "Aarav Sharma\naarav@example.com | +91 98765 43210\n"
        "Skills: Python, SQL, Pandas, Tableau, Power BI\n"
        "Experience: 2 years of experience\nEducation: B.Tech"
    )
    cand["id"] = 1
    masked = mask_pii(cand)
    assert masked["email"] == "[REDACTED]"
    assert masked["phone"] == "[REDACTED]"
    assert masked["name"] == "Candidate #1"

    match = score_candidate_against_jd(
        cand,
        jd_title="Data Analyst",
        jd_text="Need Python, SQL, Pandas, Tableau, Docker",
        min_experience_years=1.0,
    )
    assert 0.0 <= match["overall_score"] <= 100.0
    assert "Python" in match["matched_skills"]
    assert "Docker" in match["missing_skills"]


def test_benchmark_achieves_high_f1():
    res = run_benchmark()
    assert res["sample_count"] >= 6
    assert res["skill_extraction_micro"]["f1"] >= 0.90
    assert res["jd_top1_accuracy"] >= 0.90
