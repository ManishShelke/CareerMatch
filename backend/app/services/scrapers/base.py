"""Shared polite HTTP client, SSRF-safe redirect handling, robots.txt checker, and dataclasses."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from app.core.config import get_settings
from app.core.ssrf import SSRFBlockedError, validate_external_url

logger = logging.getLogger(__name__)


@dataclass
class RawJobPosting:
    """Normalized intermediate output emitted by every source adapter."""

    external_id: Optional[str]
    title: str
    company: str
    description: str
    source_platform: str
    source_url: str
    apply_url: str
    location: str = "Not specified"
    country: Optional[str] = None
    salary: Optional[str] = None
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    experience_min: Optional[float] = None
    experience_max: Optional[float] = None
    employment_type: Optional[str] = None
    workplace_type: Optional[str] = None
    department: Optional[str] = None
    published_at: Optional[datetime] = None
    application_deadline: Optional[datetime] = None
    company_logo_url: Optional[str] = None
    raw_metadata: Dict = field(default_factory=dict)


class PoliteRobotsCache:
    """Caches robots.txt per origin to respect website crawling rules."""

    def __init__(self, ttl_seconds: int = 3600) -> None:
        self._cache: Dict[str, tuple[float, Optional[RobotFileParser]]] = {}
        self._ttl = ttl_seconds

    async def is_allowed(self, url: str, user_agent: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        now = time.monotonic()

        cached = self._cache.get(origin)
        if cached and (now - cached[0]) < self._ttl:
            rp = cached[1]
            return True if rp is None else rp.can_fetch(user_agent, url)

        robots_url = urljoin(origin + "/", "robots.txt")
        rp: Optional[RobotFileParser] = None
        try:
            text = await fetch_url_text(robots_url, max_retries=1, check_robots=False)
            parser = RobotFileParser()
            parser.set_url(robots_url)
            parser.parse(text.splitlines())
            rp = parser
        except SSRFBlockedError:
            return False
        except httpx.HTTPStatusError as exc:
            # 404/410 means no robots.txt restriction; 401/403 signals restricted access
            if exc.response.status_code in (401, 403):
                return False
            rp = None
        except Exception as exc:
            logger.debug("robots.txt fetch failed for %s: %s", origin, exc)
            # Fail conservative if robots.txt cannot be reached on unknown sites
            return False

        self._cache[origin] = (now, rp)
        return True if rp is None else rp.can_fetch(user_agent, url)


robots_cache = PoliteRobotsCache()
_last_host_hit: Dict[str, float] = {}
_host_lock = asyncio.Lock()


async def _respect_host_rate_limit(url: str) -> None:
    settings = get_settings()
    delay = max(0.2, settings.job_scraper_rate_limit_seconds)
    host = (urlparse(url).hostname or "").lower()
    if not host:
        return
    async with _host_lock:
        last = _last_host_hit.get(host, 0.0)
        elapsed = time.monotonic() - last
        if elapsed < delay:
            await asyncio.sleep(delay - elapsed)
        _last_host_hit[host] = time.monotonic()


async def safe_http_get(
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    params: Optional[Dict[str, str | int]] = None,
    max_retries: int = 3,
    max_redirects: int = 4,
    check_robots: bool = False,
) -> httpx.Response:
    """Perform an SSRF-safe HTTP GET with exponential backoff and validated redirects."""
    settings = get_settings()
    current_url = validate_external_url(url)

    req_headers = {
        "User-Agent": settings.job_scraper_user_agent,
        "Accept": "application/json,text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    }
    if headers:
        req_headers.update(headers)

    if check_robots:
        allowed = await robots_cache.is_allowed(current_url, settings.job_scraper_user_agent)
        if not allowed:
            raise PermissionError(f"Crawling disallowed by robots.txt for {current_url}")

    last_exc: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            await _respect_host_rate_limit(current_url)
            async with httpx.AsyncClient(
                timeout=settings.job_scraper_timeout_seconds,
                follow_redirects=False,
                headers=req_headers,
            ) as client:
                url_to_fetch = current_url
                req_params = params
                for _ in range(max_redirects + 1):
                    resp = await client.get(url_to_fetch, params=req_params)
                    req_params = None  # Only attach query params to initial request
                    if resp.status_code in (301, 302, 303, 307, 308):
                        loc = resp.headers.get("location")
                        if not loc:
                            resp.raise_for_status()
                        next_url = urljoin(url_to_fetch, loc)
                        # Re-validate every redirect target against SSRF policy
                        url_to_fetch = validate_external_url(next_url)
                        continue
                    if resp.status_code in (429, 502, 503, 504) and attempt < max_retries - 1:
                        wait = min(10.0, (2 ** attempt) * 0.8)
                        await asyncio.sleep(wait)
                        break
                    resp.raise_for_status()
                    return resp
                else:
                    raise httpx.TooManyRedirects(f"Exceeded {max_redirects} redirects for {url}")
        except SSRFBlockedError:
            raise
        except PermissionError:
            raise
        except httpx.HTTPStatusError as exc:
            # Don't retry client errors (400/401/403/404)
            if 400 <= exc.response.status_code < 500 and exc.response.status_code != 429:
                raise
            last_exc = exc
            if attempt < max_retries - 1:
                await asyncio.sleep(min(8.0, (2 ** attempt) * 0.6))
        except (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout, httpx.RemoteProtocolError) as exc:
            last_exc = exc
            if attempt < max_retries - 1:
                await asyncio.sleep(min(8.0, (2 ** attempt) * 0.6))

    if last_exc:
        raise last_exc
    raise RuntimeError(f"Failed to fetch {url}")


async def fetch_url_text(
    url: str,
    *,
    max_retries: int = 2,
    check_robots: bool = True,
) -> str:
    resp = await safe_http_get(url, max_retries=max_retries, check_robots=check_robots)
    return resp.text


async def fetch_url_json(
    url: str,
    *,
    params: Optional[Dict[str, str | int]] = None,
    headers: Optional[Dict[str, str]] = None,
    max_retries: int = 2,
):
    merged_headers = {"Accept": "application/json"}
    if headers:
        merged_headers.update(headers)
    resp = await safe_http_get(
        url,
        headers=merged_headers,
        params=params,
        max_retries=max_retries,
        check_robots=False,  # Official public API endpoints
    )
    return resp.json()


class BaseJobAdapter:
    platform: str = "generic"

    async def fetch_jobs(self, *, max_jobs: int = 50) -> List[RawJobPosting]:
        raise NotImplementedError
