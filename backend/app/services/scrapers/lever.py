"""Official Lever Public Postings API v0 adapter (US and EU endpoints).

US: GET https://api.lever.co/v0/postings/{site}?mode=json
EU: GET https://api.eu.lever.co/v0/postings/{site}?mode=json
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List, Optional

from app.services.scrapers.base import BaseJobAdapter, RawJobPosting, fetch_url_json
from app.utils.text import clean_text, strip_html_to_text

_SITE_RE = re.compile(r"^[a-zA-Z0-9_\-.]+$")


class LeverAdapter(BaseJobAdapter):
    def __init__(self, site: str, company_name: Optional[str] = None, region: str = "us") -> None:
        cleaned = site.strip()
        if not _SITE_RE.match(cleaned):
            raise ValueError(f"Invalid Lever site identifier '{site}'.")
        self.site = cleaned
        self.region = region.lower() if region.lower() in ("us", "eu") else "us"
        self.platform = "lever_eu" if self.region == "eu" else "lever"
        self.company_name = company_name or cleaned.replace("-", " ").replace("_", " ").title()

    @property
    def base_url(self) -> str:
        host = "api.eu.lever.co" if self.region == "eu" else "api.lever.co"
        return f"https://{host}/v0/postings/{self.site}"

    async def fetch_jobs(self, *, max_jobs: int = 50) -> List[RawJobPosting]:
        collected: List[RawJobPosting] = []
        skip = 0
        page_size = min(100, max_jobs)

        while len(collected) < max_jobs:
            batch = await fetch_url_json(
                self.base_url,
                params={"mode": "json", "limit": page_size, "skip": skip},
            )
            if not isinstance(batch, list):
                raise ValueError("Unexpected Lever API response format (expected JSON array).")
            if not batch:
                break
            parsed = self.parse_payload(batch, max_jobs=max_jobs - len(collected))
            collected.extend(parsed)
            if len(batch) < page_size:
                break
            skip += len(batch)
        return collected

    def parse_payload(self, payload: list, *, max_jobs: int = 50) -> List[RawJobPosting]:
        results: List[RawJobPosting] = []
        for item in payload[:max_jobs]:
            if not isinstance(item, dict):
                continue
            title = clean_text(item.get("text") or "")
            hosted_url = (item.get("hostedUrl") or "").strip()
            apply_url = (item.get("applyUrl") or hosted_url).strip()
            if not title or not hosted_url:
                continue

            cats = item.get("categories") or {}
            location = clean_text(cats.get("location") or "")
            all_locs = cats.get("allLocations") or []
            if not location and isinstance(all_locs, list) and all_locs:
                location = ", ".join(str(x) for x in all_locs[:3])

            parts = []
            if item.get("descriptionPlain"):
                parts.append(clean_text(item["descriptionPlain"]))
            elif item.get("description"):
                parts.append(strip_html_to_text(item["description"]))

            for lst in item.get("lists") or []:
                if isinstance(lst, dict):
                    heading = clean_text(lst.get("text") or "")
                    body = strip_html_to_text(lst.get("content") or "")
                    if heading or body:
                        parts.append(f"{heading}\n{body}".strip())

            if item.get("additionalPlain"):
                parts.append(clean_text(item["additionalPlain"]))
            description = "\n\n".join(p for p in parts if p) or f"{title} at {self.company_name}."

            created_ms = item.get("createdAt")
            published_at = None
            if isinstance(created_ms, (int, float)) and created_ms > 0:
                published_at = datetime.fromtimestamp(created_ms / 1000.0, tz=timezone.utc)

            sal = item.get("salaryRange") or {}
            sal_min = sal.get("min") if isinstance(sal, dict) else None
            sal_max = sal.get("max") if isinstance(sal, dict) else None
            sal_curr = sal.get("currency") if isinstance(sal, dict) else None
            sal_interval = sal.get("interval") if isinstance(sal, dict) else None
            salary_str = None
            if sal_min is not None or sal_max is not None:
                c = sal_curr or ""
                if sal_min is not None and sal_max is not None:
                    salary_str = f"{c} {sal_min:,.0f} - {sal_max:,.0f}".strip()
                elif sal_min is not None:
                    salary_str = f"{c} {sal_min:,.0f}+".strip()
                else:
                    salary_str = f"Up to {c} {sal_max:,.0f}".strip()
                if sal_interval:
                    salary_str += f" ({sal_interval})"

            results.append(
                RawJobPosting(
                    external_id=str(item.get("id") or ""),
                    title=title,
                    company=self.company_name,
                    description=description,
                    source_platform=self.platform,
                    source_url=hosted_url,
                    apply_url=apply_url,
                    location=location or "Not specified",
                    salary=salary_str,
                    salary_min=float(sal_min) if isinstance(sal_min, (int, float)) else None,
                    salary_max=float(sal_max) if isinstance(sal_max, (int, float)) else None,
                    salary_currency=sal_curr,
                    employment_type=cats.get("commitment"),
                    workplace_type=item.get("workplaceType"),
                    department=cats.get("department") or cats.get("team"),
                    published_at=published_at,
                    raw_metadata={"site": self.site, "region": self.region},
                )
            )
        return results
