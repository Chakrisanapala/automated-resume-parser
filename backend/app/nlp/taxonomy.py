"""Structured multi-domain skill taxonomy, alias normalization, and career role profiles.

Taxonomy design draws on standard public occupational/skill concepts (ESCO & O*NET inspired
categories adapted for software, data, AI, cloud, and analytics roles).
"""

from __future__ import annotations

import re
from typing import Any

SKILL_TAXONOMY: dict[str, list[str]] = {
    "Data Analytics": [
        "Pandas", "NumPy", "Excel", "Power BI", "Tableau", "Looker", "DAX",
        "Matplotlib", "Seaborn", "Plotly", "ETL", "Data Modeling", "Data Visualization",
        "KPI Reporting", "Data Cleaning", "Exploratory Data Analysis",
    ],
    "Data Science": [
        "R", "SciPy", "Statsmodels", "A/B Testing", "Hypothesis Testing",
        "Statistical Modeling", "Regression Analysis", "Time Series", "Feature Engineering",
        "Probability", "Experimental Design", "Causal Inference",
    ],
    "AI & Machine Learning": [
        "scikit-learn", "TensorFlow", "PyTorch", "Keras", "XGBoost", "LightGBM",
        "SHAP", "NLP", "spaCy", "NLTK", "Transformers", "Hugging Face", "LangChain",
        "OpenCV", "RAG", "LLM", "Computer Vision", "Deep Learning", "Prompt Engineering",
    ],
    "Software Engineering": [
        "Python", "Java", "JavaScript", "TypeScript", "C++", "C#", "C", "Go", "Rust",
        "Scala", "PHP", "Kotlin", "Swift", "FastAPI", "Flask", "Django", "React",
        "React Native", "Next.js", "Node.js", "Express", "Vue", "Angular",
        "Tailwind CSS", "HTML", "CSS", "REST API", "GraphQL", "Pydantic", "Streamlit",
        "Unit Testing", "Pytest", "Object-Oriented Programming",
    ],
    "Database Engineering": [
        "SQL", "NoSQL", "PostgreSQL", "MySQL", "SQLite", "DuckDB", "MongoDB",
        "Redis", "Snowflake", "BigQuery", "Oracle", "Elasticsearch", "DynamoDB",
        "Apache Spark", "dbt", "Apache Airflow", "Kafka",
    ],
    "Cloud Computing": [
        "AWS", "Azure", "GCP", "Serverless", "IAM", "S3", "EC2", "Cloud Run",
    ],
    "DevOps": [
        "Docker", "Kubernetes", "Git", "GitHub", "GitHub Actions", "CI/CD",
        "Linux", "Bash", "Shell", "Terraform", "Jenkins", "Nginx", "Prometheus",
    ],
    "Cybersecurity": [
        "OWASP", "OAuth", "JWT", "RBAC", "Encryption", "Penetration Testing",
        "Network Security", "SIEM", "Vulnerability Assessment",
    ],
    "Business Analytics": [
        "Business Intelligence", "Stakeholder Management", "Requirements Gathering",
        "Financial Modeling", "Forecasting", "Product Analytics", "SQL Reporting",
    ],
    "Soft Skills & Practices": [
        "Agile", "Scrum", "Jira", "Data Governance", "Communication",
        "Problem Solving", "Team Leadership", "Technical Documentation",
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
    "eda": "Exploratory Data Analysis",
    "oop": "Object-Oriented Programming",
    "react native": "React Native",
    "pyspark": "Apache Spark",
    "spark": "Apache Spark",
    "airflow": "Apache Airflow",
    "golang": "Go",
}

SKILL_TO_CATEGORY: dict[str, str] = {
    skill: category
    for category, skills in SKILL_TAXONOMY.items()
    for skill in skills
}

RELATED_SKILL_CLUSTERS: dict[str, list[str]] = {
    "Tableau": ["Power BI", "Looker", "Data Visualization"],
    "Power BI": ["Tableau", "Looker", "DAX", "Excel"],
    "PostgreSQL": ["MySQL", "SQLite", "DuckDB", "SQL"],
    "MySQL": ["PostgreSQL", "SQLite", "SQL"],
    "DuckDB": ["SQL", "PostgreSQL", "Pandas"],
    "PyTorch": ["TensorFlow", "Keras", "Deep Learning"],
    "TensorFlow": ["PyTorch", "Keras", "Deep Learning"],
    "FastAPI": ["Flask", "Django", "REST API"],
    "Flask": ["FastAPI", "Django", "REST API"],
    "AWS": ["Azure", "GCP", "Docker"],
    "Azure": ["AWS", "GCP"],
    "GCP": ["AWS", "Azure", "BigQuery"],
    "React": ["Next.js", "TypeScript", "Vue"],
    "React Native": ["React", "TypeScript"],
    "NoSQL": ["MongoDB", "DynamoDB", "Redis"],
}

SKILL_ROADMAP_META: dict[str, dict[str, Any]] = {
    "SQL": {"prereq": [], "hours": 20, "activity": "Write 25 analytical queries using JOINs, CTEs, and window functions.", "project": "Retail Cohort & Retention SQL Analysis"},
    "Python": {"prereq": [], "hours": 30, "activity": "Build modular scripts with functions, type hints, and file I/O.", "project": "Automated Data Cleaning CLI"},
    "Pandas": {"prereq": ["Python"], "hours": 20, "activity": "Practice groupby, merge, pivot tables, and missing-value pipelines.", "project": "Exploratory Data Analysis Notebook"},
    "Power BI": {"prereq": ["SQL", "Excel"], "hours": 18, "activity": "Build a star-schema semantic model and DAX KPI measures.", "project": "Executive Sales & Margin Dashboard"},
    "Tableau": {"prereq": ["SQL"], "hours": 18, "activity": "Create calculated fields, LOD expressions, and interactive filters.", "project": "Interactive Customer Segmentation Workbook"},
    "scikit-learn": {"prereq": ["Python", "Pandas"], "hours": 24, "activity": "Build Pipeline + ColumnTransformer with cross-validation and PR/ROC metrics.", "project": "Leakage-Free Churn or Risk Classifier"},
    "PyTorch": {"prereq": ["Python", "Deep Learning"], "hours": 35, "activity": "Implement custom Dataset/DataLoader and training/validation loops.", "project": "Text Classification or Vision Fine-Tuning"},
    "FastAPI": {"prereq": ["Python", "REST API"], "hours": 16, "activity": "Design Pydantic schemas, dependency injection, and pytest API tests.", "project": "ML Inference & Analytics REST Service"},
    "Docker": {"prereq": ["Linux", "Git"], "hours": 14, "activity": "Write multi-stage Dockerfiles and compose local DB + API stacks.", "project": "Containerized Full-Stack Analytics App"},
    "DuckDB": {"prereq": ["SQL"], "hours": 10, "activity": "Query Parquet/SQLite files with analytical window functions.", "project": "Embedded Analytical SQL Studio"},
    "A/B Testing": {"prereq": ["Hypothesis Testing", "Probability"], "hours": 14, "activity": "Compute sample sizes, t-tests, chi-square tests, and confidence intervals.", "project": "Experimentation & Conversion Uplift Report"},
    "RAG": {"prereq": ["Python", "NLP", "LLM"], "hours": 20, "activity": "Build document chunking, vector retrieval, and grounded citation prompts.", "project": "Grounded Technical Docs Q&A Assistant"},
}

CAREER_ROLE_PROFILES: list[dict[str, Any]] = [
    {
        "role": "Data Analyst",
        "required": ["SQL", "Python", "Pandas", "Excel", "Power BI", "Data Visualization", "Exploratory Data Analysis"],
        "preferred": ["Tableau", "A/B Testing", "Hypothesis Testing", "DuckDB", "PostgreSQL", "Communication"],
        "summary": "Transforms raw operational datasets into validated KPIs, SQL reports, and decision-ready dashboards.",
    },
    {
        "role": "Business Analyst",
        "required": ["SQL", "Excel", "Power BI", "Business Intelligence", "Stakeholder Management", "Requirements Gathering"],
        "preferred": ["Tableau", "Python", "Forecasting", "Financial Modeling", "Agile", "Communication"],
        "summary": "Bridges business stakeholders and data teams through requirements analysis, KPI design, and process insights.",
    },
    {
        "role": "Data Scientist",
        "required": ["Python", "SQL", "Pandas", "NumPy", "scikit-learn", "Hypothesis Testing", "Feature Engineering"],
        "preferred": ["SciPy", "Statsmodels", "XGBoost", "A/B Testing", "SHAP", "Time Series"],
        "summary": "Builds statistical models, experiments, and predictive ML pipelines with rigorous validation.",
    },
    {
        "role": "AI Engineer",
        "required": ["Python", "NLP", "LLM", "RAG", "FastAPI", "Git", "REST API"],
        "preferred": ["Transformers", "Hugging Face", "LangChain", "Docker", "Pytest", "Prompt Engineering"],
        "summary": "Designs, evaluates, and deploys grounded LLM/RAG applications and production AI APIs.",
    },
    {
        "role": "Machine Learning Engineer",
        "required": ["Python", "scikit-learn", "PyTorch", "Docker", "FastAPI", "Git", "CI/CD"],
        "preferred": ["TensorFlow", "XGBoost", "SHAP", "Kubernetes", "Pytest", "Linux"],
        "summary": "Productionizes ML training, evaluation, and low-latency inference services.",
    },
    {
        "role": "Software Engineer",
        "required": ["Python", "JavaScript", "TypeScript", "React", "SQL", "Git", "REST API", "Unit Testing"],
        "preferred": ["FastAPI", "Node.js", "PostgreSQL", "Docker", "CI/CD", "Linux"],
        "summary": "Designs maintainable backend services, frontend applications, and automated test suites.",
    },
    {
        "role": "Data Engineer",
        "required": ["Python", "SQL", "ETL", "PostgreSQL", "Docker", "Apache Airflow", "Data Modeling"],
        "preferred": ["Apache Spark", "dbt", "Snowflake", "BigQuery", "Kafka", "AWS"],
        "summary": "Architects reliable ingestion pipelines, analytical schemas, and warehouse transformations.",
    },
    {
        "role": "Cloud Engineer",
        "required": ["AWS", "Docker", "Kubernetes", "Linux", "Terraform", "CI/CD", "Git"],
        "preferred": ["Azure", "GCP", "Bash", "Nginx", "Prometheus", "IAM"],
        "summary": "Automates cloud infrastructure, container orchestration, observability, and security baselines.",
    },
]


def _compile_pattern(term: str) -> re.Pattern[str]:
    """Compile boundary-safe regex distinguishing e.g. Java vs JavaScript, SQL vs NoSQL, React vs React Native."""
    escaped = re.escape(term.lower())
    return re.compile(rf"(?<![a-z0-9_+#/]){escaped}(?![a-z0-9_+#/])", re.IGNORECASE)


_COMPILED_PATTERNS: list[tuple[str, re.Pattern[str]]] = []
for _cat, _skills in SKILL_TAXONOMY.items():
    for _sk in _skills:
        _COMPILED_PATTERNS.append((_sk, _compile_pattern(_sk)))
for _alias, _canon in SKILL_ALIASES.items():
    _COMPILED_PATTERNS.append((_canon, _compile_pattern(_alias)))


def extract_skills_with_context(text: str) -> dict[str, Any]:
    """Extract normalized skills with category grouping, evidence snippets, and context warnings."""
    if not text:
        return {"skills": [], "by_category": {}, "evidence": {}, "context_notes": []}

    found: list[str] = []
    seen: set[str] = set()
    evidence: dict[str, str] = {}
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    for canonical, pat in _COMPILED_PATTERNS:
        if canonical in seen:
            continue
        m = pat.search(text)
        if m:
            # Disambiguate React vs React Native (if 'React Native' matched at same spot, don't auto-claim React unless separately present)
            if canonical == "React":
                without_rn = re.sub(r"react\s+native", "", text, flags=re.IGNORECASE)
                if not pat.search(without_rn):
                    continue
            if canonical == "SQL":
                without_nosql = re.sub(r"\bnosql\b", "", text, flags=re.IGNORECASE)
                if not pat.search(without_nosql):
                    continue
            seen.add(canonical)
            found.append(canonical)
            for ln in lines:
                if pat.search(ln):
                    evidence[canonical] = ln[:160]
                    break

    context_notes: list[str] = []
    for sk in found:
        ev = evidence.get(sk, "").lower()
        if any(tok in ev for tok in ("coursework", "relevant courses", "enrolled", "learning")) and not any(
            tok in ev for tok in ("built", "developed", "implemented", "project", "experience", "skills:")
        ):
            context_notes.append(f"{sk}: mentioned only in coursework/learning context ('{evidence[sk][:90]}').")

    by_category: dict[str, list[str]] = {}
    for sk in found:
        cat = SKILL_TO_CATEGORY.get(sk, "Other")
        by_category.setdefault(cat, []).append(sk)

    return {
        "skills": found,
        "by_category": by_category,
        "evidence": evidence,
        "context_notes": context_notes,
    }


def extract_skills_with_categories(text: str) -> tuple[list[str], dict[str, list[str]]]:
    """Extract normalized skills and group them by taxonomy category."""
    res = extract_skills_with_context(text)
    return res["skills"], res["by_category"]
