"""Explainable hybrid job matching & ranking engine.

Weights (configurable defaults, not scientifically validated hiring predictors):
- Required skill match: 35%
- Semantic relevance: 25%
- Experience compatibility: 15%
- Role alignment: 10%
- Education compatibility: 5%
- Candidate preferences: 10%

Fairness rule: NEVER uses protected attributes (gender, race, religion, caste,
age, disability, marital status, etc.) to rank candidates or recommend jobs.
Never equates compatibility score with probability of being hired.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.services.matching_engine.embeddings import compute_semantic_similarities

MATCH_DISCLAIMER = (
    "Compatibility scores are configurable heuristic estimates based on skills, semantic text similarity, "
    "experience, role alignment, education, and your stated preferences. They are NOT hiring probabilities "
    "and do not use protected personal characteristics."
)

_DEGREE_RANKS = [
    ("phd", 4), ("doctorate", 4), ("ph.d", 4),
    ("master", 3), ("m.tech", 3), ("mtech", 3), ("m.sc", 3), ("msc", 3), ("mca", 3), ("mba", 3), ("m.s", 3), ("m.e", 3),
    ("bachelor", 2), ("b.tech", 2), ("btech", 2), ("b.e", 2), ("b.sc", 2), ("bsc", 2), ("bca", 2), ("b.s", 2), ("b.com", 2),
    ("diploma", 1),
]

_STOP_ROLE_WORDS = {"senior", "junior", "sr", "jr", "lead", "staff", "principal", "intern", "i", "ii", "iii", "iv", "at", "and", "the", "for", "of", "-", "/"}


def _degree_level(text: Optional[str]) -> int:
    if not text:
        return 0
    low = text.lower()
    for token, level in _DEGREE_RANKS:
        if re.search(rf"\b{re.escape(token)}\b", low):
            return level
    return 0


def _score_skills(
    candidate_skills_lower: Dict[str, str],
    required_skills: List[str],
    preferred_skills: List[str],
) -> Tuple[float, List[str], List[str], List[str]]:
    matched_req = [s for s in required_skills if s.lower() in candidate_skills_lower]
    missing_req = [s for s in required_skills if s.lower() not in candidate_skills_lower]
    matched_pref = [s for s in preferred_skills if s.lower() in candidate_skills_lower]

    if required_skills:
        req_ratio = len(matched_req) / len(required_skills)
    elif preferred_skills:
        req_ratio = len(matched_pref) / len(preferred_skills)
    else:
        req_ratio = 0.5  # Job did not specify explicit skills; neutral midpoint

    pref_bonus = (len(matched_pref) / len(preferred_skills) * 15.0) if preferred_skills else 0.0
    score = min(100.0, req_ratio * 90.0 + pref_bonus)
    return round(score, 1), matched_req, missing_req, matched_pref


def _score_experience(
    cand_years: Optional[float],
    job_min: Optional[float],
    job_max: Optional[float],
    employment_type: str,
    job_title: str,
) -> Tuple[float, str]:
    title_low = job_title.lower()
    is_intern_or_fresher = (
        employment_type.lower() == "internship"
        or "intern" in title_low
        or "fresher" in title_low
        or "graduate" in title_low
        or "entry" in title_low
    )
    if cand_years is None:
        return 60.0, "Candidate experience years not specified; review role seniority manually."

    if job_min is None and job_max is None:
        if is_intern_or_fresher and cand_years <= 1.5:
            return 95.0, "Entry-level/internship role aligns well with fresher experience."
        return 75.0, "Job does not specify explicit minimum experience years."

    eff_min = job_min if job_min is not None else 0.0
    if cand_years >= eff_min:
        if job_max is not None and cand_years > job_max + 4:
            return 72.0, f"You have {cand_years:g} yrs vs target {eff_min:g}–{job_max:g} yrs (may be over-qualified)."
        return 98.0, f"Your {cand_years:g} yrs meets or exceeds the {eff_min:g}+ yrs requirement."

    gap = eff_min - cand_years
    if gap <= 1.0:
        return 78.0, f"Close match: {cand_years:g} yrs vs {eff_min:g}+ yrs requested (gap of {gap:g} yr)."
    if gap <= 2.0:
        return 52.0, f"Slight stretch: {cand_years:g} yrs vs {eff_min:g}+ yrs requested."
    return max(15.0, round(45.0 - (gap - 2.0) * 10.0, 1)), (
        f"Significant experience gap: {cand_years:g} yrs vs {eff_min:g}+ yrs requested."
    )


def _score_role_alignment(
    target_roles: List[str],
    recent_titles: List[str],
    job_title: str,
) -> float:
    job_tokens = {
        w for w in re.split(r"[^a-z0-9+#]+", job_title.lower())
        if w and len(w) > 1 and w not in _STOP_ROLE_WORDS
    }
    if not job_tokens:
        return 50.0

    reference_phrases = [r for r in (target_roles + recent_titles) if r]
    if not reference_phrases:
        return 55.0

    best = 0.0
    for phrase in reference_phrases:
        ref_tokens = {
            w for w in re.split(r"[^a-z0-9+#]+", phrase.lower())
            if w and len(w) > 1 and w not in _STOP_ROLE_WORDS
        }
        if not ref_tokens:
            continue
        overlap = len(job_tokens & ref_tokens)
        jaccard = overlap / max(1, len(job_tokens | ref_tokens))
        recall = overlap / max(1, min(len(job_tokens), len(ref_tokens)))
        best = max(best, (jaccard * 0.45 + recall * 0.55) * 100.0)
    return round(min(100.0, best), 1)


def _score_education(
    candidate_education: List[Dict[str, Any]],
    job_edu_req: Optional[str],
) -> Tuple[float, str]:
    req_level = _degree_level(job_edu_req)
    cand_level = max(
        (_degree_level(f"{e.get('degree', '')} {e.get('raw_text', '')}") for e in candidate_education),
        default=0,
    )
    if req_level == 0:
        return 85.0, "No strict degree threshold specified in job description."
    if cand_level >= req_level:
        return 100.0, "Education level satisfies the stated requirement."
    if cand_level == 0:
        return 55.0, "Education details not confirmed; verify degree eligibility."
    if req_level - cand_level == 1:
        return 60.0, f"Job lists '{job_edu_req}', one level above highest parsed degree."
    return 35.0, f"Job lists '{job_edu_req}'."


def _score_preferences(
    prefs: Dict[str, Any],
    candidate_location: Optional[str],
    job: Dict[str, Any],
) -> Tuple[float, str]:
    score_parts: List[float] = []
    notes: List[str] = []

    job_loc = (job.get("location") or "").lower()
    job_country = (job.get("country") or "").lower()
    job_workplace = (job.get("workplace_type") or "").lower()
    job_emp = (job.get("employment_type") or "").lower()

    pref_locations = [l.lower().strip() for l in (prefs.get("preferred_locations") or []) if l and l.strip()]
    if not pref_locations and candidate_location:
        pref_locations = [candidate_location.lower().strip()]

    pref_workplaces = [w.lower().strip() for w in (prefs.get("workplace_types") or []) if w]
    pref_emps = [e.lower().strip() for e in (prefs.get("employment_types") or []) if e]

    # Location check
    if job_workplace == "remote" and (not pref_workplaces or "remote" in pref_workplaces):
        score_parts.append(100.0)
        notes.append("Remote role matches flexible location.")
    elif pref_locations:
        loc_hit = any(
            pl in job_loc or pl in job_country or (pl == "bengaluru" and "bangalore" in job_loc) or (pl == "bangalore" and "bengaluru" in job_loc)
            for pl in pref_locations
        )
        if loc_hit:
            score_parts.append(100.0)
            notes.append(f"Location '{job.get('location')}' matches your preferences.")
        elif job_workplace == "remote":
            score_parts.append(85.0)
            notes.append("Remote role open regardless of preferred city.")
        elif prefs.get("open_to_relocation"):
            score_parts.append(60.0)
            notes.append(f"Outside preferred city ({job.get('location')}), marked open to relocation.")
        else:
            score_parts.append(25.0)
            notes.append(f"Location '{job.get('location')}' differs from preferred locations.")
    else:
        score_parts.append(75.0)
        notes.append(f"Job location: {job.get('location') or 'Not specified'}.")

    # Workplace type
    if pref_workplaces:
        score_parts.append(100.0 if job_workplace in pref_workplaces else 40.0)

    # Employment type
    if pref_emps:
        score_parts.append(100.0 if job_emp in pref_emps else 35.0)

    # Salary expectation when both are provided in same currency
    min_sal = prefs.get("min_salary")
    pref_curr = (prefs.get("salary_currency") or "INR").upper()
    job_max_sal = job.get("salary_max")
    job_curr = (job.get("salary_currency") or "").upper()
    if min_sal and job_max_sal and pref_curr == job_curr:
        if job_max_sal >= min_sal:
            score_parts.append(100.0)
            notes.append("Published salary range meets your stated expectation.")
        else:
            score_parts.append(30.0)
            notes.append("Published salary upper bound is below your stated expectation.")

    return round(sum(score_parts) / max(1, len(score_parts)), 1), " ".join(notes)


def build_candidate_document(candidate: Dict[str, Any]) -> str:
    parts = [
        candidate.get("summary") or "",
        "Skills: " + ", ".join(s.get("name", "") for s in (candidate.get("skills") or [])),
    ]
    prefs = candidate.get("career_preferences") or {}
    if prefs.get("target_roles"):
        parts.append("Target roles: " + ", ".join(prefs["target_roles"]))
    for exp in (candidate.get("experience") or []) + (candidate.get("internships") or []):
        parts.append(f"{exp.get('title', '')} {exp.get('description', '')} {' '.join(exp.get('highlights') or [])}")
    for proj in candidate.get("projects") or []:
        parts.append(f"{proj.get('name', '')} {proj.get('description', '')} {' '.join(proj.get('technologies') or [])}")
    for edu in candidate.get("education") or []:
        parts.append(f"{edu.get('degree', '')} {edu.get('field_of_study', '')}")
    return "\n".join(p for p in parts if p.strip())


def compute_matches_for_candidate(
    candidate: Dict[str, Any],
    jobs: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], str]:
    """Score and rank jobs for a single candidate profile using only job-relevant factors."""
    if not jobs:
        return [], "none"

    settings = get_settings()
    weights = settings.normalized_weights

    cand_doc = build_candidate_document(candidate)
    job_docs = [
        f"{j.get('title', '')}\n{j.get('department', '')}\nSkills: {', '.join(j.get('required_skills') or [])}\n{j.get('description', '')[:3000]}"
        for j in jobs
    ]
    cached_embeddings = [j.get("embedding") for j in jobs]
    semantic_scores_01, semantic_method = compute_semantic_similarities(
        cand_doc, job_docs, cached_embeddings if any(cached_embeddings) else None
    )

    cand_skills_lower = {
        s["name"].lower(): s["name"]
        for s in (candidate.get("skills") or [])
        if isinstance(s, dict) and s.get("name")
    }
    prefs = candidate.get("career_preferences") or {}
    target_roles = list(prefs.get("target_roles") or [])
    recent_titles = [
        e.get("title") for e in (candidate.get("experience") or []) + (candidate.get("internships") or [])
        if isinstance(e, dict) and e.get("title")
    ]
    cand_years = candidate.get("experience_years")
    cand_edu = candidate.get("education") or []
    cand_loc = candidate.get("location")

    results: List[Dict[str, Any]] = []
    for job, sem01 in zip(jobs, semantic_scores_01):
        req_skills = list(job.get("required_skills") or [])
        pref_skills = list(job.get("preferred_skills") or [])

        skill_score, matched_req, missing_req, matched_pref = _score_skills(
            cand_skills_lower, req_skills, pref_skills
        )
        semantic_score = round(sem01 * 100.0, 1)
        exp_score, exp_note = _score_experience(
            cand_years,
            job.get("experience_min"),
            job.get("experience_max"),
            job.get("employment_type") or "Full-time",
            job.get("title") or "",
        )
        role_score = _score_role_alignment(target_roles, recent_titles, job.get("title") or "")
        edu_score, edu_note = _score_education(cand_edu, job.get("education_requirement"))
        pref_score, loc_note = _score_preferences(prefs, cand_loc, job)

        total = (
            skill_score * weights["skills"]
            + semantic_score * weights["semantic"]
            + exp_score * weights["experience"]
            + role_score * weights["role"]
            + edu_score * weights["education"]
            + pref_score * weights["preferences"]
        )
        total_score = round(max(0.0, min(100.0, total)), 1)

        reasons: List[str] = []
        if matched_req:
            reasons.append(
                f"Matches {len(matched_req)} of {len(req_skills)} required skills: {', '.join(matched_req[:6])}."
            )
        if matched_pref:
            reasons.append(f"Bonus match on preferred skills: {', '.join(matched_pref[:4])}.")
        if semantic_score >= 60:
            reasons.append(f"Strong semantic similarity ({semantic_score:.0f}/100) between your resume and this description.")
        if role_score >= 65:
            reasons.append(f"Job title '{job.get('title')}' aligns closely with your target/recent roles.")
        if exp_score >= 80:
            reasons.append(exp_note)
        if pref_score >= 80 and loc_note:
            reasons.append(loc_note)
        if not reasons:
            reasons.append("Partial overlap found in profile keywords and role context.")

        concerns: List[str] = []
        if missing_req:
            concerns.append(f"Missing required skills: {', '.join(missing_req[:6])}.")
        if exp_score < 60:
            concerns.append(exp_note)
        if pref_score < 50 and loc_note:
            concerns.append(loc_note)
        if edu_score < 65:
            concerns.append(edu_note)
        if job.get("verification_status") == "stale":
            concerns.append("This listing has not been freshly verified recently—confirm it is still open.")

        suggestions: List[str] = []
        if missing_req:
            suggestions.append(
                f"Prioritize building or clearly evidencing: {', '.join(missing_req[:3])} before applying."
            )
        if semantic_score < 55:
            suggestions.append("Tailor your resume summary and project descriptions to mirror the role's real responsibilities.")
        if not suggestions:
            suggestions.append("Highlight relevant quantified outcomes from your top projects when submitting your application.")

        summary = (
            f"Overall compatibility {total_score:.1f}/100 for {job.get('title')} at {job.get('company')} "
            f"({len(matched_req)}/{len(req_skills) or len(matched_req)} required skills matched)."
        )

        results.append({
            "job_id": job["id"],
            "match_score": total_score,
            "score_breakdown": {
                "skills": skill_score,
                "semantic": semantic_score,
                "experience": exp_score,
                "role": role_score,
                "education": edu_score,
                "preferences": pref_score,
                "weights": {k: round(v, 3) for k, v in weights.items()},
            },
            "matched_skills": matched_req + [s for s in matched_pref if s not in matched_req],
            "missing_skills": missing_req,
            "matched_preferred_skills": matched_pref,
            "explanation": {
                "summary": summary,
                "reasons": reasons,
                "concerns": concerns,
                "suggestions": suggestions,
                "experience_compatibility": exp_note,
                "location_compatibility": loc_note,
                "education_compatibility": edu_note,
                "semantic_method": semantic_method,
                "disclaimer": MATCH_DISCLAIMER,
            },
        })

    results.sort(key=lambda r: r["match_score"], reverse=True)
    return results, semantic_method
