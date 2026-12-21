"""Categorized skill taxonomy and alias normalization for TalentIQ."""

from __future__ import annotations

import re

SKILL_TAXONOMY: dict[str, list[str]] = {
    "Languages": [
        "Python", "SQL", "Java", "JavaScript", "TypeScript", "C++", "C#", "C",
        "Go", "Rust", "R", "MATLAB", "Scala", "Bash", "Shell", "PHP", "Kotlin", "Swift",
    ],
    "Data & Analytics": [
        "Pandas", "NumPy", "SciPy", "Statsmodels", "Power BI", "Tableau", "Excel",
        "Looker", "Matplotlib", "Seaborn", "Plotly", "ETL", "Data Modeling",
        "A/B Testing", "Hypothesis Testing", "Feature Engineering", "DAX",
    ],
    "AI & Machine Learning": [
        "scikit-learn", "TensorFlow", "PyTorch", "Keras", "XGBoost", "LightGBM",
        "SHAP", "NLP", "spaCy", "NLTK", "Transformers", "Hugging Face", "LangChain",
        "OpenCV", "RAG", "LLM", "Time Series", "Computer Vision",
    ],
    "Databases": [
        "PostgreSQL", "MySQL", "SQLite", "DuckDB", "MongoDB", "Redis",
        "Snowflake", "BigQuery", "Oracle", "Elasticsearch", "DynamoDB",
    ],
    "Backend & Web": [
        "FastAPI", "Flask", "Django", "React", "Next.js", "Node.js", "Express",
        "Vue", "Angular", "Tailwind CSS", "HTML", "CSS", "REST API", "GraphQL",
        "Pydantic", "Streamlit",
    ],
    "Cloud & DevOps": [
        "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Git", "GitHub",
        "GitHub Actions", "CI/CD", "Linux", "Terraform", "Jenkins", "Nginx",
    ],
    "Practices": [
        "Agile", "Scrum", "Jira", "Unit Testing", "Pytest", "Data Governance",
    ],
}

# Lowercase alias -> Canonical skill name
SKILL_ALIASES: dict[str, str] = {
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "tf": "TensorFlow",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "powerbi": "Power BI",
    "power bi": "Power BI",
    "ms excel": "Excel",
    "microsoft excel": "Excel",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "huggingface": "Hugging Face",
    "hugging face": "Hugging Face",
    "restful api": "REST API",
    "rest apis": "REST API",
    "ci/cd": "CI/CD",
    "a/b test": "A/B Testing",
    "ab testing": "A/B Testing",
    "large language models": "LLM",
    "llms": "LLM",
    "natural language processing": "NLP",
}

SKILL_TO_CATEGORY: dict[str, str] = {
    skill: category
    for category, skills in SKILL_TAXONOMY.items()
    for skill in skills
}


def _compile_pattern(term: str) -> re.Pattern[str]:
    """Compile boundary-safe regex that works for symbols like C++, C#, Node.js, CI/CD."""
    escaped = re.escape(term.lower())
    return re.compile(rf"(?<![a-z0-9_]){escaped}(?![a-z0-9_])", re.IGNORECASE)


_COMPILED_PATTERNS: list[tuple[str, re.Pattern[str]]] = []
for _cat, _skills in SKILL_TAXONOMY.items():
    for _sk in _skills:
        _COMPILED_PATTERNS.append((_sk, _compile_pattern(_sk)))
for _alias, _canon in SKILL_ALIASES.items():
    _COMPILED_PATTERNS.append((_canon, _compile_pattern(_alias)))


def extract_skills_with_categories(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Extract normalized skills and group them by taxonomy category."""
    if not text:
        return [], {}
    found: list[str] = []
    seen: set[str] = set()
    for canonical, pat in _COMPILED_PATTERNS:
        if canonical in seen:
            continue
        if pat.search(text):
            seen.add(canonical)
            found.append(canonical)

    by_category: dict[str, list[str]] = {}
    for sk in found:
        cat = SKILL_TO_CATEGORY.get(sk, "Other")
        by_category.setdefault(cat, []).append(sk)

    return found, by_category
