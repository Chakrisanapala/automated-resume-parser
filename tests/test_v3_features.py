"""Comprehensive unit and integration tests for TalentIQ v3.0.0 features."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.app.database.sql_studio import SAVED_SQL_QUERIES, execute_talent_sql, validate_readonly_sql
from backend.app.main import app
from backend.app.nlp.jd_analyzer import analyze_job_description
from backend.app.nlp.matcher import score_candidate_against_jd
from backend.app.nlp.parser import parse_resume_text
from backend.app.nlp.quality_lab import evaluate_resume_quality
from backend.app.nlp.skill_gap import analyze_skill_gaps
from backend.app.nlp.taxonomy import extract_skills_with_context


def test_context_disambiguation_java_vs_js_sql_vs_nosql_react_vs_rn():
    ctx = extract_skills_with_context("Built mobile apps using React Native and NoSQL MongoDB with JavaScript.")
    assert "React Native" in ctx["skills"]
    assert "React" not in ctx["skills"]
    assert "NoSQL" in ctx["skills"]
    assert "SQL" not in ctx["skills"]
    assert "JavaScript" in ctx["skills"]
    assert "Java" not in ctx["skills"]


def test_jd_mandatory_vs_preferred_and_skill_gap():
    jd = (
        "Required: Python, SQL, Pandas, FastAPI with 2+ years of experience. "
        "Preferred: Docker, Kubernetes, Tableau."
    )
    struct = analyze_job_description("Data Engineer", jd)
    assert "Python" in struct["required_skills"]
    assert "Docker" in struct["preferred_skills"]
    assert struct["min_experience_years"] == 2.0

    cand = parse_resume_text("Skills: Python, SQL, Power BI. Built ETL pipelines reducing latency by 40%.")
    gap = analyze_skill_gaps(cand, "Data Engineer", jd)
    assert "FastAPI" in gap["missing_mandatory_skills"]
    assert len(gap["learning_roadmap"]) > 0
    assert any(t["target_skill"] == "Tableau" for t in gap["transferable_skills"])


def test_quality_lab_and_pii_invariance():
    text = (
        "Priya Sharma\npriya@example.com\nlinkedin.com/in/priya\n"
        "Skills: Python, SQL, Pandas, scikit-learn\n"
        "Experience:\nBuilt ML pipeline that improved recall by 18% on 50,000 rows.\n"
        "Education:\nB.Tech Computer Science\nProjects:\nCustomer Churn Predictor"
    )
    c1 = parse_resume_text(text)
    q = evaluate_resume_quality(c1)
    assert q["overall_quality_score"] >= 50.0

    c2 = dict(c1)
    c2["name"] = "John Doe"
    c2["email"] = "john@example.org"
    s1 = score_candidate_against_jd(c1, "Data Scientist", "Required: Python, SQL, scikit-learn.")["overall_score"]
    s2 = score_candidate_against_jd(c2, "Data Scientist", "Required: Python, SQL, scikit-learn.")["overall_score"]
    assert s1 == s2


def test_sql_studio_security_and_saved_queries():
    for bad in [
        "DROP TABLE candidates_masked",
        "SELECT * FROM candidates",
        "COPY candidate_skills TO 'out.csv'",
        "SELECT 1; DELETE FROM candidate_skills",
    ]:
        with pytest.raises(ValueError):
            validate_readonly_sql(bad)

    for q in SAVED_SQL_QUERIES:
        res = execute_talent_sql(q["sql"], limit=20)
        assert res["row_count"] >= 0


def test_v3_api_endpoints():
    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        client.post("/api/resumes/seed-demo")
        res_list = client.get("/api/resumes").json()["candidates"]
        assert len(res_list) >= 1
        cid = res_list[0]["id"]

        assert client.patch(f"/api/resumes/{cid}", json={"experience_years": 2.5}).status_code == 200
        assert client.get(f"/api/quality/{cid}").status_code == 200
        assert client.post("/api/careers/explore", json={"candidate_id": cid}).status_code == 200
        assert client.get("/api/sql/examples").status_code == 200
        assert client.post("/api/sql/execute", json={"query": SAVED_SQL_QUERIES[0]["sql"]}).status_code == 200
        assert client.post("/api/ai/ask", json={"question": "How can I improve?", "candidate_id": cid}).status_code == 200
        for fmt in ("csv", "excel", "pdf", "json"):
            resp = client.post(
                "/api/export/match-report",
                json={"jd_title": "Data Analyst", "jd_text": "Required: Python, SQL, Pandas.", "format": fmt, "privacy_mode": True},
            )
            assert resp.status_code == 200
            assert len(resp.content) > 50
