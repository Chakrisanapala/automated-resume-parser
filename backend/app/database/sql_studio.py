"""Sandboxed Read-Only DuckDB SQL Analytics Studio over TalentIQ SQLite tables."""

from __future__ import annotations

import re
import time
from typing import Any

import duckdb

from backend.app.core.config import DB_PATH
from backend.app.database.sqlite_store import get_conn, init_db

FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|COPY|EXPORT|IMPORT|PRAGMA|INSTALL|LOAD|CALL|EXEC|EXECUTE|SET|VACUUM)\b",
    re.IGNORECASE,
)

SAVED_SQL_QUERIES: list[dict[str, str]] = [
    {
        "id": "top_skills_rank",
        "title": "Top Skills Ranked (Window Function)",
        "description": "Ranks candidate skills by frequency and share of total skill mentions using DENSE_RANK().",
        "sql": """WITH skill_counts AS (
    SELECT skill_name, category, COUNT(*) AS candidate_count
    FROM candidate_skills
    GROUP BY skill_name, category
)
SELECT
    DENSE_RANK() OVER (ORDER BY candidate_count DESC) AS skill_rank,
    skill_name,
    category,
    candidate_count,
    ROUND(100.0 * candidate_count / SUM(candidate_count) OVER (), 2) AS share_pct
FROM skill_counts
ORDER BY candidate_count DESC, skill_name ASC
LIMIT 20;""",
    },
    {
        "id": "category_summary",
        "title": "Skill Category Coverage (GROUP BY + HAVING)",
        "description": "Summarizes distinct skills and candidate mentions per taxonomy domain.",
        "sql": """SELECT
    category,
    COUNT(DISTINCT skill_name) AS unique_skills,
    COUNT(*) AS total_mentions
FROM candidate_skills
GROUP BY category
HAVING COUNT(*) >= 1
ORDER BY total_mentions DESC;""",
    },
    {
        "id": "candidate_skill_breadth",
        "title": "Candidate Skill Breadth (PII-Masked JOIN)",
        "description": "Joins PII-masked candidates with skill counts and experience without exposing names/emails.",
        "sql": """SELECT
    c.candidate_label,
    c.experience_years,
    c.word_count,
    COUNT(cs.skill_name) AS extracted_skills,
    COUNT(DISTINCT cs.category) AS domains_covered
FROM candidates_masked c
LEFT JOIN candidate_skills cs ON c.id = cs.candidate_id
GROUP BY c.id, c.candidate_label, c.experience_years, c.word_count
ORDER BY extracted_skills DESC, c.experience_years DESC;""",
    },
    {
        "id": "supply_demand_sql",
        "title": "Skill Supply vs JD Demand Gap (CTE + Subquery)",
        "description": "Compares candidate skill supply against saved job requirements.",
        "sql": """WITH supply AS (
    SELECT skill_name, COUNT(DISTINCT candidate_id) AS candidate_supply
    FROM candidate_skills
    GROUP BY skill_name
),
demand AS (
    SELECT skill_name, COUNT(DISTINCT jd_id) AS jd_demand
    FROM job_requirements
    GROUP BY skill_name
)
SELECT
    COALESCE(d.skill_name, s.skill_name) AS skill_name,
    COALESCE(d.jd_demand, 0) AS jd_demand,
    COALESCE(s.candidate_supply, 0) AS candidate_supply,
    COALESCE(d.jd_demand, 0) - COALESCE(s.candidate_supply, 0) AS net_gap
FROM demand d
FULL OUTER JOIN supply s ON d.skill_name = s.skill_name
ORDER BY net_gap DESC, jd_demand DESC
LIMIT 20;""",
    },
    {
        "id": "match_eval_history",
        "title": "Match Evaluations Summary (AVG & Window Rank)",
        "description": "Aggregates stored match evaluation scores by Job Description.",
        "sql": """SELECT
    jd_title,
    COUNT(*) AS evaluations_run,
    ROUND(AVG(overall_score), 2) AS avg_alignment_score,
    ROUND(MAX(overall_score), 2) AS max_alignment_score,
    ROUND(AVG(skill_coverage_pct), 2) AS avg_skill_coverage_pct
FROM match_evaluations
GROUP BY jd_title
ORDER BY avg_alignment_score DESC;""",
    },
    {
        "id": "processing_telemetry",
        "title": "Resume Parsing Latency & Success Rate",
        "description": "Measures parser throughput, average latency (ms), and success counts by file extension.",
        "sql": """SELECT
    file_ext,
    COUNT(*) AS total_runs,
    SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS succeeded,
    ROUND(AVG(latency_ms), 2) AS avg_latency_ms,
    ROUND(MAX(latency_ms), 2) AS max_latency_ms
FROM processing_events
GROUP BY file_ext
ORDER BY total_runs DESC;""",
    },
    {
        "id": "experience_bands_sql",
        "title": "Experience Band Distribution (CASE WHEN)",
        "description": "Groups anonymized candidates into experience tiers.",
        "sql": """SELECT
    CASE
        WHEN experience_years <= 0 THEN '0 yrs (Fresher)'
        WHEN experience_years <= 2 THEN '0.1-2 yrs'
        WHEN experience_years <= 5 THEN '2.1-5 yrs'
        ELSE '5+ yrs'
    END AS experience_band,
    COUNT(*) AS candidates,
    ROUND(AVG(word_count), 0) AS avg_word_count
FROM candidates_masked
GROUP BY experience_band
ORDER BY candidates DESC;""",
    },
    {
        "id": "top_candidates_per_domain",
        "title": "Top Skills per Category (ROW_NUMBER)",
        "description": "Finds the #1 most common skill inside each taxonomy category.",
        "sql": """WITH ranked AS (
    SELECT
        category,
        skill_name,
        COUNT(*) AS mentions,
        ROW_NUMBER() OVER (PARTITION BY category ORDER BY COUNT(*) DESC, skill_name ASC) AS rn
    FROM candidate_skills
    GROUP BY category, skill_name
)
SELECT category, skill_name, mentions
FROM ranked
WHERE rn <= 2
ORDER BY category ASC, mentions DESC;""",
    },
]


def validate_readonly_sql(query: str) -> str:
    """Ensure SQL is a single read-only SELECT or WITH query without DDL/DML/file access."""
    cleaned = query.strip().rstrip(";").strip()
    if not cleaned:
        raise ValueError("SQL query cannot be empty.")
    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not permitted.")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        raise ValueError("Only read-only SELECT or WITH queries are permitted.")
    if FORBIDDEN_SQL.search(cleaned):
        raise ValueError("Forbidden SQL keyword detected. Only read-only analytical queries are allowed.")
    if re.search(r"\b(?:FROM|JOIN)\s+candidates\b", cleaned, re.IGNORECASE):
        raise ValueError("Direct access to raw PII table 'candidates' is restricted. Use 'candidates_masked'.")
    return cleaned


def _load_sqlite_into_duckdb(con: duckdb.DuckDBPyConnection) -> None:
    """Load PII-masked and analytical tables from SQLite into an isolated in-memory DuckDB."""
    import pandas as pd

    init_db()
    with get_conn(DB_PATH) as sconn:
        cands_df = pd.read_sql_query(
            "SELECT id, ('Candidate #' || id) AS candidate_label, experience_years, experience_label, word_count, uploaded_at FROM candidates",
            sconn,
        )
        cs_df = pd.read_sql_query("SELECT candidate_id, skill_name, category FROM candidate_skills", sconn)
        skills_df = pd.read_sql_query("SELECT skill_name, category FROM skills", sconn)
        jds_df = pd.read_sql_query("SELECT id, title, min_experience_years, created_at FROM job_descriptions", sconn)
        jr_df = pd.read_sql_query("SELECT jd_id, skill_name, requirement_type FROM job_requirements", sconn)
        me_df = pd.read_sql_query("SELECT id, candidate_id, jd_title, overall_score, skill_coverage_pct, semantic_relevance_pct, evaluated_at FROM match_evaluations", sconn)
        pe_df = pd.read_sql_query("SELECT id, file_ext, status, latency_ms, word_count, created_at FROM processing_events", sconn)

    con.register("candidates_masked", cands_df)
    con.register("candidate_skills", cs_df)
    con.register("skills", skills_df)
    con.register("job_descriptions", jds_df)
    con.register("job_requirements", jr_df)
    con.register("match_evaluations", me_df)
    con.register("processing_events", pe_df)


def execute_talent_sql(query: str, limit: int = 200) -> dict[str, Any]:
    """Execute a validated read-only SQL query in a sandboxed DuckDB instance."""
    safe_sql = validate_readonly_sql(query)
    safe_limit = max(1, min(int(limit), 500))
    t0 = time.perf_counter()

    con = duckdb.connect(":memory:")
    try:
        _load_sqlite_into_duckdb(con)
        con.execute("SET enable_external_access = false;")
        wrapped = f"SELECT * FROM ({safe_sql}) AS q LIMIT {safe_limit}"
        rel = con.execute(wrapped)
        cols = [d[0] for d in rel.description]
        rows = [
            {col: (None if val is None else (val.isoformat() if hasattr(val, "isoformat") else val)) for col, val in zip(cols, row)}
            for row in rel.fetchall()
        ]
    finally:
        con.close()

    return {
        "columns": cols,
        "rows": rows,
        "row_count": len(rows),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "privacy_note": "Raw PII columns (name, email, phone, links) are excluded; query runs against 'candidates_masked'.",
    }
