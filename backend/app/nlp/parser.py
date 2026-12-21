"""Structured resume text extraction and NLP field parsing."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

import docx
import pdfplumber
from dateutil import parser as date_parser

from backend.app.nlp.taxonomy import SKILL_TO_CATEGORY, extract_skills_with_context

SECTION_HEADERS = {
    "summary": r"^(?:professional\s+summary|summary|profile|objective|about\s+me)\b",
    "skills": r"^(?:technical\s+skills|skills|core\s+competencies|tech\s+stack)\b",
    "experience": r"^(?:work\s+experience|professional\s+experience|experience|employment|internships?)\b",
    "education": r"^(?:education|academic\s+background|qualifications)\b",
    "projects": r"^(?:projects|key\s+projects|academic\s+projects)\b",
    "certifications": r"^(?:certifications?|licenses?|achievements?)\b",
}

DEGREE_PATTERNS = [
    (r"\b(?:Ph\.?D\.?|Doctor of Philosophy)\b", "Ph.D."),
    (r"\b(?:M\.?Tech|Master of Technology)\b", "M.Tech"),
    (r"\b(?:M\.?S\.?|M\.?Sc\.?|Master of Science)\b", "M.Sc / MS"),
    (r"\b(?:MBA|Master of Business Administration)\b", "MBA"),
    (r"\b(?:MCA|Master of Computer Applications)\b", "MCA"),
    (r"\b(?:B\.?Tech|Bachelor of Technology)\b", "B.Tech"),
    (r"\b(?:B\.?E\.?|Bachelor of Engineering)\b", "B.E."),
    (r"\b(?:B\.?Sc?\.?|Bachelor of Science)\b", "B.Sc / BS"),
    (r"\b(?:BCA|Bachelor of Computer Applications)\b", "BCA"),
    (r"\b(?:B\.?Com|M\.?Com|BA|MA|Diploma)\b", "Other Degree / Diploma"),
]


def extract_text_from_file(filepath: Path) -> str:
    """Extract raw text safely from PDF, DOCX, or TXT files."""
    ext = filepath.suffix.lower()
    if ext == ".pdf":
        parts: list[str] = []
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                txt = page.extract_text()
                if txt:
                    parts.append(txt)
        return "\n".join(parts)
    if ext == ".docx":
        document = docx.Document(filepath)
        lines = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    lines.append(row_txt)
        return "\n".join(lines)
    if ext == ".txt":
        return filepath.read_text(encoding="utf-8", errors="replace")
    raise ValueError(f"Unsupported file extension: {ext}. Supported: .pdf, .docx, .txt")


def split_sections(text: str) -> dict[str, str]:
    """Split resume text into logical sections using header heuristics."""
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched_section = None
        if len(line) <= 45:
            cleaned = re.sub(r"[:\-–—_]+$", "", line).strip()
            for sec_name, pat in SECTION_HEADERS.items():
                if re.match(pat, cleaned, re.IGNORECASE):
                    matched_section = sec_name
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(line)
    return {k: "\n".join(v) for k, v in sections.items() if v}


def extract_email(text: str) -> str:
    matches = re.findall(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", text)
    return matches[0] if matches else "Not found"


def extract_phone(text: str) -> str:
    patterns = [
        r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3}\)?[\s\-]?\d{3}[\s\-]?\d{4})",
        r"(?:\+91[\s\-]?\d{5}[\s\-]?\d{5})",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return re.sub(r"\s+", " ", m.group(0)).strip()
    return "Not found"


def extract_name(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    for line in lines[:8]:
        if "@" in line or "http" in line.lower() or "linkedin" in line.lower():
            continue
        if re.match(r"^[A-Z][a-zA-Z\-\.]+(?:\s+[A-Z][a-zA-Z\-\.]+){1,3}$", line):
            return line
    m = re.search(r"(?i)name\s*[:\-]\s*([A-Z][a-zA-Z\s]{3,40})", text)
    if m:
        return m.group(1).strip()
    return lines[0][:50] if lines else "Not found"


def extract_linkedin(text: str) -> str:
    m = re.search(r"linkedin\.com/in/([a-zA-Z0-9\-_]+)", text, re.IGNORECASE)
    return f"linkedin.com/in/{m.group(1)}" if m else "Not found"


def extract_github(text: str) -> str:
    m = re.search(r"github\.com/([a-zA-Z0-9\-_]+)", text, re.IGNORECASE)
    return f"github.com/{m.group(1)}" if m else "Not found"


def extract_education(text: str) -> list[str]:
    found: list[str] = []
    for pat, label in DEGREE_PATTERNS:
        if re.search(pat, text, re.IGNORECASE) and label not in found:
            found.append(label)
    return found if found else ["Not specified"]


def _parse_date_token(token: str) -> datetime | None:
    tok = token.strip()
    if re.match(r"^(?:present|current|now|till\s+date)$", tok, re.IGNORECASE):
        return datetime.now()
    try:
        return date_parser.parse(tok, default=datetime(2020, 1, 1))
    except Exception:
        return None


def extract_experience_years(text: str, sections: dict[str, str]) -> tuple[float, str]:
    """Estimate years of experience via explicit mentions and merged date-range intervals."""
    explicit = re.findall(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:work\s+|industry\s+)?experience",
        text,
        re.IGNORECASE,
    )
    explicit_yrs = max((float(x) for x in explicit), default=0.0)

    exp_text = sections.get("experience", text)
    range_pat = re.compile(
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{2}/\d{4}|\b(?:19|20)\d{2})\s*(?:-|–|—|to)\s*"
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{2}/\d{4}|\b(?:19|20)\d{2}|Present|Current|Now)",
        re.IGNORECASE,
    )
    intervals: list[tuple[datetime, datetime]] = []
    for start_tok, end_tok in range_pat.findall(exp_text):
        s_dt = _parse_date_token(start_tok)
        e_dt = _parse_date_token(end_tok)
        if s_dt and e_dt and e_dt >= s_dt and (e_dt.year - s_dt.year) <= 45:
            intervals.append((s_dt, e_dt))

    merged_days = 0
    if intervals:
        intervals.sort(key=lambda x: x[0])
        cur_s, cur_e = intervals[0]
        for s_dt, e_dt in intervals[1:]:
            if s_dt <= cur_e:
                cur_e = max(cur_e, e_dt)
            else:
                merged_days += (cur_e - cur_s).days
                cur_s, cur_e = s_dt, e_dt
        merged_days += (cur_e - cur_s).days

    range_yrs = round(merged_days / 365.25, 1)
    best_yrs = max(explicit_yrs, range_yrs)
    if best_yrs > 0:
        return round(best_yrs, 1), f"{round(best_yrs, 1)} years"
    if re.search(r"(?i)\b(?:fresher|entry[\s\-]?level|student|undergraduate)\b", text):
        return 0.0, "Fresher / Entry Level"
    return 0.0, "Not specified"


def parse_resume_text(text: str, filename: str = "pasted_resume.txt") -> dict[str, Any]:
    """Parse raw resume text into structured candidate fields, evidence, and confidence scores."""
    sections = split_sections(text)
    skill_ctx = extract_skills_with_context(text)
    skills = skill_ctx["skills"]
    skills_by_category = skill_ctx["by_category"]
    exp_years, exp_label = extract_experience_years(text, sections)

    name = extract_name(text)
    email = extract_email(text)
    phone = extract_phone(text)
    linkedin = extract_linkedin(text)
    github = extract_github(text)
    education = extract_education(text)

    proj_lines = [ln.strip() for ln in sections.get("projects", "").splitlines() if ln.strip()][:8]
    cert_lines = [ln.strip() for ln in sections.get("certifications", "").splitlines() if ln.strip()][:8]
    exp_lines = [ln.strip() for ln in sections.get("experience", "").splitlines() if ln.strip()]
    internships = [ln for ln in exp_lines if re.search(r"\bintern\b|\binternship\b", ln, re.I)][:5]
    achievements = [
        ln.strip()
        for ln in text.splitlines()
        if re.search(r"\b(award|winner|finalist|hackathon|rank|scholarship|published|patent|honors?)\b", ln, re.I)
    ][:6]

    programming_languages = [s for s in skills if s in {
        "Python", "SQL", "Java", "JavaScript", "TypeScript", "C++", "C#", "C", "Go", "Rust", "R", "Scala", "PHP", "Kotlin", "Swift",
    }]
    soft_skills = skills_by_category.get("Soft Skills & Practices", [])
    tools_frameworks = [
        s for s in skills
        if SKILL_TO_CATEGORY.get(s) in ("Data Analytics", "Database Engineering", "AI & Machine Learning", "Cloud Computing", "DevOps")
    ]

    field_confidence = {
        "name": 0.90 if name != "Not found" and len(name.split()) >= 2 else (0.55 if name != "Not found" else 0.0),
        "email": 0.98 if email != "Not found" else 0.0,
        "phone": 0.92 if phone != "Not found" else 0.0,
        "skills": round(min(0.96, 0.50 + 0.04 * len(skills)), 2) if skills else 0.0,
        "education": 0.90 if education != ["Not specified"] else 0.0,
        "experience": 0.85 if exp_years > 0 else (0.65 if exp_label == "Fresher / Entry Level" else 0.25),
    }

    return {
        "filename": filename,
        "name": name,
        "email": email,
        "phone": phone,
        "linkedin": linkedin,
        "github": github,
        "skills": skills,
        "skills_by_category": skills_by_category,
        "programming_languages": programming_languages,
        "tools_frameworks": tools_frameworks,
        "soft_skills": soft_skills,
        "education": education,
        "experience_years": exp_years,
        "experience": exp_label,
        "projects": proj_lines,
        "certifications": cert_lines,
        "internships": internships,
        "achievements": achievements,
        "sections": sections,
        "sections_detected": sorted(sections.keys()),
        "evidence_snippets": skill_ctx["evidence"],
        "context_notes": skill_ctx["context_notes"],
        "field_confidence": field_confidence,
        "word_count": len(text.split()),
        "raw_text": text[:6000],
    }


def mask_pii(record: dict[str, Any]) -> dict[str, Any]:
    """Return a privacy-masked copy of a candidate record (hides name/email/phone/links)."""
    masked = dict(record)
    cid = masked.get("id", "X")
    masked["name"] = f"Candidate #{cid}"
    masked["email"] = "[REDACTED]"
    masked["phone"] = "[REDACTED]"
    masked["linkedin"] = "[REDACTED]"
    masked["github"] = "[REDACTED]"
    return masked
