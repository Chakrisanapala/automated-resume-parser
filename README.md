# TalentIQ — Intelligent Resume Analytics & Explainable JD Matching Platform

> An end-to-end NLP resume parsing, skill-gap analysis, and candidate analytics platform built with **FastAPI**, **SQLite**, **Scikit-learn**, and **React + TypeScript**.

---

## Problem Statement

Recruiters and hiring teams receive hundreds of unstructured PDF and DOCX resumes, while candidates struggle to understand which specific skills they are missing for target roles. Existing lightweight parsers rely on fragile regexes (missing symbols like `C++` or `CI/CD`), lack normalized storage, and offer no transparent way to compare candidates against a Job Description without opaque black-box scoring.

## Solution

**TalentIQ** provides:
1. **Multi-Format Extraction:** Parses `.pdf` (`pdfplumber`), `.docx` (`python-docx`), `.txt`, or pasted resume text into structured sections.
2. **Boundary-Safe Skill Taxonomy & Experience Engine:** Matches `100+` categorized technical skills with alias normalization (`sklearn -> scikit-learn`, `postgres -> PostgreSQL`) and computes non-overlapping experience durations from date ranges (`Jan 2022 - Dec 2024`).
3. **Explainable JD Matching & Skill-Gap Analysis:** Scores candidates (`0–100`) using **55% Required Skill Coverage + 30% TF-IDF Cosine Similarity + 15% Experience Alignment**—explicitly excluding personal attributes (name, email, phone, links).
4. **Privacy-Conscious Design:** One-click **Privacy Masking** redacts PII across the candidate pool, JD rankings, and CSV/JSON exports.
5. **Normalized SQLite Store & Talent Analytics:** Indexed `candidates`, `candidate_skills`, and `job_descriptions` tables powering skill-frequency, category coverage, and experience-band visualizations.

---

## Architecture

```text
automated-resume-parser/
├── backend/app/
│   ├── api/routes.py               # FastAPI endpoints (upload, parse, match, analytics, export)
│   ├── core/config.py              # Settings, upload limits, allowed extensions
│   ├── database/sqlite_store.py    # Normalized SQLite schema + parameterized queries
│   ├── evaluation/benchmark.py     # Precision / Recall / F1 & Top-1 JD ranking benchmark
│   └── nlp/
│       ├── taxonomy.py             # Categorized skill taxonomy & alias normalization
│       ├── parser.py               # PDF/DOCX extraction, interval-merged experience, PII masking
│       └── matcher.py              # Explainable JD scoring & skill-gap engine
├── frontend/src/                   # React 19 + TypeScript + Tailwind CSS v4 + Recharts UI
├── evaluation/labeled_resumes.json # Curated labeled benchmark fixtures
├── docs/                           # Interview guide & screenshots
├── scripts/                        # Windows setup.ps1 & run_app.ps1
├── tests/                          # Pytest unit & integration tests (PDF/DOCX upload, privacy, NLP)
└── .github/workflows/ci.yml        # Ruff + Pytest + Vite build CI
```

---

## Verified Benchmark Results (`evaluation/labeled_resumes.json`)

Evaluated on 6 curated synthetic labeled resumes across **Junior Data Analyst**, **AI / ML Engineer**, and **Full-Stack Python & React Engineer** roles:

| Metric | Observed Result |
|---|---|
| **Skill Extraction Precision (Micro)** | **92.3%** (`TP=60, FP=5, FN=0`) |
| **Skill Extraction Recall (Micro)** | **100.0%** |
| **Skill Extraction F1-Score** | **96.0%** |
| **JD Top-1 Role Ranking Accuracy** | **100%** (`3/3` roles matched top candidate) |

---

## Setup & Execution (Windows)

```powershell
git clone https://github.com/Chakrisanapala/automated-resume-parser.git
cd automated-resume-parser
.\scripts\setup.ps1
.\scripts\run_app.ps1
```
Open **http://127.0.0.1:8000** and click **Load Demo Resumes** (or upload your own PDF/DOCX).

---

## Testing

```powershell
.\.venv\Scripts\ruff.exe check backend tests
.\.venv\Scripts\pytest.exe -v
cd frontend && npm run build
```

---

## Known Limitations & Future Improvements
- Skill extraction relies on a curated taxonomy rather than zero-shot NER for unseen niche tools.
- Does not claim to replicate proprietary commercial ATS scoring systems.
- Future: Add spaCy/transformer NER entity extraction for company/organization names and multi-JD batch comparison.

See [docs/INTERVIEW_GUIDE.md](docs/INTERVIEW_GUIDE.md) for architecture talking points.
