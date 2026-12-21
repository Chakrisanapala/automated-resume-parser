"""REST API endpoints for TalentIQ — Intelligent Resume Analytics Platform."""

from __future__ import annotations

import csv
import io
import json
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.app.core.config import ALLOWED_EXTENSIONS, EVAL_DIR, UPLOADS_DIR, get_settings
from backend.app.database.sqlite_store import (
    compute_talent_analytics,
    delete_candidate,
    get_candidate,
    list_candidates,
    list_job_descriptions,
    save_candidate,
    save_job_description,
)
from backend.app.evaluation.benchmark import run_benchmark
from backend.app.nlp.matcher import score_candidate_against_jd
from backend.app.nlp.parser import extract_text_from_file, parse_resume_text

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


@router.get("/health")
def health() -> dict[str, str]:
    settings = get_settings()
    return {"status": "healthy", "app": settings.app_name, "version": settings.app_version}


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

    try:
        raw_text = extract_text_from_file(safe_path)
        if not raw_text.strip():
            raise ValueError("No readable text could be extracted from this file.")
        parsed = parse_resume_text(raw_text, filename=orig_name)
        cid = save_candidate(parsed)
        parsed["id"] = cid
        return {"status": "ok", "candidate": parsed}
    except Exception as exc:
        safe_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Resume parsing failed: {exc}") from exc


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


@router.delete("/resumes/{candidate_id}")
def remove_resume(candidate_id: int) -> dict[str, Any]:
    """Delete a candidate by ID."""
    ok = delete_candidate(candidate_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Candidate not found.")
    return {"status": "ok", "deleted_id": candidate_id}


@router.get("/jds")
def get_jds() -> dict[str, Any]:
    return {"job_descriptions": list_job_descriptions()}


@router.post("/jds")
def create_jd(req: JobDescriptionRequest) -> dict[str, Any]:
    jd_id = save_job_description(req.title, req.description, req.min_experience_years)
    return {"status": "ok", "id": jd_id}


@router.post("/match")
def match_candidates(req: MatchRequest) -> dict[str, Any]:
    """Score and rank candidates against a Job Description with explainable skill-gap breakdown."""
    all_cands = list_candidates(include_raw=True, privacy_mode=req.privacy_mode)
    if req.candidate_ids:
        id_set = set(req.candidate_ids)
        all_cands = [c for c in all_cands if c["id"] in id_set]

    results = [
        score_candidate_against_jd(
            c,
            jd_title=req.jd_title,
            jd_text=req.jd_text,
            min_experience_years=req.min_experience_years,
        )
        for c in all_cands
    ]
    results.sort(key=lambda x: x["overall_score"], reverse=True)
    return {"jd_title": req.jd_title, "count": len(results), "rankings": results}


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
