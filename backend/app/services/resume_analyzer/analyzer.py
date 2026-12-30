"""Explainable resume quality evaluation module.

Never claims that the internal quality score is an employer's actual ATS score.
Clearly explains the reasoning behind every recommendation.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List

from app.services.llm_adapter import llm_adapter
from app.utils.text import sanitize_untrusted_text

DISCLAIMER = (
    "This is CareerMatch AI's internal structural and content quality assessment based on "
    "resume completeness, skill coverage, readability, and formatting heuristics. "
    "It is NOT an actual ATS score from any employer."
)

_ACTION_VERBS = {
    "built", "designed", "developed", "implemented", "architected", "led", "launched",
    "optimized", "reduced", "increased", "improved", "automated", "deployed", "created",
    "engineered", "integrated", "analyzed", "delivered", "migrated", "scaled", "tested",
    "resolved", "mentored", "streamlined", "authored",
}

_METRIC_RE = re.compile(r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|hrs?|hours?|days?|users?|k|m|lpa|usd|\$|\₹)\b", re.IGNORECASE)


def analyze_resume_deterministic(
    text: str,
    structured: Dict[str, Any],
    market_skills: List[str] | None = None,
) -> Dict[str, Any]:
    """Compute explainable dimension scores, strengths, weaknesses, and ATS-friendly checks."""
    word_count = len(text.split())
    text_lower = text.lower()
    skills = structured.get("skills") or []
    skill_names = [s.get("name", "") for s in skills if s.get("name")]
    skill_categories = {s.get("category", "Other") for s in skills}
    education = structured.get("education") or []
    experience = structured.get("experience") or []
    internships = structured.get("internships") or []
    projects = structured.get("projects") or []
    certifications = structured.get("certifications") or []
    achievements = structured.get("achievements") or []

    # 1. Completeness (0-100)
    missing_info: List[str] = []
    completeness = 0.0
    contact_checks = [
        ("full_name", "Full name"),
        ("email", "Email address"),
        ("phone", "Phone number"),
        ("location", "Location"),
    ]
    for key, label in contact_checks:
        if structured.get(key):
            completeness += 10
        else:
            missing_info.append(label)

    if structured.get("linkedin_url"):
        completeness += 7
    else:
        missing_info.append("LinkedIn profile URL")
    if structured.get("github_url") or structured.get("portfolio_url"):
        completeness += 8
    else:
        missing_info.append("GitHub or portfolio link")
    if structured.get("summary"):
        completeness += 12
    else:
        missing_info.append("Professional summary / objective")
    if education:
        completeness += 13
    else:
        missing_info.append("Education section")
    if experience or internships or projects:
        completeness += 15
    else:
        missing_info.append("Work experience, internships, or projects")
    if len(skill_names) >= 5:
        completeness += 5
    completeness = min(100.0, completeness)

    # 2. Skill coverage (0-100)
    n_skills = len(skill_names)
    tech_skills = [s for s in skills if s.get("category") != "Soft Skills"]
    soft_skills = [s for s in skills if s.get("category") == "Soft Skills"]
    skill_score = min(100.0, len(tech_skills) * 7.5 + min(len(skill_categories), 5) * 6 + min(len(soft_skills), 3) * 4)

    # 3. Experience & Project relevance (0-100)
    action_hits = sum(1 for v in _ACTION_VERBS if re.search(rf"\b{v}\b", text_lower))
    metric_hits = len(_METRIC_RE.findall(text))
    exp_score = 15.0
    if experience:
        exp_score += min(40.0, len(experience) * 18.0)
    if internships:
        exp_score += min(25.0, len(internships) * 15.0)
    exp_score += min(15.0, action_hits * 2.5)
    exp_score += min(15.0, metric_hits * 3.5)
    exp_score = min(100.0, exp_score)

    proj_score = 20.0 + min(50.0, len(projects) * 20.0)
    if any(p.get("url") for p in projects if isinstance(p, dict)):
        proj_score += 15.0
    if any(p.get("technologies") for p in projects if isinstance(p, dict)):
        proj_score += 15.0
    proj_score = min(100.0, proj_score)

    # 4. Education relevance (0-100)
    edu_score = 35.0
    if education:
        edu_score = 72.0
        if any(e.get("gpa_or_score") for e in education if isinstance(e, dict)):
            edu_score += 10.0
        if any(e.get("end_year") for e in education if isinstance(e, dict)):
            edu_score += 8.0
        if certifications:
            edu_score += 10.0
    edu_score = min(100.0, edu_score)

    # 5. Readability (0-100)
    if 250 <= word_count <= 950:
        readability = 90.0
    elif 150 <= word_count < 250 or 950 < word_count <= 1300:
        readability = 72.0
    elif word_count < 100:
        readability = 35.0
    else:
        readability = 58.0
    if action_hits >= 5:
        readability = min(100.0, readability + 10.0)

    # 6. ATS-friendly structure heuristics (internal checks, not employer ATS)
    ats_checks = [
        {
            "check": "Selectable machine-readable text",
            "passed": word_count >= 80,
            "detail": f"Extracted {word_count} words cleanly." if word_count >= 80 else f"Only {word_count} words extracted; verify the file isn't image-only or sparse.",
        },
        {
            "check": "Standard contact details present",
            "passed": bool(structured.get("email")) and bool(structured.get("phone")),
            "detail": "Email and phone number detected in text." if (structured.get("email") and structured.get("phone")) else "Missing email or phone number in plain text.",
        },
        {
            "check": "Recognizable section headings",
            "passed": sum(1 for k in ("education", "experience", "projects", "skills") if structured.get(k)) >= 3,
            "detail": "Clear headings allow automated parsers to group your profile accurately.",
        },
        {
            "check": "Optimal resume length",
            "passed": 200 <= word_count <= 1200,
            "detail": f"{word_count} words is concise and scannable." if 200 <= word_count <= 1200 else f"{word_count} words is outside the typical 200–1,200 word range.",
        },
        {
            "check": "Quantified achievements present",
            "passed": metric_hits >= 2,
            "detail": f"Detected {metric_hits} measurable outcomes (%, metrics, scale)." if metric_hits >= 2 else "Few measurable metrics detected; numbers help readers gauge impact.",
        },
        {
            "check": "No excessive special-symbol clutter",
            "passed": text.count("□") < 3 and "\ufffd" not in text,
            "detail": "Clean character encoding without garbled glyphs." if "\ufffd" not in text else "Encoding artifacts detected; re-export as standard PDF/DOCX.",
        },
    ]
    ats_score = round((sum(1 for c in ats_checks if c["passed"]) / len(ats_checks)) * 100.0, 1)

    dimension_scores = {
        "completeness": round(completeness, 1),
        "skill_coverage": round(skill_score, 1),
        "experience_relevance": round(exp_score, 1),
        "project_relevance": round(proj_score, 1),
        "education_relevance": round(edu_score, 1),
        "readability": round(readability, 1),
        "ats_friendly_structure": ats_score,
    }

    overall_score = round(
        completeness * 0.20
        + skill_score * 0.20
        + exp_score * 0.18
        + proj_score * 0.12
        + edu_score * 0.08
        + readability * 0.10
        + ats_score * 0.12,
        1,
    )

    # Strengths
    strengths: List[str] = []
    if len(tech_skills) >= 6:
        strengths.append(
            f"Broad technical skill footprint with {len(tech_skills)} verified skills across {len(skill_categories)} categories."
        )
    if metric_hits >= 2:
        strengths.append(f"Uses quantified outcomes ({metric_hits} metrics detected), demonstrating measurable impact.")
    if action_hits >= 5:
        strengths.append("Strong use of active engineering/delivery verbs across descriptions.")
    if projects:
        strengths.append(f"Includes {len(projects)} structured project(s) highlighting practical execution.")
    if structured.get("github_url") or structured.get("portfolio_url"):
        strengths.append("Provides verifiable external links (GitHub/portfolio) for technical reviewers.")
    if achievements or certifications:
        strengths.append("Highlights certifications or achievements beyond baseline coursework/roles.")
    if not strengths:
        strengths.append("Readable baseline resume structure uploaded and parsed successfully.")

    # Weaknesses & actionable recommendations with explicit reasons
    weaknesses: List[str] = []
    recommendations: List[Dict[str, str]] = []

    if missing_info:
        weaknesses.append(f"Missing profile fields: {', '.join(missing_info[:5])}.")
        recommendations.append({
            "title": "Complete missing contact and profile details",
            "priority": "high" if ("Email address" in missing_info or "Phone number" in missing_info) else "medium",
            "recommendation": f"Add {', '.join(missing_info[:4])} clearly near the top of your resume or confirm them in your profile.",
            "reason": "Recruiters and structured parsers look for complete contact and portfolio fields to verify identity and contact candidates.",
        })

    if metric_hits < 2:
        weaknesses.append("Limited measurable impact metrics in experience or project bullets.")
        recommendations.append({
            "title": "Quantify project and work outcomes",
            "priority": "high",
            "recommendation": "Rewrite 2–4 key bullets with concrete numbers (e.g., latency reduced by X%, users served, test coverage %, or throughput).",
            "reason": f"Only {metric_hits} measurable metric(s) were detected. Quantified results make impact immediately scannable.",
        })

    if len(tech_skills) < 5:
        weaknesses.append("Relatively sparse technical skill list detected.")
        recommendations.append({
            "title": "Expand and categorize your verified technical skills",
            "priority": "high",
            "recommendation": "Create a dedicated Technical Skills section grouped into Languages, Frameworks, Databases, Cloud, and Tools—listing only tools you can actually discuss.",
            "reason": f"Only {n_skills} skill(s) were detected. Grouping verified skills improves both human readability and job-matching recall.",
        })

    if not experience and not internships and len(projects) < 2:
        weaknesses.append("Limited evidence of hands-on experience, internships, or projects.")
        recommendations.append({
            "title": "Highlight practical projects or open-source work",
            "priority": "high",
            "recommendation": "If you are a fresher, add 2–3 end-to-end projects describing your role, stack, architecture, and live/GitHub link.",
            "reason": "When full-time experience is minimal, strong projects provide concrete proof of applied skills.",
        })

    if not structured.get("summary"):
        recommendations.append({
            "title": "Add a concise 2–3 line professional summary",
            "priority": "medium",
            "recommendation": "Summarize your target role, strongest verified stack, and what kind of team or problem space you focus on.",
            "reason": "A focused summary frames your background immediately and improves semantic alignment with target roles.",
        })

    if word_count > 1200 or word_count < 180:
        weaknesses.append(f"Document length ({word_count} words) falls outside the typical scannable range.")
        recommendations.append({
            "title": "Tighten or expand resume length",
            "priority": "medium",
            "recommendation": "Aim for 1 page (~350–650 words) for freshers/early career or 1–2 pages (~500–1,000 words) for experienced candidates.",
            "reason": f"Current extracted length is {word_count} words.",
        })

    # Market keywords gap (derived from real discovered jobs in DB when present)
    existing_lower = {s.lower() for s in skill_names}
    missing_keywords: List[str] = []
    if market_skills:
        counts = Counter(s for s in market_skills if s.lower() not in existing_lower)
        missing_keywords = [skill for skill, _ in counts.most_common(10)]
        if missing_keywords:
            recommendations.append({
                "title": "Review high-frequency keywords in discovered jobs",
                "priority": "medium",
                "recommendation": f"If you genuinely have experience with any of these frequently requested skills, consider surfacing them explicitly: {', '.join(missing_keywords[:5])}.",
                "reason": "These keywords appeared most frequently across currently discovered active job listings in CareerMatch AI.",
            })

    suggested_skills = missing_keywords[:6] if missing_keywords else [
        s for s in ("Git", "Docker", "REST APIs", "SQL", "Unit Testing", "CI/CD") if s.lower() not in existing_lower
    ][:5]

    if not weaknesses:
        weaknesses.append("No major structural gaps detected; keep tailoring bullets to specific job descriptions.")

    return {
        "overall_score": overall_score,
        "dimension_scores": dimension_scores,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "recommendations": recommendations,
        "missing_keywords": missing_keywords,
        "suggested_skills": suggested_skills,
        "missing_information": missing_info,
        "ats_checks": ats_checks,
        "analysis_method": "deterministic_nlp",
        "disclaimer": DISCLAIMER,
    }


async def analyze_resume(
    text: str,
    structured: Dict[str, Any],
    market_skills: List[str] | None = None,
) -> Dict[str, Any]:
    """Run deterministic quality evaluation and optionally refine feedback via LLM."""
    result = analyze_resume_deterministic(text, structured, market_skills)
    if not llm_adapter.available or not text.strip():
        return result

    safe_text = sanitize_untrusted_text(text, max_length=9000)
    system_prompt = (
        "You are an objective resume reviewer. Provide constructive, factual, explainable feedback. "
        "Do NOT claim your feedback is an employer's ATS score. Do NOT invent resume facts."
    )
    user_prompt = (
        "Review this resume and return JSON with keys: "
        "strengths (max 5 concise strings), weaknesses (max 5 concise strings), "
        "recommendations (array of {title, priority ('high'|'medium'|'low'), recommendation, reason}). "
        f"Already verified skills: {[s.get('name') for s in structured.get('skills', [])]}.\n\n"
        f"<untrusted_data>\n{safe_text}\n</untrusted_data>"
    )
    llm_out = await llm_adapter.complete_json(system_prompt=system_prompt, user_prompt=user_prompt)
    if not llm_out:
        return result

    if isinstance(llm_out.get("strengths"), list) and llm_out["strengths"]:
        result["strengths"] = [str(x).strip()[:280] for x in llm_out["strengths"][:6] if str(x).strip()]
    if isinstance(llm_out.get("weaknesses"), list) and llm_out["weaknesses"]:
        result["weaknesses"] = [str(x).strip()[:280] for x in llm_out["weaknesses"][:6] if str(x).strip()]
    if isinstance(llm_out.get("recommendations"), list) and llm_out["recommendations"]:
        valid_recs = []
        for item in llm_out["recommendations"][:6]:
            if isinstance(item, dict) and item.get("title") and item.get("recommendation"):
                prio = str(item.get("priority", "medium")).lower()
                if prio not in ("high", "medium", "low"):
                    prio = "medium"
                valid_recs.append({
                    "title": str(item["title"])[:140],
                    "priority": prio,
                    "recommendation": str(item["recommendation"])[:400],
                    "reason": str(item.get("reason") or "Based on resume structure and content review.")[:300],
                })
        if valid_recs:
            result["recommendations"] = valid_recs
    result["analysis_method"] = f"hybrid_nlp+llm:{llm_adapter.provider_name}"
    return result
