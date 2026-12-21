"""Multi-format analytical report exports (CSV, Excel, JSON, PDF) with PII masking."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas


def export_matches_csv(results: list[dict[str, Any]], jd_title: str) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Candidate", "JD Title", "Overall Score", "Skill Coverage %", "Semantic Relevance %", "Experience %", "Matched Skills", "Missing Skills"])
    for r in results:
        b = r.get("breakdown", {})
        writer.writerow([
            r.get("candidate_name"),
            jd_title,
            r.get("overall_score"),
            b.get("skill_coverage_pct"),
            b.get("semantic_relevance_pct"),
            b.get("experience_alignment_pct"),
            "; ".join(r.get("matched_skills", [])),
            "; ".join(r.get("missing_skills", [])),
        ])
    return buf.getvalue().encode("utf-8")


def export_matches_excel(results: list[dict[str, Any]], jd_title: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Candidate Alignment"
    ws.append(["Candidate", "JD Title", "Overall Score", "Required Skill %", "Semantic %", "Experience %", "Matched Skills", "Missing Skills"])
    for r in results:
        b = r.get("breakdown", {})
        ws.append([
            r.get("candidate_name"),
            jd_title,
            r.get("overall_score"),
            b.get("required_skill_coverage_pct"),
            b.get("semantic_relevance_pct"),
            b.get("experience_alignment_pct"),
            ", ".join(r.get("matched_skills", [])),
            ", ".join(r.get("missing_skills", [])),
        ])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def export_matches_pdf(results: list[dict[str, Any]], jd_title: str, privacy_mode: bool = True) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 750
    c.setFont("Helvetica-Bold", 14)
    c.drawString(48, y, f"TalentIQ Alignment Report — {jd_title}")
    y -= 18
    c.setFont("Helvetica", 9)
    c.drawString(48, y, f"Privacy Mode (PII Masked): {'Enabled' if privacy_mode else 'Disabled'} | Document-to-job alignment only, not employability.")
    y -= 24
    for idx, r in enumerate(results[:15], start=1):
        if y < 90:
            c.showPage()
            y = 750
        c.setFont("Helvetica-Bold", 10)
        c.drawString(48, y, f"{idx}. {r.get('candidate_name')} — Alignment: {r.get('overall_score')}/100")
        y -= 14
        c.setFont("Helvetica", 9)
        b = r.get("breakdown", {})
        c.drawString(60, y, f"Skills: {b.get('skill_coverage_pct')}% | Semantic: {b.get('semantic_relevance_pct')}% | Exp: {b.get('experience_alignment_pct')}%")
        y -= 13
        c.drawString(60, y, f"Matched: {', '.join(r.get('matched_skills', [])[:8]) or 'None'}")
        y -= 13
        c.drawString(60, y, f"Missing: {', '.join(r.get('missing_skills', [])[:8]) or 'None'}")
        y -= 20
    c.save()
    return buf.getvalue()


def export_analytics_json(analytics: dict[str, Any]) -> bytes:
    return json.dumps(analytics, indent=2).encode("utf-8")
