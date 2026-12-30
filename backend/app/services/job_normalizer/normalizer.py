"""Job normalization, skill requirement separation, experience/salary parsing, and deduplication."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.services.scrapers.base import RawJobPosting
from app.utils.skills_taxonomy import extract_skill_names
from app.utils.text import clean_text, normalize_company_name, normalize_title

_EXP_RANGE_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(?:[-–—]|to)\s*(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b",
    re.IGNORECASE,
)
_EXP_MIN_RE = re.compile(
    r"\b(?:at\s+least\s+|minimum\s+(?:of\s+)?|min\.?\s*)?(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|relevant|professional|hands[- ]on|industry|software)",
    re.IGNORECASE,
)
_SALARY_RE = re.compile(
    r"(?:(INR|USD|EUR|GBP|CAD|AUD|SGD|₹|\$|€|£)\s*)?(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(k|lpa|lakhs?|cr|m)?\s*(?:[-–—]|to)\s*(?:(INR|USD|EUR|GBP|CAD|AUD|SGD|₹|\$|€|£)\s*)?(\d{1,3}(?:,\d{3})*(?:\.\d+)?|\d+(?:\.\d+)?)\s*(k|lpa|lakhs?|cr|m)?",
    re.IGNORECASE,
)
_PREF_SECTION_RE = re.compile(
    r"(?:preferred|nice\s+to\s+have|bonus|plus|good\s+to\s+have|desirable|optional)[^\n:]*:?(.*)",
    re.IGNORECASE | re.DOTALL,
)
_REQ_SECTION_RE = re.compile(
    r"(?:requirements?|qualifications?|what\s+we(?:'re|\s+are)\s+looking\s+for|must\s+have|you\s+have|skills\s+required)[^\n:]*:?(.*)",
    re.IGNORECASE | re.DOTALL,
)
_RESP_SECTION_RE = re.compile(
    r"(?:responsibilities|what\s+you(?:'ll|\s+will)\s+do|in\s+this\s+role|day\s+to\s+day)[^\n:]*:?(.*?)(?=\n(?:requirements?|qualifications?|preferred|benefits|about\s+us|compensation)\b|$)",
    re.IGNORECASE | re.DOTALL,
)

_EDU_RE = re.compile(
    r"\b(b\.?\s*tech|b\.?\s*e\.?|bachelor(?:'s)?|m\.?\s*tech|master(?:'s)?|ph\.?\s*d\.?|bs/ms|b\.?s\.?|m\.?s\.?|computer science degree)\b",
    re.IGNORECASE,
)

_CURRENCY_MAP = {"₹": "INR", "$": "USD", "€": "EUR", "£": "GBP"}
_COUNTRIES = {
    "india": "India", "bengaluru": "India", "bangalore": "India", "hyderabad": "India",
    "pune": "India", "mumbai": "India", "delhi": "India", "noida": "India", "gurugram": "India",
    "gurgaon": "India", "chennai": "India", "kolkata": "India", "united states": "United States",
    "usa": "United States", "san francisco": "United States", "new york": "United States",
    "seattle": "United States", "austin": "United States", "united kingdom": "United Kingdom",
    "london": "United Kingdom", "germany": "Germany", "berlin": "Germany", "singapore": "Singapore",
    "canada": "Canada", "toronto": "Canada", "ireland": "Ireland", "dublin": "Ireland",
    "netherlands": "Netherlands", "amsterdam": "Netherlands", "australia": "Australia",
}


def compute_dedup_hash(company: str, title: str, location: str, apply_url: str) -> str:
    """Stable deduplication fingerprint based on normalized company, title, and location/domain."""
    norm_c = normalize_company_name(company)
    norm_t = normalize_title(title)
    norm_l = re.sub(r"[^a-z0-9]+", " ", (location or "").lower()).strip()
    # Prefer company+title+location when location is informative; otherwise include apply_url
    key = f"{norm_c}|{norm_t}|{norm_l}" if norm_l and norm_l != "not specified" else f"{norm_c}|{norm_t}|{apply_url.split('?')[0].lower()}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def parse_experience_bounds(text: str, title: str) -> Tuple[Optional[float], Optional[float]]:
    low_title = title.lower()
    if any(k in low_title for k in ("intern", "internship", "fresher", "new grad", "graduate engineer")):
        return 0.0, 1.0

    m = _EXP_RANGE_RE.search(text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        if 0 <= lo <= hi <= 30:
            return lo, hi

    m2 = _EXP_MIN_RE.search(text)
    if m2:
        lo = float(m2.group(1))
        if 0 <= lo <= 25:
            return lo, None
    return None, None


def _scale_salary(val: float, suffix: Optional[str]) -> float:
    if not suffix:
        return val
    s = suffix.lower()
    if s == "k":
        return val * 1_000
    if s in ("lpa", "lakh", "lakhs"):
        return val * 100_000
    if s == "cr":
        return val * 10_000_000
    if s == "m":
        return val * 1_000_000
    return val


def parse_salary_from_text(text: str) -> Tuple[Optional[str], Optional[float], Optional[float], Optional[str]]:
    for m in _SALARY_RE.finditer(text):
        c1, n1, s1, c2, n2, s2 = m.groups()
        curr_raw = (c1 or c2 or "").upper()
        if not curr_raw and not (s1 or s2):
            continue
        if (s1 or s2 or "").lower() not in ("k", "lpa", "lakh", "lakhs", "cr", "m") and not curr_raw:
            continue
        try:
            v1 = _scale_salary(float(n1.replace(",", "")), s1 or s2)
            v2 = _scale_salary(float(n2.replace(",", "")), s2 or s1)
        except ValueError:
            continue
        if v1 <= 0 or v2 < v1 or v2 > 50_000_000:
            continue
        curr = _CURRENCY_MAP.get(curr_raw, curr_raw or ("INR" if (s1 or s2 or "").lower() in ("lpa", "lakh", "lakhs", "cr") else None))
        return m.group(0).strip(), v1, v2, curr
    return None, None, None, None


def normalize_employment_type(raw: Optional[str], title: str) -> str:
    combined = f"{raw or ''} {title}".lower()
    if "intern" in combined:
        return "Internship"
    if "part-time" in combined or "part time" in combined:
        return "Part-time"
    if "contract" in combined or "freelance" in combined:
        return "Contract"
    return "Full-time"


def normalize_workplace_type(raw: Optional[str], location: str, description: str) -> str:
    val = (raw or "").lower()
    loc_low = (location or "").lower()
    if "remote" in val or "telecommute" in val or "remote" in loc_low:
        return "Remote"
    if "hybrid" in val or "hybrid" in loc_low:
        return "Hybrid"
    if "on-site" in val or "onsite" in val:
        return "On-site"
    desc_head = description[:600].lower()
    if "hybrid" in desc_head:
        return "Hybrid"
    if "fully remote" in desc_head or "100% remote" in desc_head:
        return "Remote"
    return "On-site"


def infer_country(location: str, explicit_country: Optional[str]) -> Optional[str]:
    if explicit_country:
        return clean_text(explicit_country)[:128]
    low = (location or "").lower()
    for token, country in _COUNTRIES.items():
        if token in low:
            return country
    return None


def _extract_bullets(block: str, limit: int = 8) -> List[str]:
    lines = []
    for raw in block.splitlines():
        cleaned = re.sub(r"^[•\-\*\u2022\u25cf]\s*", "", raw).strip()
        if 15 <= len(cleaned) <= 260:
            lines.append(cleaned)
        if len(lines) >= limit:
            break
    return lines


def split_required_and_preferred_skills(description: str) -> Tuple[List[str], List[str]]:
    pref_match = _PREF_SECTION_RE.search(description)
    pref_text = pref_match.group(1)[:1800] if pref_match else ""
    main_text = description[: pref_match.start()] if pref_match else description

    req_skills = extract_skill_names(main_text)
    pref_skills_all = extract_skill_names(pref_text) if pref_text else []
    req_lower = {s.lower() for s in req_skills}
    pref_skills = [s for s in pref_skills_all if s.lower() not in req_lower]
    return req_skills, pref_skills


def normalize_job_posting(raw: RawJobPosting) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    title = clean_text(raw.title)[:255]
    company = clean_text(raw.company)[:255]
    description = clean_text(raw.description)
    location = clean_text(raw.location or "Not specified")[:255]

    exp_min, exp_max = raw.experience_min, raw.experience_max
    if exp_min is None and exp_max is None:
        exp_min, exp_max = parse_experience_bounds(description, title)

    sal_str, sal_min, sal_max, sal_curr = raw.salary, raw.salary_min, raw.salary_max, raw.salary_currency
    if not sal_str:
        sal_str, sal_min, sal_max, sal_curr = parse_salary_from_text(description)

    req_skills, pref_skills = split_required_and_preferred_skills(description)

    resp_match = _RESP_SECTION_RE.search(description)
    responsibilities = _extract_bullets(resp_match.group(1), limit=8) if resp_match else []

    req_match = _REQ_SECTION_RE.search(description)
    req_quals = _extract_bullets(req_match.group(1), limit=8) if req_match else []

    edu_match = _EDU_RE.search(description)
    education_req = edu_match.group(0) if edu_match else None

    employment_type = normalize_employment_type(raw.employment_type, title)
    workplace_type = normalize_workplace_type(raw.workplace_type, location, description)
    country = infer_country(location, raw.country)

    dedup_hash = compute_dedup_hash(company, title, location, raw.apply_url)

    status = "active"
    verification_status = "verified"
    if raw.application_deadline:
        deadline = raw.application_deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if deadline < now:
            status = "expired"

    published_at = raw.published_at
    if published_at and published_at.tzinfo is None:
        published_at = published_at.replace(tzinfo=timezone.utc)

    return {
        "external_id": raw.external_id,
        "dedup_hash": dedup_hash,
        "title": title,
        "company": company,
        "company_logo_url": raw.company_logo_url,
        "description": description,
        "responsibilities": responsibilities,
        "required_qualifications": req_quals,
        "location": location,
        "country": country,
        "salary": sal_str,
        "salary_min": sal_min,
        "salary_max": sal_max,
        "salary_currency": sal_curr,
        "experience_min": exp_min,
        "experience_max": exp_max,
        "employment_type": employment_type,
        "workplace_type": workplace_type,
        "education_requirement": education_req,
        "department": clean_text(raw.department)[:255] if raw.department else None,
        "source_platform": raw.source_platform,
        "source_url": raw.source_url[:1024],
        "apply_url": raw.apply_url[:1024],
        "published_at": published_at,
        "application_deadline": raw.application_deadline,
        "retrieved_at": now,
        "last_verified_at": now,
        "verification_status": verification_status,
        "status": status,
        "required_skills": req_skills,
        "preferred_skills": pref_skills,
    }
