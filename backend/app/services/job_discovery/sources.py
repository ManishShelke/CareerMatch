"""Curated default public ATS board configurations (NO hardcoded job listings).

Each entry points strictly to an official public read-only ATS feed.
Discovery fetches live postings at runtime, validates every URL, deduplicates,
and logs any unreachable/removed board transparently in job_source_runs.
All default board slugs below were verified returning HTTP 200 live postings.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class ATSSourceConfig:
    platform: str  # greenhouse | lever | lever_eu | ashby
    identifier: str
    company_name: str
    region_note: str = "Global / India"


DEFAULT_ATS_SOURCES: List[ATSSourceConfig] = [
    # Greenhouse Job Board API (https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true)
    ATSSourceConfig("greenhouse", "razorpaysoftwareprivatelimited", "Razorpay", "India / Bengaluru"),
    ATSSourceConfig("greenhouse", "databricks", "Databricks", "Global / Bengaluru"),
    ATSSourceConfig("greenhouse", "stripe", "Stripe", "Global / Bengaluru"),
    ATSSourceConfig("greenhouse", "cloudflare", "Cloudflare", "Global / India"),
    ATSSourceConfig("greenhouse", "gitlab", "GitLab", "Remote / Global"),
    ATSSourceConfig("greenhouse", "canonical", "Canonical", "Remote / Global"),
    ATSSourceConfig("greenhouse", "figma", "Figma", "Global"),
    ATSSourceConfig("greenhouse", "vercel", "Vercel", "Remote / Global"),
    # Lever Postings API (https://api.lever.co/v0/postings/{site}?mode=json)
    ATSSourceConfig("lever", "meesho", "Meesho", "India / Bengaluru"),
    ATSSourceConfig("lever", "cred", "CRED", "India / Bengaluru"),
    # Ashby Posting API (https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true)
    ATSSourceConfig("ashby", "linear", "Linear", "Remote / Global"),
    ATSSourceConfig("ashby", "supabase", "Supabase", "Remote / Global"),
    ATSSourceConfig("ashby", "notion", "Notion", "Global"),
]
