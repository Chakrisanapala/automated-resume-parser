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

            CREATE TABLE IF NOT EXISTS job_descriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL UNIQUE,
                min_experience_years REAL NOT NULL DEFAULT 0.0,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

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


def delete_candidate(candidate_id: int, db_path: Path | None = None) -> bool:
    """Delete a candidate record."""
    init_db(db_path)
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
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

    return {
        "total_candidates": total,
        "avg_skills_per_candidate": round(sum(len(c["skills"]) for c in cands) / total, 1),
        "avg_experience_years": round(sum(c["experience_years"] for c in cands) / total, 1),
        "unique_skills_count": len(skill_counter),
        "top_skills": [{"skill": k, "count": v} for k, v in skill_counter.most_common(15)],
        "category_distribution": [{"category": k, "mentions": v} for k, v in cat_counter.most_common()],
        "experience_distribution": [{"band": k, "candidates": v} for k, v in exp_bands.items()],
        "education_distribution": [{"degree": k, "count": v} for k, v in edu_counter.most_common()],
    }
