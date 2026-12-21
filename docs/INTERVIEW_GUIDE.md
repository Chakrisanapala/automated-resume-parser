# TalentIQ — Interview Preparation Guide

## 1. 30-Second Pitch
> "I built **TalentIQ**, an explainable resume analytics and job-description matching platform. It extracts structured skills, education, and non-overlapping experience durations from PDF/DOCX resumes, stores them in a normalized SQLite schema, and ranks candidates against JDs using skill coverage and TF-IDF cosine similarity—without using any sensitive personal attributes."

## 2. Architecture & Design Choices
- **FastAPI + Pydantic:** Clean REST endpoints, multipart upload validation, and OpenAPI docs.
- **SQLite Normalized Schema:** `candidates` + `candidate_skills` (with foreign-key cascade and indexes) enables fast skill-based SQL filtering.
- **Boundary-Safe Skill Taxonomy:** Uses `(?<![a-z0-9_])...(?![a-z0-9_])` instead of `\b` so symbols like `C++`, `C#`, `Node.js`, and `CI/CD` match accurately.
- **Interval-Merged Experience Calculation:** Prevents double-counting overlapping internships/jobs.
- **Fairness & Privacy:** Name, email, phone, and profile URLs are never passed to the scoring function and can be masked across UI and CSV/JSON exports.
