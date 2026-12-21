"""REST API endpoints for TalentIQ — Intelligent Resume Analytics Platform."""

from __future__ import annotations

import csv
import io
import json
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.app.core.config import (
    ALLOWED_EXTENSIONS,
    EVAL_DIR,
    UPLOADS_DIR,
    get_gemini_api_key,
    get_settings,
)
from backend.app.database.sql_studio import SAVED_SQL_QUERIES, execute_talent_sql
from backend.app.database.sqlite_store import (
    clear_all_candidates,
    compute_talent_analytics,
    delete_candidate,
    delete_job_description,
    get_candidate,
    list_candidates,
    list_job_descriptions,
    record_processing_event,
    save_candidate,
    save_job_description,
    save_match_evaluation,
    update_candidate,
)
from backend.app.evaluation.benchmark import run_benchmark
from backend.app.nlp.jd_analyzer import analyze_job_description
from backend.app.nlp.matcher import score_candidate_against_jd
from backend.app.nlp.parser import extract_text_from_file, parse_resume_text
from backend.app.nlp.quality_lab import evaluate_resume_quality
from backend.app.nlp.skill_gap import analyze_skill_gaps
from backend.app.nlp.taxonomy import CAREER_ROLE_PROFILES, RELATED_SKILL_CLUSTERS
from backend.app.reporting.reports import export_matches_csv, export_matches_excel, export_matches_pdf
from backend.app.services.ai_assistant import answer_career_question

router = APIRouter(prefix="/api")


class ParseTextRequest(BaseModel):
    text: str = Field(..., min_length=20, max_length=50000)
    filename: str = Field(default="pasted_resume.txt", max_length=120)


class JobDescriptionRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    description: str = Field(..., min_length=20, max_length=20000)
    min_experience_years: float = Field(default=0.0, ge=0.0, le=40.0)


class MatchRequest(BaseModel):
    jd_title: str = Field(..., min_length=2, max_length=120)
    jd_text: str = Field(..., min_length=10, max_length=20000)
    min_experience_years: float = Field(default=0.0, ge=0.0, le=40.0)
    candidate_ids: list[int] = Field(default_factory=list)
    privacy_mode: bool = False
    weights: dict[str, float] | None = None


class CandidateUpdateRequest(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    github: str | None = None
    skills: list[str] | None = None
    education: list[str] | None = None
    experience_years: float | None = Field(default=None, ge=0.0, le=60.0)


class SkillGapRequest(BaseModel):
    candidate_id: int
    jd_title: str = Field(..., min_length=2, max_length=120)
    jd_text: str = Field(..., min_length=10, max_length=20000)
    min_experience_years: float = Field(default=0.0, ge=0.0, le=40.0)


class QualityCompareRequest(BaseModel):
    candidate_id_a: int
    candidate_id_b: int


class SQLRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=8000)
    limit: int = Field(default=200, ge=1, le=500)


class CareerExploreRequest(BaseModel):
    candidate_id: int | None = None
    custom_skills: list[str] = Field(default_factory=list)


class AiAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    candidate_id: int | None = None
    jd_title: str = Field(default="Data Analyst", max_length=120)
    jd_text: str = Field(default="", max_length=20000)
    min_experience_years: float = Field(default=0.0, ge=0.0, le=40.0)
    allow_external_ai: bool = False


class MatchExportRequest(BaseModel):
    jd_title: str = Field(..., min_length=2, max_length=120)
    jd_text: str = Field(..., min_length=10, max_length=20000)
    min_experience_years: float = Field(default=0.0, ge=0.0, le=40.0)
    candidate_ids: list[int] = Field(default_factory=list)
    privacy_mode: bool = True
    format: str = Field(default="csv")


@router.get("/health")
def health() -> dict[str, Any]:
    settings = get_settings()
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": settings.app_version,
        "gemini_configured": bool(get_gemini_api_key()),
    }


@router.post("/resumes/upload")
async def upload_resume(file: UploadFile = File(...)) -> dict[str, Any]:
    """Upload and parse a PDF, DOCX, or TXT resume securely."""
    settings = get_settings()
    orig_name = Path(file.filename or "resume.pdf").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only .pdf, .docx, and .txt files are supported.")

    content = await file.read()
    max_bytes = settings.talentiq_max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.talentiq_max_upload_mb} MB limit.")
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    safe_path = UPLOADS_DIR / f"{uuid.uuid4().hex[:8]}_{orig_name}"
    safe_path.write_bytes(content)

    t0 = time.perf_counter()
    try:
        raw_text = extract_text_from_file(safe_path)
        if not raw_text.strip():
            raise ValueError(
                "No readable text could be extracted (scanned/image PDF). "
                "Enable OCR preprocessing or upload a text-searchable PDF/DOCX/TXT."
            )
        parsed = parse_resume_text(raw_text, filename=orig_name)
        cid = save_candidate(parsed)
        parsed["id"] = cid
        record_processing_event(orig_name, ext, "success", (time.perf_counter() - t0) * 1000.0, parsed["word_count"])
        return {"status": "ok", "candidate": parsed}
    except Exception as exc:
        safe_path.unlink(missing_ok=True)
        record_processing_event(orig_name, ext, "failed", (time.perf_counter() - t0) * 1000.0, 0)
        raise HTTPException(status_code=400, detail=f"Resume parsing failed: {exc}") from exc


@router.post("/resumes/batch-upload")
async def batch_upload_resumes(files: list[UploadFile] = File(...)) -> dict[str, Any]:
    """Batch upload and parse up to 10 PDF/DOCX/TXT resumes."""
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files per batch upload.")
    results = []
    for f in files:
        try:
            res = await upload_resume(f)
            results.append({"filename": f.filename, "status": "ok", "candidate_id": res["candidate"]["id"]})
        except HTTPException as exc:
            results.append({"filename": f.filename, "status": "error", "detail": exc.detail})
    return {"processed": len(results), "results": results}


@router.post("/resumes/parse-text")
def parse_text_resume(req: ParseTextRequest) -> dict[str, Any]:
    """Parse pasted resume text and store candidate."""
    parsed = parse_resume_text(req.text, filename=Path(req.filename).name)
    cid = save_candidate(parsed)
    parsed["id"] = cid
    return {"status": "ok", "candidate": parsed}


@router.post("/resumes/seed-demo")
def seed_demo_candidates() -> dict[str, Any]:
    """Load the 6 anonymized synthetic benchmark resumes into SQLite for demonstration."""
    samples = json.loads((EVAL_DIR / "labeled_resumes.json").read_text(encoding="utf-8"))
    existing_files = {c["filename"] for c in list_candidates()}
    added = 0
    for item in samples:
        fname = f"{item['id']}.txt"
        if fname in existing_files:
            continue
        parsed = parse_resume_text(item["text"], filename=fname)
        save_candidate(parsed)
        added += 1
    return {"status": "ok", "added": added, "total_candidates": len(list_candidates())}


@router.get("/resumes")
def get_resumes(
    search: str = "",
    skill: str = "",
    min_exp: float | None = Query(default=None, ge=0.0),
    privacy_mode: bool = False,
) -> dict[str, Any]:
    """Search and filter parsed candidates."""
    rows = list_candidates(search=search, skill=skill, min_exp=min_exp, privacy_mode=privacy_mode)
    return {"count": len(rows), "candidates": rows}


@router.get("/resumes/{candidate_id}")
def get_resume_detail(candidate_id: int, privacy_mode: bool = False) -> dict[str, Any]:
    """Fetch full details for a single candidate."""
    rec = get_candidate(candidate_id, privacy_mode=privacy_mode)
    if rec is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return rec


@router.patch("/resumes/{candidate_id}")
def patch_resume_detail(candidate_id: int, req: CandidateUpdateRequest) -> dict[str, Any]:
    """Human-in-the-loop review and correction of extracted candidate fields."""
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    updated = update_candidate(candidate_id, updates)
    if updated is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {"status": "ok", "candidate": updated}


@router.delete("/resumes/{candidate_id}")
def remove_resume(candidate_id: int) -> dict[str, Any]:
    """Delete a candidate by ID."""
    ok = delete_candidate(candidate_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {"status": "ok", "deleted_id": candidate_id}


@router.delete("/resumes")
def purge_resumes() -> dict[str, Any]:
    """Delete all candidate records for privacy cleanup."""
    deleted = clear_all_candidates()
    return {"status": "ok", "deleted_count": deleted}


@router.get("/jds")
def get_jds() -> dict[str, Any]:
    jds = list_job_descriptions()
    enriched = [
        {**jd, "structured": analyze_job_description(jd["title"], jd["description"], jd["min_experience_years"])}
        for jd in jds
    ]
    return {"job_descriptions": enriched}


@router.post("/jds")
def create_jd(req: JobDescriptionRequest) -> dict[str, Any]:
    jd_id = save_job_description(req.title, req.description, req.min_experience_years)
    return {"status": "ok", "id": jd_id}


@router.post("/jds/analyze")
def analyze_jd_endpoint(req: JobDescriptionRequest) -> dict[str, Any]:
    return analyze_job_description(req.title, req.description, req.min_experience_years)


@router.delete("/jds/{jd_id}")
def remove_jd(jd_id: int) -> dict[str, Any]:
    if not delete_job_description(jd_id):
        raise HTTPException(status_code=404, detail="Job description not found.")
    return {"status": "ok"}


@router.post("/match")
def match_candidates(req: MatchRequest) -> dict[str, Any]:
    """Score and rank candidates against a Job Description with explainable skill-gap breakdown."""
    all_cands = list_candidates(include_raw=True, privacy_mode=req.privacy_mode)
    if req.candidate_ids:
        id_set = set(req.candidate_ids)
        all_cands = [c for c in all_cands if c["id"] in id_set]

    results = []
    for c in all_cands:
        res = score_candidate_against_jd(
            c,
            jd_title=req.jd_title,
            jd_text=req.jd_text,
            min_experience_years=req.min_experience_years,
            weights=req.weights,
        )
        results.append(res)
        if not req.privacy_mode and c.get("id"):
            save_match_evaluation(
                int(c["id"]),
                req.jd_title,
                res["overall_score"],
                res["breakdown"]["skill_coverage_pct"],
                res["breakdown"]["semantic_relevance_pct"],
            )
    results.sort(key=lambda x: x["overall_score"], reverse=True)
    return {"jd_title": req.jd_title, "count": len(results), "rankings": results}


@router.post("/skill-gap")
def skill_gap_endpoint(req: SkillGapRequest) -> dict[str, Any]:
    cand = get_candidate(req.candidate_id)
    if cand is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return analyze_skill_gaps(cand, req.jd_title, req.jd_text, req.min_experience_years)


@router.get("/quality/{candidate_id}")
def resume_quality_endpoint(candidate_id: int, privacy_mode: bool = False) -> dict[str, Any]:
    cand = get_candidate(candidate_id, privacy_mode=privacy_mode)
    if cand is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return evaluate_resume_quality(cand)


@router.post("/quality/compare")
def compare_resume_versions(req: QualityCompareRequest) -> dict[str, Any]:
    ca = get_candidate(req.candidate_id_a)
    cb = get_candidate(req.candidate_id_b)
    if ca is None or cb is None:
        raise HTTPException(status_code=404, detail="One or both candidates not found.")
    qa = evaluate_resume_quality(ca)
    qb = evaluate_resume_quality(cb)
    return {
        "version_a": qa,
        "version_b": qb,
        "score_delta": round(qb["overall_quality_score"] - qa["overall_quality_score"], 1),
    }


@router.get("/careers")
def list_career_profiles() -> dict[str, Any]:
    return {"roles": CAREER_ROLE_PROFILES}


@router.post("/careers/explore")
def explore_careers(req: CareerExploreRequest) -> dict[str, Any]:
    cand_skills: set[str] = set(req.custom_skills)
    cand_name = "Custom Skill Profile"
    if req.candidate_id is not None:
        cand = get_candidate(req.candidate_id)
        if cand:
            cand_skills = set(cand.get("skills") or [])
            cand_name = cand.get("name", "Candidate")

    explorations = []
    for role in CAREER_ROLE_PROFILES:
        req_set = set(role["required"])
        pref_set = set(role["preferred"])
        matched_req = sorted(req_set & cand_skills)
        matched_pref = sorted(pref_set & cand_skills)
        missing_req = sorted(req_set - cand_skills)
        transferable = [
            {"missing": m, "related_present": [r for r in RELATED_SKILL_CLUSTERS.get(m, []) if r in cand_skills]}
            for m in missing_req
            if any(r in cand_skills for r in RELATED_SKILL_CLUSTERS.get(m, []))
        ]
        cov = round((len(matched_req) / len(req_set)) * 100.0, 1) if req_set else 0.0
        explorations.append(
            {
                "role": role["role"],
                "summary": role["summary"],
                "required_coverage_pct": cov,
                "matched_required": matched_req,
                "matched_preferred": matched_pref,
                "missing_required": missing_req,
                "transferable_skills": transferable,
            }
        )
    explorations.sort(key=lambda x: x["required_coverage_pct"], reverse=True)
    return {
        "profile_name": cand_name,
        "explorations": explorations,
        "disclaimer": "Educational career exploration based on documented skills; not an authoritative prediction of career suitability.",
    }


@router.get("/sql/examples")
def sql_examples() -> dict[str, Any]:
    return {"queries": SAVED_SQL_QUERIES}


@router.post("/sql/execute")
def sql_execute(req: SQLRequest) -> dict[str, Any]:
    try:
        return execute_talent_sql(req.query, limit=req.limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/ai/ask")
def ai_ask(req: AiAskRequest) -> dict[str, Any]:
    cand = get_candidate(req.candidate_id) if req.candidate_id is not None else None
    return answer_career_question(
        question=req.question,
        candidate=cand,
        jd_title=req.jd_title,
        jd_text=req.jd_text,
        min_exp=req.min_experience_years,
        allow_external_ai=req.allow_external_ai,
    )


@router.post("/export/match-report")
def export_match_report(req: MatchExportRequest) -> Response:
    cands = list_candidates(include_raw=True, privacy_mode=req.privacy_mode)
    if req.candidate_ids:
        id_set = set(req.candidate_ids)
        cands = [c for c in cands if c["id"] in id_set]
    results = [
        score_candidate_against_jd(c, req.jd_title, req.jd_text, req.min_experience_years)
        for c in cands
    ]
    results.sort(key=lambda x: x["overall_score"], reverse=True)
    fmt = req.format.lower()
    if fmt == "excel":
        return Response(
            content=export_matches_excel(results, req.jd_title),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": 'attachment; filename="talentiq_match_report.xlsx"'},
        )
    if fmt == "pdf":
        return Response(
            content=export_matches_pdf(results, req.jd_title, req.privacy_mode),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="talentiq_match_report.pdf"'},
        )
    if fmt == "json":
        return Response(
            content=json.dumps({"jd_title": req.jd_title, "rankings": results}, indent=2).encode("utf-8"),
            media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="talentiq_match_report.json"'},
        )
    return Response(
        content=export_matches_csv(results, req.jd_title),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="talentiq_match_report.csv"'},
    )


@router.get("/analytics")
def talent_analytics() -> dict[str, Any]:
    """Return aggregate talent pool KPIs and distributions."""
    return compute_talent_analytics()


@router.get("/evaluation")
def nlp_evaluation() -> dict[str, Any]:
    """Run and return NLP skill extraction & JD ranking benchmark metrics."""
    return run_benchmark()


@router.get("/export/csv")
def export_csv(privacy_mode: bool = False) -> Response:
    """Export candidates as CSV (with optional PII masking)."""
    rows = list_candidates(privacy_mode=privacy_mode)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "name", "email", "phone", "experience_years", "education", "skills", "uploaded_at"])
    for r in rows:
        writer.writerow(
            [
                r["id"],
                r["name"],
                r["email"],
                r["phone"],
                r["experience_years"],
                "; ".join(r["education"]),
                "; ".join(r["skills"]),
                r["uploaded_at"],
            ]
        )
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="talentiq_candidates.csv"'},
    )


@router.get("/export/json")
def export_json(privacy_mode: bool = False) -> Response:
    """Export candidates as JSON (with optional PII masking)."""
    rows = list_candidates(privacy_mode=privacy_mode)
    return Response(
        content=json.dumps({"count": len(rows), "candidates": rows}, indent=2).encode("utf-8"),
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="talentiq_candidates.json"'},
    )
