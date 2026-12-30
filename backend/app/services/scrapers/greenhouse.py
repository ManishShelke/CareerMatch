"""Official Greenhouse Public Job Board API adapter.

Endpoint: GET https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true
Documentation: https://developers.greenhouse.io/job-board.html
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import List, Optional

from app.services.scrapers.base import BaseJobAdapter, RawJobPosting, fetch_url_json
from app.utils.text import strip_html_to_text

_TOKEN_RE = re.compile(r"^[a-zA-Z0-9_\-]+$")


def _parse_iso_datetime(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


class GreenhouseAdapter(BaseJobAdapter):
    platform = "greenhouse"

    def __init__(self, board_token: str, company_name: Optional[str] = None) -> None:
        cleaned = board_token.strip()
        if not _TOKEN_RE.match(cleaned):
            raise ValueError(f"Invalid Greenhouse board token '{board_token}'.")
        self.board_token = cleaned
        self.company_name = company_name or cleaned.replace("-", " ").replace("_", " ").title()

    async def fetch_jobs(self, *, max_jobs: int = 50) -> List[RawJobPosting]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{self.board_token}/jobs"
        payload = await fetch_url_json(url, params={"content": "true"})
        if not isinstance(payload, dict):
            raise ValueError("Unexpected Greenhouse API response format.")
        return self.parse_payload(payload, max_jobs=max_jobs)

    def parse_payload(self, payload: dict, *, max_jobs: int = 50) -> List[RawJobPosting]:
        raw_jobs = payload.get("jobs") or []
        results: List[RawJobPosting] = []
        for item in raw_jobs[:max_jobs]:
            if not isinstance(item, dict):
                continue
            title = (item.get("title") or "").strip()
            abs_url = (item.get("absolute_url") or "").strip()
            if not title or not abs_url:
                continue

            loc_obj = item.get("location") or {}
            location_name = (
                loc_obj.get("name", "").strip() if isinstance(loc_obj, dict) else str(loc_obj).strip()
            )
            if not location_name:
                offices = item.get("offices") or []
                if offices and isinstance(offices[0], dict):
                    location_name = (offices[0].get("location") or offices[0].get("name") or "").strip()

            departments = item.get("departments") or []
            dept_name = (
                departments[0].get("name")
                if departments and isinstance(departments[0], dict)
                else None
            )

            description_html = item.get("content") or ""
            description = strip_html_to_text(description_html)
            if not description:
                description = f"{title} at {self.company_name}."

            results.append(
                RawJobPosting(
                    external_id=str(item.get("id") or ""),
                    title=title,
                    company=self.company_name,
                    description=description,
                    source_platform=self.platform,
                    source_url=abs_url,
                    apply_url=abs_url,
                    location=location_name or "Not specified",
                    department=dept_name,
                    published_at=_parse_iso_datetime(item.get("updated_at")),
                    raw_metadata={"board_token": self.board_token},
                )
            )
        return results
