"""Resume quality analyzer tests."""

from __future__ import annotations

from app.services.resume_analyzer.analyzer import DISCLAIMER, analyze_resume_deterministic
from app.services.resume_parser.parser import parse_resume_rule_based
from tests.conftest import SAMPLE_RESUME_LINES


def test_resume_analyzer_produces_explainable_score():
    text = "\n".join(SAMPLE_RESUME_LINES)
    structured, _ = parse_resume_rule_based(text)
    result = analyze_resume_deterministic(text, structured, market_skills=["Kubernetes", "AWS", "Redis", "Kubernetes"])

    assert 0 <= result["overall_score"] <= 100
    assert result["disclaimer"] == DISCLAIMER
    assert "NOT an actual ATS score" in result["disclaimer"]
    assert "Kubernetes" in result["missing_keywords"]
    assert len(result["strengths"]) >= 1
    assert len(result["ats_checks"]) == 6
    # Verify character encoding check works accurately (not falsely failing)
    encoding_check = next(c for c in result["ats_checks"] if "symbol clutter" in c["check"])
    assert encoding_check["passed"] is True
    for rec in result["recommendations"]:
        assert rec["reason"]
        assert rec["priority"] in ("high", "medium", "low")
