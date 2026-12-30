"""Configurable web search provider adapter for discovering public job URLs.

Supports:
- brave (Brave Search API: BRAVE / SEARCH_API_KEY)
- serpapi (SerpAPI)
- tavily (Tavily Search API)
- google_cse (Google Custom Search JSON API: SEARCH_API_KEY + GOOGLE_CSE_ID)
"""

from __future__ import annotations

import logging
from typing import List

import httpx

from app.core.config import get_settings
from app.core.ssrf import is_safe_public_url

logger = logging.getLogger(__name__)


async def search_job_urls(query: str, location: str = "India", limit: int = 10) -> List[str]:
    """Return discovered public URLs pointing to career pages or ATS boards."""
    settings = get_settings()
    if not settings.is_search_configured:
        logger.info("SEARCH_PROVIDER not configured; skipping external web search adapter.")
        return []

    provider = settings.search_provider.lower()
    search_q = f"{query} jobs {location} (site:boards.greenhouse.io OR site:jobs.lever.co OR site:jobs.ashbyhq.com OR careers)"
    urls: List[str] = []

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            if provider == "brave":
                resp = await client.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    headers={"X-Subscription-Token": settings.search_api_key, "Accept": "application/json"},
                    params={"q": search_q, "count": min(20, limit)},
                )
                resp.raise_for_status()
                for item in (resp.json().get("web") or {}).get("results") or []:
                    u = item.get("url")
                    if u and is_safe_public_url(u):
                        urls.append(u)

            elif provider == "serpapi":
                resp = await client.get(
                    "https://serpapi.com/search.json",
                    params={"q": search_q, "api_key": settings.search_api_key, "num": min(20, limit)},
                )
                resp.raise_for_status()
                for item in resp.json().get("organic_results") or []:
                    u = item.get("link")
                    if u and is_safe_public_url(u):
                        urls.append(u)

            elif provider == "tavily":
                resp = await client.post(
                    "https://api.tavily.com/search",
                    json={"api_key": settings.search_api_key, "query": search_q, "max_results": min(15, limit)},
                )
                resp.raise_for_status()
                for item in resp.json().get("results") or []:
                    u = item.get("url")
                    if u and is_safe_public_url(u):
                        urls.append(u)

            elif provider == "google_cse":
                if not settings.google_cse_id:
                    logger.warning("GOOGLE_CSE_ID missing for google_cse search provider.")
                    return []
                resp = await client.get(
                    "https://www.googleapis.com/customsearch/v1",
                    params={
                        "key": settings.search_api_key,
                        "cx": settings.google_cse_id,
                        "q": search_q,
                        "num": min(10, limit),
                    },
                )
                resp.raise_for_status()
                for item in resp.json().get("items") or []:
                    u = item.get("link")
                    if u and is_safe_public_url(u):
                        urls.append(u)
            else:
                logger.warning("Unsupported SEARCH_PROVIDER '%s'", provider)
                return []
    except Exception as exc:
        logger.warning("Search provider '%s' request failed: %s", provider, exc)
        return []

    # Deduplicate preserving order
    deduped: List[str] = []
    seen = set()
    for u in urls:
        if u not in seen:
            seen.add(u)
            deduped.append(u)
    return deduped[:limit]
