"""Generic career page extractor: JSON-LD schema.org/JobPosting + BeautifulSoup static HTML.

Strictly respects SSRF protections and robots.txt. Never bypasses CAPTCHAs,
logins, paywalls, or anti-bot defenses.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any, List, Optional
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from app.services.scrapers.base import BaseJobAdapter, RawJobPosting, fetch_url_text
from app.utils.text import clean_text, strip_html_to_text

logger = logging.getLogger(__name__)


def _parse_date(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    val = raw.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(val)
    except ValueError:
        try:
            return datetime.strptime(val[:10], "%Y-%m-%d")
        except ValueError:
            return None


def _iter_jsonld_job_postings(obj: Any):
    if isinstance(obj, list):
        for item in obj:
            yield from _iter_jsonld_job_postings(item)
    elif isinstance(obj, dict):
        t = obj.get("@type")
        types = [t] if isinstance(t, str) else (t if isinstance(t, list) else [])
        if any(str(x).lower() == "jobposting" for x in types):
            yield obj
        if "@graph" in obj:
            yield from _iter_jsonld_job_postings(obj["@graph"])


def _extract_location_from_ld(ld: dict) -> tuple[str, Optional[str]]:
    if str(ld.get("jobLocationType") or "").upper() == "TELECOMMUTE":
        return "Remote", None
    loc = ld.get("jobLocation")
    if isinstance(loc, list) and loc:
        loc = loc[0]
    if isinstance(loc, dict):
        addr = loc.get("address") or {}
        if isinstance(addr, dict):
            parts = [addr.get("addressLocality"), addr.get("addressRegion"), addr.get("addressCountry")]
            joined = ", ".join(str(p).strip() for p in parts if p)
            return joined or "Not specified", addr.get("addressCountry")
        if isinstance(addr, str):
            return addr.strip(), None
    return "Not specified", None


def _extract_salary_from_ld(ld: dict) -> tuple[Optional[str], Optional[float], Optional[float], Optional[str]]:
    bs = ld.get("baseSalary")
    if not isinstance(bs, dict):
        return None, None, None, None
    curr = bs.get("currency")
    val = bs.get("value")
    if isinstance(val, dict):
        lo = val.get("minValue")
        hi = val.get("maxValue")
        single = val.get("value")
        unit = val.get("unitText") or ""
        if lo is not None or hi is not None:
            s = f"{curr or ''} {lo or ''} - {hi or ''} {unit}".strip()
            return s, (float(lo) if isinstance(lo, (int, float)) else None), (float(hi) if isinstance(hi, (int, float)) else None), curr
        if single is not None:
            return f"{curr or ''} {single} {unit}".strip(), float(single) if isinstance(single, (int, float)) else None, None, curr
    return None, None, None, curr


def extract_job_postings_from_html(html: str, page_url: str, *, max_jobs: int = 50) -> List[RawJobPosting]:
    """Extract JobPosting JSON-LD records, or discover cleanly structured job links when permitted."""
    soup = BeautifulSoup(html, "lxml")
    parsed_origin = urlparse(page_url)
    fallback_company = (parsed_origin.netloc.replace("www.", "").split(".")[0] or "Employer").title()
    results: List[RawJobPosting] = []

    # 1. Check JSON-LD schema.org/JobPosting scripts
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = script.string or script.get_text() or ""
        if not raw.strip():
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue

        for ld in _iter_jsonld_job_postings(data):
            title = clean_text(ld.get("title") or "")
            if not title:
                continue
            hiring_org = ld.get("hiringOrganization") or {}
            company = (
                clean_text(hiring_org.get("name") or "")
                if isinstance(hiring_org, dict)
                else fallback_company
            ) or fallback_company
            logo = hiring_org.get("logo") if isinstance(hiring_org, dict) else None
            if isinstance(logo, dict):
                logo = logo.get("url")
            description = strip_html_to_text(ld.get("description") or "") or f"{title} at {company}."
            url = urljoin(page_url, str(ld.get("url") or page_url))
            location, country = _extract_location_from_ld(ld)
            sal_str, sal_min, sal_max, sal_curr = _extract_salary_from_ld(ld)
            emp_type = ld.get("employmentType")
            if isinstance(emp_type, list):
                emp_type = emp_type[0] if emp_type else None
            workplace = "Remote" if str(ld.get("jobLocationType") or "").upper() == "TELECOMMUTE" else None

            results.append(
                RawJobPosting(
                    external_id=str(ld.get("identifier", {}).get("value") if isinstance(ld.get("identifier"), dict) else (ld.get("identifier") or url)),
                    title=title,
                    company=company,
                    description=description,
                    source_platform="jsonld_career_page",
                    source_url=url,
                    apply_url=url,
                    location=location,
                    country=country,
                    salary=sal_str,
                    salary_min=sal_min,
                    salary_max=sal_max,
                    salary_currency=sal_curr,
                    employment_type=str(emp_type) if emp_type else None,
                    workplace_type=workplace,
                    published_at=_parse_date(ld.get("datePosted")),
                    application_deadline=_parse_date(ld.get("validThrough")),
                    company_logo_url=logo if isinstance(logo, str) else None,
                )
            )
            if len(results) >= max_jobs:
                return results

    # 2. Fallback: look for semantic ATS embed links (Greenhouse / Lever / Ashby URLs) we can flag for discovery
    if not results:
        logger.debug("No JSON-LD JobPosting blocks found on %s", page_url)

    return results


def discover_ats_links_in_html(html: str, page_url: str) -> List[tuple[str, str]]:
    """Detect official Greenhouse/Lever/Ashby links embedded on an employer career page."""
    soup = BeautifulSoup(html, "lxml")
    found: List[tuple[str, str]] = []
    seen = set()
    for a in soup.find_all("a", href=True):
        href = urljoin(page_url, a["href"])
        parsed = urlparse(href)
        host = (parsed.hostname or "").lower()
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            continue
        if host in ("boards.greenhouse.io", "job-boards.greenhouse.io"):
            key = ("greenhouse", parts[0])
        elif host == "jobs.lever.co":
            key = ("lever", parts[0])
        elif host == "jobs.eu.lever.co":
            key = ("lever_eu", parts[0])
        elif host == "jobs.ashbyhq.com":
            key = ("ashby", parts[0])
        else:
            continue
        if key not in seen:
            seen.add(key)
            found.append(key)
    return found


class CareerPageAdapter(BaseJobAdapter):
    platform = "jsonld_career_page"

    def __init__(self, url: str) -> None:
        self.url = url.strip()

    async def fetch_jobs(self, *, max_jobs: int = 50) -> List[RawJobPosting]:
        html = await fetch_url_text(self.url, check_robots=True)
        # Detect CAPTCHA / bot gate honestly without attempting to bypass
        low = html.lower()
        if any(marker in low for marker in ("cf-challenge", "verify you are human", "g-recaptcha", "hcaptcha")):
            raise PermissionError(
                f"Page '{self.url}' is gated by bot protection / CAPTCHA. Skipping without bypass."
            )
        return extract_job_postings_from_html(html, self.url, max_jobs=max_jobs)
