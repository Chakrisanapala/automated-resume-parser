"""Integration tests for SQLite store and FastAPI endpoints (including PDF/DOCX uploads)."""

from __future__ import annotations

import io
from pathlib import Path

import docx
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from backend.app.main import app


def _make_pdf_bytes(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 750, text)
    c.save()
    return buf.getvalue()


def _make_docx_bytes(text: str) -> bytes:
    doc = docx.Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_api_end_to_end(tmp_path: Path, monkeypatch):
    monkeypatch.setattr("backend.app.database.sqlite_store.DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr("backend.app.core.config.UPLOADS_DIR", tmp_path / "uploads")
    (tmp_path / "uploads").mkdir(parents=True, exist_ok=True)

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200

        # Upload PDF
        pdf_bytes = _make_pdf_bytes(
            "Riya Patel | riya@example.com | Skills: Python, SQL, Pandas, FastAPI | 2 years of experience"
        )
        r_pdf = client.post(
            "/api/resumes/upload",
            files={"file": ("riya.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_pdf.status_code == 200
        assert "Python" in r_pdf.json()["candidate"]["skills"]

        # Upload DOCX
        docx_bytes = _make_docx_bytes(
            "Vikram Rao | vikram@example.com | Skills: PyTorch, NLP, Docker, scikit-learn | M.Tech"
        )
        r_docx = client.post(
            "/api/resumes/upload",
            files={
                "file": (
                    "vikram.docx",
                    docx_bytes,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            },
        )
        assert r_docx.status_code == 200
        assert "PyTorch" in r_docx.json()["candidate"]["skills"]

        # Reject invalid extension
        r_bad = client.post(
            "/api/resumes/upload",
            files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
        )
        assert r_bad.status_code == 400

        # Privacy mode search
        r_list = client.get("/api/resumes?privacy_mode=true")
        assert r_list.status_code == 200
        assert all(c["email"] == "[REDACTED]" for c in r_list.json()["candidates"])

        # JD match
        r_match = client.post(
            "/api/match",
            json={
                "jd_title": "Data Analyst",
                "jd_text": "Python, SQL, Pandas, Tableau",
                "min_experience_years": 1.0,
                "privacy_mode": True,
            },
        )
        assert r_match.status_code == 200
        assert r_match.json()["count"] >= 2

        # Exports
        assert client.get("/api/export/csv?privacy_mode=true").status_code == 200
        assert client.get("/api/export/json?privacy_mode=true").status_code == 200
        assert client.get("/api/analytics").status_code == 200
        assert client.get("/api/evaluation").status_code == 200
