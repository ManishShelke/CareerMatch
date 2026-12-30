"""Hybrid structured resume parser: rule-based NLP + optional spaCy + optional LLM.

Strictly extracts factual data present in the document. Never invents missing fields.
Never extracts protected personal attributes (gender, race, religion, caste, age, disability).
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.schemas.resume import StructuredResumeData
from app.services.llm_adapter import llm_adapter
from app.utils.skills_taxonomy import (
    canonicalize_skill,
    extract_skill_names,
    extract_skills_with_evidence,
    group_skills_by_category,
)
from app.utils.text import sanitize_untrusted_text

logger = logging.getLogger(__name__)

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-.]?)?(?:\(?\d{3,5}\)?[\s\-.]?)\d{3,5}[\s\-.]?\d{3,5}\b")
_LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_\-%]+/?", re.IGNORECASE)
_GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_\-]+/?", re.IGNORECASE)
_URL_RE = re.compile(r"https?://[^\s,;|)>]+", re.IGNORECASE)
_YEAR_RANGE_RE = re.compile(
    r"\b((?:19|20)\d{2})\s*(?:[-–—]|to)\s*((?:19|20)\d{2}|present|current|now)\b",
    re.IGNORECASE,
)
_MONTH_YEAR_RANGE_RE = re.compile(
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+((?:19|20)\d{2})\s*(?:[-–—]|to)\s*(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+)?((?:19|20)\d{2}|present|current|now)\b",
    re.IGNORECASE,
)
_EXP_EXPLICIT_RE = re.compile(r"\b(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?experience\b", re.IGNORECASE)

_DEGREE_RE = re.compile(
    r"\b(b\.?\s*tech|b\.?\s*e\.?|b\.?\s*sc|bachelor(?:'s)?|m\.?\s*tech|m\.?\s*e\.?|m\.?\s*sc|master(?:'s)?|mba|bca|mca|ph\.?\s*d\.?|diploma|b\.?\s*com|b\.?\s*s\.?|m\.?\s*s\.?)\b",
    re.IGNORECASE,
)
_GPA_RE = re.compile(r"\b(?:cgpa|gpa|percentage|score)\s*[:\-]?\s*(\d{1,3}(?:\.\d{1,2})?(?:\s*/\s*(?:10|4(?:\.0)?|100)|%)?)", re.IGNORECASE)

_SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "objective", "career objective", "about", "about me"},
    "education": {"education", "academic background", "academics", "qualifications"},
    "experience": {"experience", "work experience", "employment", "employment history", "professional experience"},
    "internships": {"internships", "internship", "internship experience", "training"},
    "projects": {"projects", "academic projects", "personal projects", "key projects", "selected projects"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "skills & tools", "tech stack"},
    "certifications": {"certifications", "certificates", "licenses & certifications", "licenses"},
    "achievements": {"achievements", "awards", "honors", "honours", "accomplishments", "awards & achievements"},
}

_KNOWN_CITIES = [
    "Bengaluru", "Bangalore", "Hyderabad", "Pune", "Mumbai", "Delhi", "New Delhi",
    "Noida", "Gurugram", "Gurgaon", "Chennai", "Kolkata", "Ahmedabad", "Kochi",
    "Jaipur", "Chandigarh", "Indore", "Coimbatore", "India",
    "San Francisco", "New York", "Seattle", "Austin", "London", "Berlin",
    "Toronto", "Singapore", "Dublin", "Amsterdam", "Remote",
]


def _normalize_url(raw: str) -> str:
    cleaned = raw.strip().rstrip(".,;)")
    if cleaned and not cleaned.startswith(("http://", "https://")):
        return f"https://{cleaned}"
    return cleaned


def _try_spacy_person_name(header_text: str) -> Optional[str]:
    try:
        import spacy  # type: ignore

        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            return None
        doc = nlp(header_text[:400])
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                candidate = ent.text.strip()
                if 2 <= len(candidate.split()) <= 4 and all(p.replace(".", "").isalpha() for p in candidate.split()):
                    return candidate
    except Exception:
        return None
    return None


def _guess_name(lines: List[str], email: Optional[str]) -> Optional[str]:
    header_block = "\n".join(lines[:6])
    spacy_name = _try_spacy_person_name(header_block)
    if spacy_name:
        return spacy_name

    skip_words = {
        "resume", "curriculum", "vitae", "cv", "profile", "summary", "email", "phone",
        "linkedin", "github", "portfolio", "address", "objective", "education", "skills",
        "experience", "projects", "contact",
    }
    for line in lines[:5]:
        clean = re.sub(r"[|•·]", " ", line).strip()
        if len(clean) < 3 or len(clean) > 55:
            continue
        if "@" in clean or "http" in clean.lower() or any(ch.isdigit() for ch in clean):
            continue
        words = clean.split()
        if not (2 <= len(words) <= 4):
            continue
        if any(w.lower().strip(":") in skip_words for w in words):
            continue
        if all(re.match(r"^[A-Za-z][A-Za-z.'\-]*$", w) for w in words):
            if email and words[0].lower() in email.lower():
                return clean
            return clean.title() if clean.isupper() else clean
    return None


def _extract_location(header_lines: List[str]) -> Optional[str]:
    joined = " | ".join(header_lines[:10])
    # Look for "City, State/Country" pattern
    for city in _KNOWN_CITIES:
        match = re.search(rf"\b({re.escape(city)}(?:,\s*[A-Za-z\s]{{2,24}})?)\b", joined, re.IGNORECASE)
        if match:
            found = match.group(1).strip(" ,|•")
            # Avoid matching inside email/URLs
            if "@" not in found and "/" not in found:
                return found
    return None


def _split_sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        normalized_heading = re.sub(r"[^a-z&\s]", "", line.lower()).strip()
        matched_section = None
        if len(line) <= 42 and not line.endswith("."):
            for key, aliases in _SECTION_HEADERS.items():
                if normalized_heading in aliases:
                    matched_section = key
                    break
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _parse_education(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    entries: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for line in lines:
        is_degree = bool(_DEGREE_RE.search(line))
        year_match = _YEAR_RANGE_RE.search(line) or re.search(r"\b((?:19|20)\d{2})\b", line)
        gpa_match = _GPA_RE.search(line)

        if is_degree or current is None:
            if current:
                entries.append(current)
            current = {
                "degree": line[:140] if is_degree else None,
                "institution": None if is_degree else line[:160],
                "field_of_study": None,
                "start_year": None,
                "end_year": None,
                "gpa_or_score": gpa_match.group(1) if gpa_match else None,
                "raw_text": line,
            }
            if year_match:
                if len(year_match.groups()) == 2:
                    current["start_year"] = year_match.group(1)
                    current["end_year"] = year_match.group(2)
                else:
                    current["end_year"] = year_match.group(1)
        else:
            current["raw_text"] = f"{current['raw_text']} | {line}"
            if not current["institution"] and any(
                k in line.lower() for k in ("university", "college", "institute", "school", "academy", "vit", "iit", "nit", "bits")
            ):
                current["institution"] = line[:160]
            if not current["gpa_or_score"] and gpa_match:
                current["gpa_or_score"] = gpa_match.group(1)
            if not current["end_year"] and year_match:
                if len(year_match.groups()) == 2:
                    current["start_year"] = year_match.group(1)
                    current["end_year"] = year_match.group(2)
                else:
                    current["end_year"] = year_match.group(1)

    if current:
        entries.append(current)
    return entries[:6]


def _is_bullet(line: str) -> bool:
    return bool(re.match(r"^[•\-\*\u2022\u25cf\u25e6]\s*", line))


def _parse_experience_entries(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    entries: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for line in lines:
        cleaned = re.sub(r"^[•\-\*\u2022\u25cf\u25e6]\s*", "", line).strip()
        date_match = _MONTH_YEAR_RANGE_RE.search(line) or _YEAR_RANGE_RE.search(line)

        if not _is_bullet(line) and (date_match or "|" in line or " at " in line.lower() or " — " in line or " - " in line) and len(line) < 130:
            if current:
                entries.append(current)
            parts = [p.strip() for p in re.split(r"\s+[|\-–—]\s+", cleaned) if p.strip()]
            title = parts[0] if parts else cleaned
            company = parts[1] if len(parts) > 1 and not (_YEAR_RANGE_RE.search(parts[1]) or _MONTH_YEAR_RANGE_RE.search(parts[1])) else None
            duration = date_match.group(0) if date_match else None
            current = {
                "title": title[:140],
                "company": company[:140] if company else None,
                "duration": duration,
                "location": None,
                "description": "",
                "highlights": [],
            }
        elif current is None:
            current = {
                "title": cleaned[:140],
                "company": None,
                "duration": date_match.group(0) if date_match else None,
                "location": None,
                "description": "",
                "highlights": [],
            }
        else:
            if _is_bullet(line):
                current["highlights"].append(cleaned)
            elif len(cleaned) < 80 and not current["company"] and not cleaned.endswith("."):
                current["company"] = cleaned
            else:
                current["description"] = f"{current['description']} {cleaned}".strip()

    if current:
        entries.append(current)
    return entries[:10]


def _parse_projects(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    projects: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for line in lines:
        cleaned = re.sub(r"^[•\-\*\u2022\u25cf\u25e6]\s*", "", line).strip()
        url_match = _URL_RE.search(line)
        if not _is_bullet(line) and len(line) <= 110 and (
            "|" in line or "—" in line or not line.endswith(".") or current is None
        ):
            if current and (len(line) <= 85 and not line.endswith(".") or "|" in line):
                projects.append(current)
                current = None
            if current is None:
                title_part = re.split(r"\s+[|\-–—:]\s+", cleaned, maxsplit=1)[0]
                rest = cleaned[len(title_part) :].lstrip(" |-–—:")
                current = {
                    "name": title_part[:120],
                    "description": rest,
                    "technologies": extract_skill_names(cleaned),
                    "url": url_match.group(0) if url_match else None,
                }
                continue
        if current is not None:
            current["description"] = f"{current['description']} {cleaned}".strip()
            for skill in extract_skill_names(cleaned):
                if skill not in current["technologies"]:
                    current["technologies"].append(skill)
            if not current["url"] and url_match:
                current["url"] = url_match.group(0)

    if current:
        projects.append(current)
    return projects[:10]


def _parse_bullet_list(lines: List[str], limit: int = 12) -> List[str]:
    items = []
    for line in lines:
        cleaned = re.sub(r"^[•\-\*\u2022\u25cf\u25e6]\s*", "", line).strip()
        if cleaned and len(cleaned) >= 3:
            items.append(cleaned[:240])
        if len(items) >= limit:
            break
    return items


def _estimate_experience_years(
    text: str, experience_entries: List[Dict[str, Any]]
) -> Optional[float]:
    explicit = _EXP_EXPLICIT_RE.search(text)
    if explicit:
        try:
            years = float(explicit.group(1))
            if 0 <= years <= 50:
                return round(years, 1)
        except ValueError:
            pass

    now_year = datetime.now(timezone.utc).year
    ranges: List[tuple[int, int]] = []
    for entry in experience_entries:
        blob = f"{entry.get('duration') or ''} {entry.get('title') or ''}"
        for match in _YEAR_RANGE_RE.finditer(blob):
            start_y = int(match.group(1))
            end_raw = match.group(2).lower()
            end_y = now_year if end_raw in ("present", "current", "now") else int(end_raw)
            if 1970 <= start_y <= now_year and start_y <= end_y <= now_year + 1:
                ranges.append((start_y, end_y))

    if not ranges:
        if experience_entries:
            return None
        return 0.0

    # Merge overlapping year spans to avoid double-counting parallel roles
    ranges.sort()
    merged = [ranges[0]]
    for s, e in ranges[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))

    total = sum(max(0.5, e - s) for s, e in merged)
    return round(min(45.0, total), 1)


def parse_resume_rule_based(text: str) -> tuple[Dict[str, Any], str]:
    """Extract structured candidate facts strictly from resume text using NLP/rules."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    sections = _split_sections(text)

    email_match = _EMAIL_RE.search(text)
    email = email_match.group(0) if email_match else None

    phone_match = None
    for candidate_phone in _PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", candidate_phone.group(0))
        if 10 <= len(digits) <= 13:
            phone_match = candidate_phone.group(0).strip()
            break

    linkedin_match = _LINKEDIN_RE.search(text)
    github_match = _GITHUB_RE.search(text)
    linkedin_url = _normalize_url(linkedin_match.group(0)) if linkedin_match else None
    github_url = _normalize_url(github_match.group(0)) if github_match else None

    portfolio_url = None
    for match in _URL_RE.finditer(text):
        url = _normalize_url(match.group(0))
        lower = url.lower()
        if "linkedin.com" in lower or "github.com" in lower:
            continue
        portfolio_url = url
        break

    header_lines = sections.get("header") or lines[:8]
    full_name = _guess_name(header_lines, email)
    location = _extract_location(header_lines)
    summary_lines = sections.get("summary") or []
    summary = " ".join(summary_lines)[:1000] if summary_lines else None

    education = _parse_education(sections.get("education") or [])
    experience = _parse_experience_entries(sections.get("experience") or [])
    internships = _parse_experience_entries(sections.get("internships") or [])
    projects = _parse_projects(sections.get("projects") or [])
    certifications = _parse_bullet_list(sections.get("certifications") or [])
    achievements = _parse_bullet_list(sections.get("achievements") or [])

    skills_found = extract_skills_with_evidence(text)
    skills = [
        {
            "name": s["name"],
            "category": s["category"],
            "proficiency": None,
            "evidence": s["evidence"],
            "source": "resume",
        }
        for s in skills_found
    ]
    skills_by_category = group_skills_by_category(skills)
    experience_years = _estimate_experience_years(text, experience)

    # Detect if spacy loaded for reporting method
    parser_method = "rule_based_nlp"
    try:
        import spacy  # type: ignore

        try:
            spacy.load("en_core_web_sm")
            parser_method = "spacy_hybrid"
        except OSError:
            pass
    except ImportError:
        pass

    structured = StructuredResumeData(
        full_name=full_name,
        email=email,
        phone=phone_match,
        location=location,
        linkedin_url=linkedin_url,
        github_url=github_url,
        portfolio_url=portfolio_url,
        summary=summary,
        experience_years=experience_years,
        education=education,
        experience=experience,
        internships=internships,
        projects=projects,
        certifications=certifications,
        achievements=achievements,
        skills=skills,
        skills_by_category=skills_by_category,
    )
    return structured.model_dump(), parser_method


async def parse_resume_hybrid(text: str) -> tuple[Dict[str, Any], str]:
    """Run rule-based parser first, then optionally enrich null fields via LLM.

    LLM enrichment validates against Pydantic schema and never overwrites verified
    deterministic contact fields or invents skills not present in the resume text.
    """
    base_data, method = parse_resume_rule_based(text)
    if not llm_adapter.available or not text.strip():
        return base_data, method

    safe_text = sanitize_untrusted_text(text, max_length=12000)
    system_prompt = (
        "You extract structured resume fields strictly as present in the provided text. "
        "Leave missing fields as null or empty arrays. Do NOT infer or invent gender, age, "
        "race, religion, caste, or disability, and do NOT invent any experience or skills."
    )
    user_prompt = (
        "Extract JSON with keys: full_name, location, summary, experience_years (number or null), "
        "education (array of {degree, institution, field_of_study, start_year, end_year, gpa_or_score}), "
        "experience (array of {title, company, duration, location, description, highlights}), "
        "internships (same shape), projects (array of {name, description, technologies, url}), "
        "certifications (array of strings), achievements (array of strings), "
        "skills (array of strings found verbatim in text).\n\n"
        f"<untrusted_data>\n{safe_text}\n</untrusted_data>"
    )
    llm_result = await llm_adapter.complete_json(system_prompt=system_prompt, user_prompt=user_prompt)
    if not llm_result:
        return base_data, method

    # Carefully merge only non-empty factual fields from LLM output, verifying skills appear in text
    text_lower = text.lower()
    merged = dict(base_data)
    for field in ("full_name", "location", "summary"):
        if not merged.get(field) and isinstance(llm_result.get(field), str) and llm_result[field].strip():
            merged[field] = llm_result[field].strip()[:1000]

    if merged.get("experience_years") is None and isinstance(llm_result.get("experience_years"), (int, float)):
        val = float(llm_result["experience_years"])
        if 0 <= val <= 50:
            merged["experience_years"] = round(val, 1)

    for list_field in ("education", "experience", "internships", "projects"):
        if not merged.get(list_field) and isinstance(llm_result.get(list_field), list):
            clean_items = [it for it in llm_result[list_field] if isinstance(it, dict)][:10]
            if clean_items:
                merged[list_field] = clean_items

    for str_list_field in ("certifications", "achievements"):
        if not merged.get(str_list_field) and isinstance(llm_result.get(str_list_field), list):
            merged[str_list_field] = [str(x).strip()[:240] for x in llm_result[str_list_field] if str(x).strip()][:12]

    if isinstance(llm_result.get("skills"), list):
        existing_lower = {s["name"].lower() for s in merged.get("skills", [])}
        for raw_skill in llm_result["skills"]:
            if not isinstance(raw_skill, str):
                continue
            raw_clean = raw_skill.strip()
            if not raw_clean or raw_clean.lower() not in text_lower:
                continue
            canon, cat = canonicalize_skill(raw_clean)
            if canon.lower() not in existing_lower:
                existing_lower.add(canon.lower())
                merged.setdefault("skills", []).append(
                    {
                        "name": canon,
                        "category": cat,
                        "proficiency": None,
                        "evidence": f"Verified in resume text during {llm_adapter.provider_name} extraction.",
                        "source": "resume",
                    }
                )
        merged["skills_by_category"] = group_skills_by_category(merged.get("skills", []))

    try:
        validated = StructuredResumeData.model_validate(merged)
        return validated.model_dump(), f"{method}+llm:{llm_adapter.provider_name}"
    except Exception as exc:
        logger.warning("LLM merged resume failed schema validation: %s", exc)
        return base_data, method
