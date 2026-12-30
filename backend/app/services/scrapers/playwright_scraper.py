"""Optional Playwright renderer for JS-rendered public career pages.

Disabled unless PLAYWRIGHT_ENABLED=true and permitted by robots.txt.
Never solves or bypasses CAPTCHAs or login walls.
"""

from __future__ import annotations

import logging
from typing import List

from app.core.config import get_settings
from app.core.ssrf import validate_external_url
from app.services.scrapers.base import RawJobPosting, robots_cache
from app.services.scrapers.jsonld import extract_job_postings_from_html

logger = logging.getLogger(__name__)


async def render_and_extract_career_page(url: str, *, max_jobs: int = 30) -> List[RawJobPosting]:
    settings = get_settings()
    if not settings.playwright_enabled:
        raise RuntimeError("Playwright rendering is disabled (set PLAYWRIGHT_ENABLED=true to enable).")

    safe_url = validate_external_url(url)
    allowed = await robots_cache.is_allowed(safe_url, settings.job_scraper_user_agent)
    if not allowed:
        raise PermissionError(f"Crawling disallowed by robots.txt for {safe_url}")

    try:
        from playwright.async_api import async_playwright  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Playwright package is not installed (see requirements-ml.txt).") from exc

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        try:
            page = await browser.new_page(user_agent=settings.job_scraper_user_agent)
            await page.goto(safe_url, wait_until="networkidle", timeout=settings.job_scraper_timeout_seconds * 1000)
            html = await page.content()
        finally:
            await browser.close()

    low = html.lower()
    if any(marker in low for marker in ("cf-challenge", "verify you are human", "g-recaptcha", "hcaptcha")):
        raise PermissionError(f"Page '{safe_url}' presented a bot check; refusing to bypass.")
    return extract_job_postings_from_html(html, safe_url, max_jobs=max_jobs)
