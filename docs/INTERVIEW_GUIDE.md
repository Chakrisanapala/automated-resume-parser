# TalentIQ v3.0 — Interview Preparation Guide

## 1. 30-Second Pitch
"TalentIQ is a full-stack recruitment intelligence and career analytics platform I built with FastAPI, SQLite, DuckDB, Scikit-learn, and React. It parses PDF, DOCX, and TXT resumes into a 10-domain skill taxonomy, performs explainable resume-to-JD matching with TF-IDF and BM25, generates skill-gap learning roadmaps, and enforces Responsible AI via PII-masked DuckDB SQL analytics and zero-delta PII invariance tests."

## 2. Architecture & Technology Justification
- **FastAPI + Pydantic:** Typed request/response validation, clean modular routers, and async file upload handling.
- **NLP Pipeline (`pdfplumber`, `python-docx`, custom boundary regex, `scikit-learn` TF-IDF + BM25):** Lightweight, CPU-only, deterministic, and context-aware (distinguishes `Java` vs `JavaScript`, `SQL` vs `NoSQL`, `React` vs `React Native`).
- **SQLite + Sandboxed DuckDB:** SQLite persists normalized candidate/JD/telemetry tables; DuckDB runs read-only analytical SQL (`enable_external_access = false`) exclusively over PII-masked views (`candidates_masked`).
- **React + TypeScript + Recharts:** 12 purpose-built modules with responsive mobile drawer (`0px` overflow), dark/light themes, and CSV/Excel/PDF/JSON exports.

## 3. Verified Metrics & Resume Bullet Points
- Engineered **TalentIQ**, a 12-module recruitment analytics platform using **FastAPI, DuckDB, Scikit-learn, and React**, achieving **0.9677 Micro-F1** (`Precision 0.9375, Recall 1.0`) on labeled resume skill-extraction benchmarks.
- Implemented explainable resume-to-JD matching combining **10-domain taxonomy coverage, TF-IDF cosine, and BM25**, verified with **0.00 PII-invariance score delta** and **100% Top-1 role ranking** on benchmark fixtures.
- Built a sandboxed read-only **DuckDB SQL Studio** over PII-masked SQLite tables with **8 analytical queries** (CTEs, window functions, supply-demand gaps) and automated **10 Pytest + 1 Vitest + Playwright** verification.
