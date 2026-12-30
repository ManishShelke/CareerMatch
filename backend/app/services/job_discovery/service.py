"""Live job discovery orchestration, persistence, deduplication, stale/expired maintenance, and logging."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.ssrf import SSRFBlockedError
from app.models.models import Job, JobSkill, JobSourceRun, Skill
from app.services.job_discovery.sources import ATSSourceConfig, DEFAULT_ATS_SOURCES
from app.services.job_normalizer.normalizer import normalize_job_posting
from app.services.matching_engine.embeddings import compute_text_embeddings
from app.services.scrapers.ashby import AshbyAdapter
from app.services.scrapers.base import BaseJobAdapter, RawJobPosting, fetch_url_text
from app.services.scrapers.greenhouse import GreenhouseAdapter
from app.services.scrapers.jsonld import CareerPageAdapter, discover_ats_links_in_html
from app.services.scrapers.lever import LeverAdapter
from app.services.scrapers.playwright_scraper import render_and_extract_career_page
from app.services.scrapers.search_provider import search_job_urls
from app.utils.skills_taxonomy import canonicalize_skill

logger = logging.getLogger(__name__)


def _get_or_create_skill(db: Session, name: str) -> Skill:
    canon, cat = canonicalize_skill(name)
    skill = db.query(Skill).filter(Skill.name == canon).first()
    if skill:
        return skill
    skill = Skill(name=canon, category=cat)
    db.add(skill)
    db.flush()
    return skill


def _build_adapter(platform: str, identifier: str, company_name: Optional[str] = None) -> BaseJobAdapter:
    p = platform.lower()
    if p == "greenhouse":
        return GreenhouseAdapter(identifier, company_name)
    if p == "lever":
        return LeverAdapter(identifier, company_name, region="us")
    if p == "lever_eu":
        return LeverAdapter(identifier, company_name, region="eu")
    if p == "ashby":
        return AshbyAdapter(identifier, company_name)
    raise ValueError(f"Unsupported ATS platform '{platform}'. Supported: greenhouse, lever, lever_eu, ashby.")


def upsert_normalized_jobs(
    db: Session,
    raw_jobs: List[RawJobPosting],
    *,
    query_filter: Optional[str] = None,
) -> Tuple[int, int, int]:
    """Normalize, deduplicate, and upsert real job postings into the database.

    Returns (created, updated, duplicates_skipped).
    """
    normalized_items = [normalize_job_posting(r) for r in raw_jobs]

    if query_filter:
        tokens = [t for t in query_filter.lower().split() if len(t) > 1]
        if tokens:
            filtered = [
                n for n in normalized_items
                if any(
                    tok in n["title"].lower()
                    or tok in n["description"].lower()
                    or tok in " ".join(n["required_skills"]).lower()
                    for tok in tokens
                )
            ]
            # Keep matching jobs; don't fabricate anything when zero match
            normalized_items = filtered

    if not normalized_items:
        return 0, 0, 0

    # Optionally compute local embeddings in batch if SentenceTransformers is installed
    texts = [f"{n['title']}\n{', '.join(n['required_skills'])}\n{n['description'][:2000]}" for n in normalized_items]
    embeddings, _ = compute_text_embeddings(texts)

    created = 0
    updated = 0
    duplicates_skipped = 0
    seen_batch = set()

    for idx, norm in enumerate(normalized_items):
        h = norm["dedup_hash"]
        if h in seen_batch:
            duplicates_skipped += 1
            continue
        seen_batch.add(h)

        req_skills = norm.pop("required_skills")
        pref_skills = norm.pop("preferred_skills")
        emb = embeddings[idx] if embeddings and idx < len(embeddings) else None

        existing = db.query(Job).filter(Job.dedup_hash == h).first()
        if existing:
            existing.description = norm["description"]
            existing.responsibilities = norm["responsibilities"]
            existing.required_qualifications = norm["required_qualifications"]
            existing.salary = norm["salary"] or existing.salary
            existing.salary_min = norm["salary_min"] if norm["salary_min"] is not None else existing.salary_min
            existing.salary_max = norm["salary_max"] if norm["salary_max"] is not None else existing.salary_max
            existing.salary_currency = norm["salary_currency"] or existing.salary_currency
            existing.last_verified_at = norm["last_verified_at"]
            existing.verification_status = "verified"
            existing.status = norm["status"]
            existing.apply_url = norm["apply_url"]
            if emb is not None:
                existing.embedding = emb
            # Refresh job skills cleanly
            db.query(JobSkill).filter(JobSkill.job_id == existing.id).delete()
            job_obj = existing
            updated += 1
        else:
            job_obj = Job(**norm, embedding=emb)
            db.add(job_obj)
            db.flush()
            created += 1

        for sk_name in req_skills:
            sk = _get_or_create_skill(db, sk_name)
            db.add(JobSkill(job_id=job_obj.id, skill_id=sk.id, requirement_type="required"))
        for sk_name in pref_skills:
            sk = _get_or_create_skill(db, sk_name)
            db.add(JobSkill(job_id=job_obj.id, skill_id=sk.id, requirement_type="preferred"))

    db.commit()
    return created, updated, duplicates_skipped


def update_job_freshness(db: Session) -> Dict[str, int]:
    """Flag listings as stale or expired based on last_verified_at and application_deadline."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    stale_cutoff = now - timedelta(days=settings.job_stale_after_days)
    expire_cutoff = now - timedelta(days=settings.job_expire_after_days)

    marked_stale = 0
    marked_expired = 0
    active_count = 0

    for job in db.query(Job).all():
        deadline = job.application_deadline
        if deadline and deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        verified = job.last_verified_at
        if verified and verified.tzinfo is None:
            verified = verified.replace(tzinfo=timezone.utc)

        if deadline and deadline < now:
            if job.status != "expired":
                job.status = "expired"
                job.verification_status = "unverified"
                marked_expired += 1
            continue

        if verified and verified < expire_cutoff:
            if job.status != "expired":
                job.status = "expired"
                job.verification_status = "unverified"
                marked_expired += 1
        elif verified and verified < stale_cutoff:
            if job.status == "active":
                job.status = "stale"
                job.verification_status = "stale"
                marked_stale += 1
        elif job.status == "active":
            active_count += 1

    db.commit()
    return {"active_jobs": active_count, "marked_stale": marked_stale, "marked_expired": marked_expired}


async def discover_jobs(
    db: Session,
    *,
    query: Optional[str] = None,
    location: Optional[str] = "India",
    use_default_sources: bool = True,
    custom_ats_sources: Optional[List[Dict[str, Optional[str]]]] = None,
    career_page_urls: Optional[List[str]] = None,
    use_search_provider: bool = False,
    max_jobs_per_source: int = 50,
) -> Dict[str, Any]:
    """Run live discovery across official ATS feeds, permitted career pages, and optional search API."""
    settings = get_settings()
    sources_to_run: List[ATSSourceConfig] = []
    if use_default_sources:
        sources_to_run.extend(DEFAULT_ATS_SOURCES)
    for custom in custom_ats_sources or []:
        sources_to_run.append(
            ATSSourceConfig(
                platform=custom["platform"] or "",
                identifier=custom["identifier"] or "",
                company_name=custom.get("company_name") or (custom["identifier"] or "").title(),
            )
        )

    pages_to_scrape = list(career_page_urls or [])
    runs: List[JobSourceRun] = []
    total_fetched = 0
    total_created = 0
    total_updated = 0
    total_dups = 0
    succeeded = 0
    failed = 0

    # Optional search engine API adapter
    if use_search_provider and query:
        run_log = JobSourceRun(
            source_platform=f"search:{settings.search_provider}",
            source_identifier=f"{query} ({location or 'Global'})",
            status="skipped",
            started_at=datetime.now(timezone.utc),
        )
        if not settings.is_search_configured:
            run_log.error_message = "SEARCH_PROVIDER / SEARCH_API_KEY not configured."
        else:
            discovered_urls = await search_job_urls(query, location or "India", limit=8)
            run_log.jobs_fetched = len(discovered_urls)
            run_log.status = "success" if discovered_urls else "failed"
            if not discovered_urls:
                run_log.error_message = "Search provider returned no permitted job URLs."
            pages_to_scrape.extend(discovered_urls)
        run_log.finished_at = datetime.now(timezone.utc)
        db.add(run_log)
        db.commit()
        db.refresh(run_log)
        runs.append(run_log)

    # Run ATS adapters
    seen_ats = set()
    for src in sources_to_run:
        key = (src.platform.lower(), src.identifier.lower())
        if key in seen_ats:
            continue
        seen_ats.add(key)

        run_log = JobSourceRun(
            source_platform=src.platform,
            source_identifier=src.identifier,
            status="failed",
            started_at=datetime.now(timezone.utc),
        )
        try:
            adapter = _build_adapter(src.platform, src.identifier, src.company_name)
            fetched = await adapter.fetch_jobs(max_jobs=max_jobs_per_source)
            created, updated, dups = upsert_normalized_jobs(db, fetched, query_filter=query)
            run_log.status = "success"
            run_log.jobs_fetched = len(fetched)
            run_log.jobs_saved = created + updated
            total_fetched += len(fetched)
            total_created += created
            total_updated += updated
            total_dups += dups
            succeeded += 1
        except (SSRFBlockedError, PermissionError) as exc:
            run_log.status = "blocked"
            run_log.error_message = str(exc)[:500]
            failed += 1
            logger.warning("ATS source %s/%s blocked: %s", src.platform, src.identifier, exc)
        except Exception as exc:
            run_log.status = "failed"
            run_log.error_message = str(exc)[:500]
            failed += 1
            logger.warning("ATS source %s/%s failed: %s", src.platform, src.identifier, exc)
        finally:
            run_log.finished_at = datetime.now(timezone.utc)
            db.add(run_log)
            db.commit()
            db.refresh(run_log)
            runs.append(run_log)

    # Run custom career page JSON-LD / BeautifulSoup scrapers
    for page_url in pages_to_scrape:
        run_log = JobSourceRun(
            source_platform="jsonld_career_page",
            source_identifier=page_url[:500],
            status="failed",
            started_at=datetime.now(timezone.utc),
        )
        try:
            adapter = CareerPageAdapter(page_url)
            fetched = await adapter.fetch_jobs(max_jobs=max_jobs_per_source)

            # Check if page links to an official ATS board when JSON-LD is absent
            if not fetched:
                html = await fetch_url_text(page_url, check_robots=True)
                for ats_plat, ats_id in discover_ats_links_in_html(html, page_url)[:2]:
                    if (ats_plat, ats_id.lower()) not in seen_ats:
                        seen_ats.add((ats_plat, ats_id.lower()))
                        ats_adapter = _build_adapter(ats_plat, ats_id)
                        fetched.extend(await ats_adapter.fetch_jobs(max_jobs=max_jobs_per_source))

            # Optional Playwright fallback only when explicitly enabled
            if not fetched and settings.playwright_enabled:
                fetched = await render_and_extract_career_page(page_url, max_jobs=max_jobs_per_source)

            created, updated, dups = upsert_normalized_jobs(db, fetched, query_filter=query)
            run_log.status = "success"
            run_log.jobs_fetched = len(fetched)
            run_log.jobs_saved = created + updated
            total_fetched += len(fetched)
            total_created += created
            total_updated += updated
            total_dups += dups
            succeeded += 1
        except (SSRFBlockedError, PermissionError) as exc:
            run_log.status = "blocked"
            run_log.error_message = str(exc)[:500]
            failed += 1
            logger.warning("Career page %s blocked: %s", page_url, exc)
        except Exception as exc:
            run_log.status = "failed"
            run_log.error_message = str(exc)[:500]
            failed += 1
            logger.warning("Career page %s failed: %s", page_url, exc)
        finally:
            run_log.finished_at = datetime.now(timezone.utc)
            db.add(run_log)
            db.commit()
            db.refresh(run_log)
            runs.append(run_log)

    attempted = succeeded + failed
    if attempted == 0:
        msg = "No sources were specified to query."
    elif succeeded == 0:
        msg = (
            f"All {attempted} job source(s) failed or were unreachable. "
            "No fabricated listings were created. Check network access or source logs."
        )
    else:
        msg = (
            f"Queried {attempted} source(s) ({succeeded} succeeded, {failed} failed). "
            f"Fetched {total_fetched} real posting(s): {total_created} new, {total_updated} updated, "
            f"{total_dups} duplicate(s) skipped."
        )

    return {
        "sources_attempted": attempted,
        "sources_succeeded": succeeded,
        "sources_failed": failed,
        "jobs_fetched": total_fetched,
        "jobs_created": total_created,
        "jobs_updated": total_updated,
        "duplicates_skipped": total_dups,
        "runs": runs,
        "message": msg,
    }
