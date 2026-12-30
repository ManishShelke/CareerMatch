"""Official Ashby Public Job Posting API adapter.

Endpoint: GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation=true
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional, Tuple

from app.services.scrapers.base import BaseJobAdapter, RawJobPosting, fetch_url_json
from app.utils.text import clean_text, strip_html_to_text

_BOARD_RE = re.compile(r"^[a-zA-Z0-9_\-.]+$")


def _parse_iso(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _extract_compensation(comp: Optional[dict]) -> Tuple[Optional[str], Optional[float], Optional[float], Optional[str]]:
    if not isinstance(comp, dict):
        return None, None, None, None
    summary = comp.get("scrapeableCompensationSalarySummary") or comp.get("compensationTierSummary")
    sal_min = None
    sal_max = None
    curr = None
    for tier in comp.get("compensationTiers") or []:
        if not isinstance(tier, dict):
            continue
        for c in tier.get("components") or []:
            if not isinstance(c, dict):
                continue
            if str(c.get("compensationType") or "").lower() == "salary":
                sal_min = c.get("minValue")
                sal_max = c.get("maxValue")
                curr = c.get("currencyCode")
                break
        if sal_min is not None or sal_max is not None:
            break
    return (
        clean_text(summary) if summary else None,
        float(sal_min) if isinstance(sal_min, (int, float)) else None,
        float(sal_max) if isinstance(sal_max, (int, float)) else None,
        curr,
    )


class AshbyAdapter(BaseJobAdapter):
    platform = "ashby"

    def __init__(self, board_name: str, company_name: Optional[str] = None) -> None:
        cleaned = board_name.strip()
        if not _BOARD_RE.match(cleaned):
            raise ValueError(f"Invalid Ashby job board name '{board_name}'.")
        self.board_name = cleaned
        self.company_name = company_name or cleaned.replace("-", " ").replace("_", " ").title()

    async def fetch_jobs(self, *, max_jobs: int = 50) -> List[RawJobPosting]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{self.board_name}"
        payload = await fetch_url_json(url, params={"includeCompensation": "true"})
        if not isinstance(payload, dict):
            raise ValueError("Unexpected Ashby API response format.")
        return self.parse_payload(payload, max_jobs=max_jobs)

    def parse_payload(self, payload: dict, *, max_jobs: int = 50) -> List[RawJobPosting]:
        raw_jobs = payload.get("jobs") or []
        results: List[RawJobPosting] = []
        for item in raw_jobs[:max_jobs]:
            if not isinstance(item, dict):
                continue
            if item.get("isListed") is False:
                continue
            title = clean_text(item.get("title") or "")
            job_url = (item.get("jobUrl") or item.get("applyUrl") or "").strip()
            apply_url = (item.get("applyUrl") or job_url).strip()
            if not title or not job_url:
                continue

            desc = clean_text(item.get("descriptionPlain") or "") or strip_html_to_text(item.get("descriptionHtml") or "")
            if not desc:
                desc = f"{title} at {self.company_name}."

            location = clean_text(item.get("location") or "")
            country = None
            addr = item.get("address") or {}
            if isinstance(addr, dict):
                postal = addr.get("postalAddress") or {}
                if isinstance(postal, dict):
                    country = postal.get("addressCountry")

            workplace = item.get("workplaceType")
            if not workplace and item.get("isRemote") is True:
                workplace = "Remote"

            sal_str, sal_min, sal_max, sal_curr = _extract_compensation(item.get("compensation"))

            results.append(
                RawJobPosting(
                    external_id=str(item.get("id") or ""),
                    title=title,
                    company=self.company_name,
                    description=desc,
                    source_platform=self.platform,
                    source_url=job_url,
                    apply_url=apply_url,
                    location=location or ("Remote" if item.get("isRemote") else "Not specified"),
                    country=country,
                    salary=sal_str,
                    salary_min=sal_min,
                    salary_max=sal_max,
                    salary_currency=sal_curr,
                    employment_type=item.get("employmentType"),
                    workplace_type=workplace,
                    department=item.get("department") or item.get("team"),
                    published_at=_parse_iso(item.get("publishedAt")),
                    raw_metadata={"board_name": self.board_name},
                )
            )
        return results
