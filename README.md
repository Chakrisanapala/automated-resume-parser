# TalentIQ v3.0 — Recruitment Intelligence & Career Analytics Platform

**TalentIQ** is a full-stack, privacy-conscious recruitment intelligence, NLP resume parsing, explainable job-matching, and DuckDB SQL analytics platform built with **FastAPI, SQLite, DuckDB, Scikit-learn, React, TypeScript, and Recharts**.

> **Responsible AI & Privacy Notice:** TalentIQ measures transparent document-to-job alignment based strictly on skills, experience, and lexical/semantic text similarity—never on names, emails, or protected characteristics. Scores do **not** predict employability or automate hiring decisions.

---

## Key Capabilities (12 Modules)

1. **Overview** — Population-scoped KPIs, parse success rate, average processing latency, top skills, and supply-demand gap charts.
2. **Resume Intelligence** — Drag-and-drop single & batch `.pdf` / `.docx` / `.txt` ingestion, scanned-PDF OCR notice, 10-domain skill taxonomy extraction with evidence snippets, and human-in-the-loop review/edit.
3. **JD Studio** — Create, paste, and analyze job descriptions with automatic mandatory vs preferred skill separation.
4. **Match Analysis** — Configurable scoring weights comparing Keyword Coverage, TF-IDF Cosine, BM25 Relevance, and Hybrid Explainable alignment with requirement-level evidence.
5. **Skill Gap Intelligence** — Identifies existing, missing mandatory, missing preferred, and transferable skills plus an ordered learning roadmap with prerequisites, effort estimates, and project ideas.
6. **Resume Quality Lab** — TalentIQ's own transparent document quality & ATS compatibility assessment (section completeness, quantified impact, action verbs, readability, duplicate checks, and version A vs B comparison).
7. **Candidate Comparison** — Side-by-side matrix with CSV, Excel (`.xlsx`), PDF, and JSON exports respecting global PII masking.
8. **Recruitment Analytics** — Category mentions, experience bands, education distribution, and supply-demand gap charts.
9. **SQL Studio** — Sandboxed, read-only DuckDB query engine over PII-masked SQLite tables (`candidates_masked`, `candidate_skills`, `job_requirements`, `match_evaluations`, `processing_events`) with 8 saved analytical queries.
10. **Career Explorer** — Educational skill alignment across 8 career role profiles (Data Analyst, Business Analyst, Data Scientist, AI Engineer, ML Engineer, Software Engineer, Data Engineer, Cloud Engineer).
11. **Reports & AI Assistant** — Multi-format report exports and a grounded career assistant that runs 100% locally without an API key (optional Gemini integration requires explicit user consent and PII masking).
12. **Evaluation & Privacy** — Live NLP benchmark metrics, PII invariance verification (`0.0` score delta), global PII Masking toggle, and one-click candidate purge.

---

## Dashboard Screenshots

| Overview | Match Analysis |
| :---: | :---: |
| ![Overview](assets/screenshots/overview.png) | ![Match Analysis](assets/screenshots/match_analysis.png) |

| Skill Gap Intelligence | Resume Quality Lab |
| :---: | :---: |
| ![Skill Gap](assets/screenshots/skill_gap.png) | ![Quality Lab](assets/screenshots/quality_lab.png) |

| Recruitment Analytics | SQL Studio |
| :---: | :---: |
| ![Recruitment Analytics](assets/screenshots/recruitment_analytics.png) | ![SQL Studio](assets/screenshots/sql_studio.png) |

---

## Architecture

```mermaid
flowchart LR
    UI["React + TypeScript + Recharts (12 Modules)"] -->|REST API| API["FastAPI Backend (/api/*)"]
    API --> NLP["NLP Engine (Parser, 10-Domain Taxonomy, JD Analyzer, Matcher, Skill Gap, Quality Lab)"]
    NLP --> SQLite["SQLite Store (Candidates, Skills, JDs, Evaluations, Telemetry)"]
    API --> Duck["DuckDB Read-Only SQL Studio (PII-Masked)"]
    SQLite --> Duck
    API --> Rep["Exports (CSV / XLSX / PDF / JSON) & Optional Gemini AI"]
```

---

## Verified NLP & Benchmark Results

Evaluated on 6 anonymized synthetic labeled resumes (`evaluation/labeled_resumes.json`):
- **Skill Extraction Micro-F1:** **0.9677** (Precision `0.9375`, Recall `1.0000`, `TP=60, FP=4, FN=0`).
- **JD Top-1 Ranking Accuracy:** **100%** across Keyword Baseline, TF-IDF Baseline, and Hybrid Explainable.
- **PII / Name Invariance Check:** `max_score_delta = 0.0` (changing candidate name, email, and phone produces zero score change).
- **Context Disambiguation:** Verified separation of `Java` vs `JavaScript`, `SQL` vs `NoSQL`, and `React` vs `React Native`.

---

## Quick Start (Windows PowerShell)

```powershell
# 1. Setup virtual environment, backend deps, and frontend build
.\scripts\setup.ps1

# 2. Launch TalentIQ (FastAPI + built React UI on http://127.0.0.1:8000)
.\scripts\run_app.ps1
```

### Running Tests & Linting
```powershell
.\.venv\Scripts\ruff.exe check backend tests
.\.venv\Scripts\pytest.exe -v
cd frontend; npm test; npm run build
```

---

## Known Limitations
- Scanned/image-only PDFs without embedded text require external OCR preprocessing (detected and surfaced cleanly to the user).
- Benchmark metrics reflect the 6 curated synthetic labeled fixtures rather than general real-world labor market populations.
- Optional Gemini AI features require `GEMINI_API_KEY` in `.env` and explicit user consent; all core features operate 100% offline/locally.
