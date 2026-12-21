"""Normalized SQLite storage with indexes, JD presets, and candidate analytics."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from backend.app.core.config import DB_PATH, get_settings
from backend.app.nlp.parser import mask_pii
from backend.app.nlp.taxonomy import SKILL_TO_CATEGORY

DEFAULT_JOB_DESCRIPTIONS = [
    {
        "title": "Junior Data Analyst",
        "min_experience_years": 0.0,
        "description": (
            "Seeking a Data Analyst proficient in Python, SQL, Pandas, NumPy, Excel, Tableau, and Power BI. "
            "Experience with ETL pipelines, A/B Testing, Hypothesis Testing, PostgreSQL or DuckDB, "
            "and building executive KPI dashboards. Strong communication and data governance awareness."
        ),
    },
    {
        "title": "AI / ML Engineer",
        "min_experience_years": 1.0,
        "description": (
            "Looking for an AI/ML Engineer skilled in Python, scikit-learn, PyTorch or TensorFlow, "
            "NLP, Transformers, Hugging Face, RAG, LLM integration, FastAPI, Docker, Git, and Pytest. "
            "Experience with SHAP explainability, feature engineering, and production ML APIs."
        ),
    },
    {
        "title": "Full-Stack Python & React Engineer",
        "min_experience_years": 1.0,
        "description": (
            "Hiring a Full-Stack Engineer with Python, FastAPI, TypeScript, React, Tailwind CSS, "
            "PostgreSQL, SQLite, REST API design, Docker, GitHub Actions, CI/CD, and Unit Testing."
        ),
    },
]


@contextmanager
def get_conn(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with foreign keys enabled."""
    get_settings()
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: Path | None = None) -> None:
    """Create normalized tables and indexes, and seed default Job Descriptions."""
    with get_conn(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                candidate_name TEXT NOT NULL,
                email TEXT,
                phone TEXT,
                linkedin TEXT,
                github TEXT,
                skills_json TEXT NOT NULL,
                education_json TEXT NOT NULL,
                experience_years REAL NOT NULL DEFAULT 0.0,
                experience_label TEXT NOT NULL,
                word_count INTEGER NOT NULL DEFAULT 0,
                raw_text TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS candidate_skills (
                candidate_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                category TEXT NOT NULL,
                PRIMARY KEY (candidate_id, skill_name),
                FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_candidate_skills_name ON candidate_skills(skill_name);
            CREATE INDEX IF NOT EXISTS idx_candidates_exp ON candidates(experience_years);

            CREATE TABLE IF NOT EXISTS skills (
                skill_name TEXT PRIMARY KEY,
                category TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS job_descriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL UNIQUE,
                min_experience_years REAL NOT NULL DEFAULT 0.0,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS job_requirements (
                jd_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                requirement_type TEXT NOT NULL CHECK(requirement_type IN ('mandatory', 'preferred')),
                PRIMARY KEY (jd_id, skill_name),
                FOREIGN KEY (jd_id) REFERENCES job_descriptions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS match_evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER NOT NULL,
                jd_title TEXT NOT NULL,
                overall_score REAL NOT NULL,
                skill_coverage_pct REAL NOT NULL,
                semantic_relevance_pct REAL NOT NULL,
                evaluated_at TEXT NOT NULL,
                FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS processing_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                file_ext TEXT NOT NULL,
                status TEXT NOT NULL,
                latency_ms REAL NOT NULL,
                word_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            """
        )

        # Populate normalized skills table
        for sk, cat in SKILL_TO_CATEGORY.items():
            conn.execute("INSERT OR IGNORE INTO skills (skill_name, category) VALUES (?, ?)", (sk, cat))

        existing = conn.execute("SELECT COUNT(*) FROM job_descriptions").fetchone()[0]
        if existing == 0:
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            for jd in DEFAULT_JOB_DESCRIPTIONS:
                conn.execute(
                    "INSERT INTO job_descriptions (title, min_experience_years, description, created_at) VALUES (?, ?, ?, ?)",
                    (jd["title"], jd["min_experience_years"], jd["description"], now),
                )


def save_candidate(parsed: dict[str, Any], db_path: Path | None = None) -> int:
    """Insert a parsed candidate and normalized skill rows."""
    init_db(db_path)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    skills = list(parsed.get("skills") or [])
    education = list(parsed.get("education") or [])

    with get_conn(db_path) as conn:
        cur = conn.execute(
            """
            INSERT INTO candidates (
                filename, candidate_name, email, phone, linkedin, github,
                skills_json, education_json, experience_years, experience_label,
                word_count, raw_text, uploaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                parsed.get("filename", "unknown"),
                parsed.get("name", "Not found"),
                parsed.get("email", "Not found"),
                parsed.get("phone", "Not found"),
                parsed.get("linkedin", "Not found"),
                parsed.get("github", "Not found"),
                json.dumps(skills),
                json.dumps(education),
                float(parsed.get("experience_years") or 0.0),
                parsed.get("experience", "Not specified"),
                int(parsed.get("word_count") or 0),
                parsed.get("raw_text", ""),
                now,
            ),
        )
        cid = int(cur.lastrowid)
        for sk in skills:
            cat = SKILL_TO_CATEGORY.get(sk, "Other")
            conn.execute(
                "INSERT OR IGNORE INTO candidate_skills (candidate_id, skill_name, category) VALUES (?, ?, ?)",
                (cid, sk, cat),
            )
        return cid


def _row_to_candidate(row: sqlite3.Row, include_raw: bool = True) -> dict[str, Any]:
    skills = json.loads(row["skills_json"])
    by_cat: dict[str, list[str]] = {}
    for sk in skills:
        by_cat.setdefault(SKILL_TO_CATEGORY.get(sk, "Other"), []).append(sk)

    rec = {
        "id": int(row["id"]),
        "filename": row["filename"],
        "name": row["candidate_name"],
        "email": row["email"],
        "phone": row["phone"],
        "linkedin": row["linkedin"],
        "github": row["github"],
        "skills": skills,
        "skills_by_category": by_cat,
        "education": json.loads(row["education_json"]),
        "experience_years": float(row["experience_years"]),
        "experience": row["experience_label"],
        "word_count": int(row["word_count"]),
        "uploaded_at": row["uploaded_at"],
    }
    if include_raw:
        rec["raw_text"] = row["raw_text"]
    return rec


def list_candidates(
    search: str = "",
    skill: str = "",
    min_exp: float | None = None,
    privacy_mode: bool = False,
    include_raw: bool = False,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Query candidates with parameterized search, skill filter, and minimum experience."""
    init_db(db_path)
    clauses: list[str] = []
    params: list[Any] = []

    if search.strip():
        q = f"%{search.strip()}%"
        clauses.append("(c.candidate_name LIKE ? OR c.email LIKE ? OR c.skills_json LIKE ? OR c.education_json LIKE ?)")
        params.extend([q, q, q, q])
    if skill.strip():
        clauses.append("EXISTS (SELECT 1 FROM candidate_skills cs WHERE cs.candidate_id = c.id AND LOWER(cs.skill_name) = LOWER(?))")
        params.append(skill.strip())
    if min_exp is not None:
        clauses.append("c.experience_years >= ?")
        params.append(float(min_exp))

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT c.* FROM candidates c {where_sql} ORDER BY c.uploaded_at DESC, c.id DESC"

    with get_conn(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()

    results = [_row_to_candidate(r, include_raw=include_raw) for r in rows]
    if privacy_mode:
        results = [mask_pii(r) for r in results]
    return results


def get_candidate(candidate_id: int, privacy_mode: bool = False, db_path: Path | None = None) -> dict[str, Any] | None:
    """Fetch a single candidate by ID."""
    init_db(db_path)
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,)).fetchone()
    if row is None:
        return None
    rec = _row_to_candidate(row, include_raw=True)
    return mask_pii(rec) if privacy_mode else rec


def record_processing_event(filename: str, file_ext: str, status: str, latency_ms: float, word_count: int = 0, db_path: Path | None = None) -> None:
    """Log resume parsing latency and success/failure telemetry."""
    init_db(db_path)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO processing_events (filename, file_ext, status, latency_ms, word_count, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (filename, file_ext, status, round(float(latency_ms), 2), int(word_count), now),
        )


def save_match_evaluation(candidate_id: int, jd_title: str, overall_score: float, skill_cov: float, semantic_rel: float, db_path: Path | None = None) -> None:
    """Persist match evaluation summary for SQL & analytics."""
    init_db(db_path)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO match_evaluations (candidate_id, jd_title, overall_score, skill_coverage_pct, semantic_relevance_pct, evaluated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (candidate_id, jd_title, float(overall_score), float(skill_cov), float(semantic_rel), now),
        )


def update_candidate(candidate_id: int, updates: dict[str, Any], db_path: Path | None = None) -> dict[str, Any] | None:
    """Allow human review and correction of extracted candidate fields."""
    existing = get_candidate(candidate_id, db_path=db_path)
    if existing is None:
        return None
    name = updates.get("name", existing["name"])
    email = updates.get("email", existing["email"])
    phone = updates.get("phone", existing["phone"])
    linkedin = updates.get("linkedin", existing["linkedin"])
    github = updates.get("github", existing["github"])
    skills = list(updates.get("skills", existing["skills"]))
    education = list(updates.get("education", existing["education"]))
    exp_years = float(updates.get("experience_years", existing["experience_years"]))
    exp_label = updates.get("experience", f"{round(exp_years, 1)} years" if exp_years > 0 else existing["experience"])

    with get_conn(db_path) as conn:
        conn.execute(
            """
            UPDATE candidates SET
                candidate_name = ?, email = ?, phone = ?, linkedin = ?, github = ?,
                skills_json = ?, education_json = ?, experience_years = ?, experience_label = ?
            WHERE id = ?
            """,
            (name, email, phone, linkedin, github, json.dumps(skills), json.dumps(education), exp_years, exp_label, candidate_id),
        )
        conn.execute("DELETE FROM candidate_skills WHERE candidate_id = ?", (candidate_id,))
        for sk in skills:
            cat = SKILL_TO_CATEGORY.get(sk, "Other")
            conn.execute("INSERT OR IGNORE INTO candidate_skills (candidate_id, skill_name, category) VALUES (?, ?, ?)", (candidate_id, sk, cat))
    return get_candidate(candidate_id, db_path=db_path)


def delete_candidate(candidate_id: int, db_path: Path | None = None) -> bool:
    """Delete a candidate record."""
    init_db(db_path)
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
        return cur.rowcount > 0


def clear_all_candidates(db_path: Path | None = None) -> int:
    """Delete all candidate records for privacy cleanup."""
    init_db(db_path)
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM candidates")
        return cur.rowcount


def delete_job_description(jd_id: int, db_path: Path | None = None) -> bool:
    """Delete a saved job description."""
    init_db(db_path)
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM job_descriptions WHERE id = ?", (jd_id,))
        return cur.rowcount > 0


def list_job_descriptions(db_path: Path | None = None) -> list[dict[str, Any]]:
    """Return all saved job descriptions."""
    init_db(db_path)
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM job_descriptions ORDER BY id ASC").fetchall()
    return [dict(r) for r in rows]


def save_job_description(title: str, description: str, min_experience_years: float = 0.0, db_path: Path | None = None) -> int:
    """Create or update a job description."""
    init_db(db_path)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with get_conn(db_path) as conn:
        conn.execute(
            """
            INSERT INTO job_descriptions (title, min_experience_years, description, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(title) DO UPDATE SET
                min_experience_years = excluded.min_experience_years,
                description = excluded.description
            """,
            (title.strip(), float(min_experience_years), description.strip(), now),
        )
        row = conn.execute("SELECT id FROM job_descriptions WHERE title = ?", (title.strip(),)).fetchone()
        return int(row["id"])


def compute_talent_analytics(db_path: Path | None = None) -> dict[str, Any]:
    """Compute aggregate talent pool KPIs, top skills, category distribution, and experience bands."""
    cands = list_candidates(include_raw=False, db_path=db_path)
    total = len(cands)
    if total == 0:
        return {
            "total_candidates": 0,
            "avg_skills_per_candidate": 0.0,
            "avg_experience_years": 0.0,
            "unique_skills_count": 0,
            "top_skills": [],
            "category_distribution": [],
            "experience_distribution": [],
            "education_distribution": [],
        }

    skill_counter: Counter[str] = Counter()
    cat_counter: Counter[str] = Counter()
    edu_counter: Counter[str] = Counter()
    exp_bands = {"0 yrs (Fresher)": 0, "0.1–2 yrs": 0, "2.1–5 yrs": 0, "5+ yrs": 0}

    for c in cands:
        for sk in c["skills"]:
            skill_counter[sk] += 1
            cat_counter[SKILL_TO_CATEGORY.get(sk, "Other")] += 1
        for ed in c["education"]:
            edu_counter[ed] += 1
        yrs = c["experience_years"]
        if yrs <= 0:
            exp_bands["0 yrs (Fresher)"] += 1
        elif yrs <= 2.0:
            exp_bands["0.1–2 yrs"] += 1
        elif yrs <= 5.0:
            exp_bands["2.1–5 yrs"] += 1
        else:
            exp_bands["5+ yrs"] += 1

    jds = list_job_descriptions(db_path=db_path)
    jd_skill_counter: Counter[str] = Counter()
    from backend.app.nlp.jd_analyzer import analyze_job_description

    for jd in jds:
        jd_struct = analyze_job_description(jd["title"], jd["description"], jd["min_experience_years"])
        for sk in jd_struct["all_skills"]:
            jd_skill_counter[sk] += 1

    with get_conn(db_path) as conn:
        ev_rows = conn.execute("SELECT status, latency_ms FROM processing_events").fetchall()
    ev_total = len(ev_rows)
    ev_ok = sum(1 for r in ev_rows if r["status"] == "success")
    parse_rate = round((ev_ok / ev_total) * 100.0, 1) if ev_total else 100.0
    avg_latency = round(sum(float(r["latency_ms"]) for r in ev_rows) / ev_total, 2) if ev_total else 0.0

    supply_demand = []
    for sk, dem_cnt in jd_skill_counter.most_common(12):
        sup_cnt = skill_counter.get(sk, 0)
        supply_demand.append({"skill": sk, "jd_demand": dem_cnt, "candidate_supply": sup_cnt, "gap": max(0, dem_cnt - sup_cnt)})

    return {
        "total_candidates": total,
        "total_job_descriptions": len(jds),
        "parsing_success_rate_pct": parse_rate,
        "avg_processing_ms": avg_latency,
        "avg_skills_per_candidate": round(sum(len(c["skills"]) for c in cands) / total, 1),
        "avg_experience_years": round(sum(c["experience_years"] for c in cands) / total, 1),
        "unique_skills_count": len(skill_counter),
        "top_skills": [{"skill": k, "count": v} for k, v in skill_counter.most_common(15)],
        "most_requested_skills": [{"skill": k, "count": v} for k, v in jd_skill_counter.most_common(12)],
        "skill_supply_demand_gaps": supply_demand,
        "category_distribution": [{"category": k, "mentions": v} for k, v in cat_counter.most_common()],
        "experience_distribution": [{"band": k, "candidates": v} for k, v in exp_bands.items()],
        "education_distribution": [{"degree": k, "count": v} for k, v in edu_counter.most_common()],
        "population_note": f"Analytics reflect the {total} uploaded/parsed resume(s) and {len(jds)} saved JD(s) in TalentIQ, not the entire job market.",
    }
