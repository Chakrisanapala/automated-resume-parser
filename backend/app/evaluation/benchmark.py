"""Reproducible evaluation benchmark on labeled synthetic resumes."""

from __future__ import annotations

import json
from typing import Any

from backend.app.core.config import EVAL_DIR
from backend.app.database.sqlite_store import DEFAULT_JOB_DESCRIPTIONS
from backend.app.nlp.matcher import score_candidate_against_jd
from backend.app.nlp.parser import parse_resume_text


def run_benchmark() -> dict[str, Any]:
    """Evaluate skill extraction Precision/Recall/F1 and JD ranking accuracy on labeled fixtures."""
    bench_path = EVAL_DIR / "labeled_resumes.json"
    samples = json.loads(bench_path.read_text(encoding="utf-8"))

    per_sample: list[dict[str, Any]] = []
    tp_total = fp_total = fn_total = 0
    parsed_candidates: list[dict[str, Any]] = []

    for item in samples:
        parsed = parse_resume_text(item["text"], filename=f"{item['id']}.txt")
        parsed["id"] = item["id"]
        parsed["target_role"] = item["role"]
        parsed_candidates.append(parsed)

        pred_set = set(parsed["skills"])
        gold_set = set(item["expected_skills"])
        tp = len(pred_set & gold_set)
        fp = len(pred_set - gold_set)
        fn = len(gold_set - pred_set)
        tp_total += tp
        fp_total += fp
        fn_total += fn

        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
        per_sample.append(
            {
                "id": item["id"],
                "role": item["role"],
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "exp_years_pred": parsed["experience_years"],
                "exp_years_expected_min": item["expected_min_exp_years"],
            }
        )

    micro_prec = tp_total / (tp_total + fp_total) if (tp_total + fp_total) else 0.0
    micro_rec = tp_total / (tp_total + fn_total) if (tp_total + fn_total) else 0.0
    micro_f1 = (2 * micro_prec * micro_rec / (micro_prec + micro_rec)) if (micro_prec + micro_rec) else 0.0

    # Evaluate Top-1 role ranking accuracy across default JDs:
    # Compare Keyword Baseline vs TF-IDF Only vs Hybrid Explainable
    jd_ranking_results = []
    top1_hits = 0
    keyword_hits = 0
    tfidf_hits = 0
    for jd in DEFAULT_JOB_DESCRIPTIONS:
        scored = []
        for c in parsed_candidates:
            res = score_candidate_against_jd(c, jd["title"], jd["description"], jd["min_experience_years"])
            scored.append(
                {
                    "candidate_id": c["id"],
                    "target_role": c["target_role"],
                    "score": res["overall_score"],
                    "keyword_score": res["method_comparison"]["keyword_only_pct"],
                    "tfidf_score": res["method_comparison"]["tfidf_only_pct"],
                }
            )
        by_hybrid = sorted(scored, key=lambda x: x["score"], reverse=True)
        by_kw = sorted(scored, key=lambda x: x["keyword_score"], reverse=True)
        by_tf = sorted(scored, key=lambda x: x["tfidf_score"], reverse=True)

        is_hit = by_hybrid[0]["target_role"] == jd["title"]
        if is_hit:
            top1_hits += 1
        if by_kw[0]["target_role"] == jd["title"]:
            keyword_hits += 1
        if by_tf[0]["target_role"] == jd["title"]:
            tfidf_hits += 1

        jd_ranking_results.append(
            {
                "jd_title": jd["title"],
                "top_candidate": by_hybrid[0]["candidate_id"],
                "top_candidate_role": by_hybrid[0]["target_role"],
                "top_score": by_hybrid[0]["score"],
                "top1_relevant": is_hit,
            }
        )

    # PII / Name Invariance Test: verify changing name/email/phone produces 0.00 score delta
    invariance_max_delta = 0.0
    if parsed_candidates:
        sample_c = dict(parsed_candidates[0])
        alt_c = dict(sample_c)
        alt_c["name"] = "Alex Morgan"
        alt_c["email"] = "alex.morgan@example.org"
        alt_c["phone"] = "+1-555-0199"
        s1 = score_candidate_against_jd(sample_c, DEFAULT_JOB_DESCRIPTIONS[0]["title"], DEFAULT_JOB_DESCRIPTIONS[0]["description"])["overall_score"]
        s2 = score_candidate_against_jd(alt_c, DEFAULT_JOB_DESCRIPTIONS[0]["title"], DEFAULT_JOB_DESCRIPTIONS[0]["description"])["overall_score"]
        invariance_max_delta = round(abs(s1 - s2), 6)

    return {
        "sample_count": len(samples),
        "skill_extraction_micro": {
            "precision": round(micro_prec, 4),
            "recall": round(micro_rec, 4),
            "f1": round(micro_f1, 4),
            "tp": tp_total,
            "fp": fp_total,
            "fn": fn_total,
        },
        "jd_top1_accuracy": round(top1_hits / len(DEFAULT_JOB_DESCRIPTIONS), 4),
        "method_top1_comparison": {
            "keyword_baseline": round(keyword_hits / len(DEFAULT_JOB_DESCRIPTIONS), 4),
            "tfidf_baseline": round(tfidf_hits / len(DEFAULT_JOB_DESCRIPTIONS), 4),
            "hybrid_explainable": round(top1_hits / len(DEFAULT_JOB_DESCRIPTIONS), 4),
        },
        "pii_invariance_check": {
            "max_score_delta": invariance_max_delta,
            "passed": invariance_max_delta == 0.0,
        },
        "jd_ranking_results": jd_ranking_results,
        "per_sample": per_sample,
        "note": "Evaluated on curated synthetic labeled resumes (evaluation/labeled_resumes.json).",
    }
