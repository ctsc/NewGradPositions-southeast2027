"""Discovery engine for entry-level/new-grad tech jobs in Georgia.

Mirrors the internship discovery pipeline but uses entry_level_filters from
config.yaml to find full-time entry-level positions instead of internships.
"""

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from scripts.discover import gather_ats_results
from scripts.utils.ats_clients import (
    AshbyClient,
    GreenhouseClient,
    LeverClient,
    SmartRecruitersClient,
    WorkdayClient,
)
from scripts.utils.config import AppConfig, ScrapeSource, load_config, PROJECT_ROOT
from scripts.utils.models import RawListing
from scripts.utils.scraper import GenericScraper, monitor_github_repo

logger = logging.getLogger(__name__)

DATA_DIR = PROJECT_ROOT / "data"

# Patterns used to rewrite internship-oriented scrape URLs for full-time search.
_INTERN_QUERY_REWRITES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"intern\+software\+engineer", re.I), "new+grad+software+engineer"),
    (re.compile(r"intern%20software%20engineer", re.I), "new%20grad%20software%20engineer"),
    (re.compile(r"intern\+software", re.I), "new+grad+software"),
    (re.compile(r"intern%20software", re.I), "new%20grad%20software"),
    (re.compile(r"intern\+technology", re.I), "entry+level+software"),
    (re.compile(r"intern%20technology", re.I), "entry%20level%20software"),
    (re.compile(r"intern\+tech", re.I), "entry+level+software"),
    (re.compile(r"q=intern(?![a-z])", re.I), "q=new+grad"),
    (re.compile(r"keywords=intern(?![a-z])", re.I), "keywords=new%20grad"),
    (re.compile(r"base_query=intern(?![a-z])", re.I), "base_query=new+grad"),
    (re.compile(r"search=intern(?![a-z])", re.I), "search=new+grad"),
]


def rewrite_intern_scrape_url(url: str) -> str:
    """Rewrite intern-biased career search URLs toward new-grad / entry-level."""
    rewritten = url
    for pattern, replacement in _INTERN_QUERY_REWRITES:
        rewritten = pattern.sub(replacement, rewritten)

    # Generic query-param rewrite for remaining `intern` values
    parsed = urlparse(rewritten)
    if parsed.query:
        pairs = []
        changed = False
        for key, value in parse_qsl(parsed.query, keep_blank_values=True):
            lower = value.lower()
            if lower in {"intern", "internship", "interns"}:
                pairs.append((key, "new grad"))
                changed = True
            elif "intern" in lower and "software" in lower:
                pairs.append((key, re.sub(r"intern(ship)?", "new grad", value, flags=re.I)))
                changed = True
            elif "intern" in lower and "technology" in lower:
                pairs.append((key, "entry level software"))
                changed = True
            else:
                pairs.append((key, value))
        if changed:
            rewritten = urlunparse(parsed._replace(query=urlencode(pairs, doseq=True)))

    return rewritten


def resolve_entry_level_scrape_source(source: ScrapeSource) -> ScrapeSource:
    """Pick entry_level_url when set; otherwise rewrite intern-biased URLs."""
    if source.entry_level_url:
        url = source.entry_level_url
    else:
        url = rewrite_intern_scrape_url(source.url)
    return ScrapeSource(
        company=source.company,
        url=url,
        entry_level_url=source.entry_level_url,
        is_faang_plus=source.is_faang_plus,
    )


class _EntryLevelFilters:
    """Adapter that wraps EntryLevelFiltersConfig to look like FiltersConfig
    for ATS clients that expect keywords_include / keywords_exclude."""

    def __init__(self, config: AppConfig):
        el = config.entry_level_filters
        self.keywords_include = el.keywords_include
        self.keywords_exclude = el.keywords_exclude
        self.max_posting_age_days = el.max_posting_age_days
        # Reuse role_categories and exclude_companies from main filters
        self.role_categories = config.filters.role_categories
        self.exclude_companies = config.filters.exclude_companies


async def _run_greenhouse(config: AppConfig, filters: object) -> list[RawListing]:
    """Fetch entry-level listings from all configured Greenhouse boards."""
    return await gather_ats_results(
        GreenhouseClient(filters), config.greenhouse_boards, "Greenhouse (entry-level)",
    )


async def _run_lever(config: AppConfig, filters: object) -> list[RawListing]:
    """Fetch entry-level listings from all configured Lever boards."""
    return await gather_ats_results(
        LeverClient(filters), config.lever_boards, "Lever (entry-level)",
    )


async def _run_ashby(config: AppConfig, filters: object) -> list[RawListing]:
    """Fetch entry-level listings from all configured Ashby boards."""
    return await gather_ats_results(
        AshbyClient(filters), config.ashby_boards, "Ashby (entry-level)",
    )


async def _run_workday(config: AppConfig, filters: object) -> list[RawListing]:
    """Fetch entry-level listings from all configured Workday boards."""
    return await gather_ats_results(
        WorkdayClient(filters), config.workday_boards, "Workday (entry-level)",
    )


async def _run_smartrecruiters(config: AppConfig, filters: object) -> list[RawListing]:
    """Fetch entry-level listings from all configured SmartRecruiters boards."""
    return await gather_ats_results(
        SmartRecruitersClient(filters), config.smartrecruiters_boards, "SmartRecruiters (entry-level)",
    )


async def _run_scraping(config: AppConfig) -> list[RawListing]:
    """Scrape career pages using entry-level URLs / rewritten queries."""
    if not config.scrape_sources:
        return []

    from scripts.discover import SCRAPE_CONCURRENCY

    el = config.entry_level_filters
    scraper = GenericScraper(
        keywords_include=el.keywords_include,
        keywords_exclude=el.keywords_exclude,
        role_categories=config.filters.role_categories,
        require_tech_signal=False,
    )
    sources = [resolve_entry_level_scrape_source(s) for s in config.scrape_sources]
    sem = asyncio.Semaphore(SCRAPE_CONCURRENCY)

    async def _one(source: ScrapeSource):
        async with sem:
            return await scraper.scrape_career_page(source)

    logger.info(
        "Scraping %d entry-level career pages (concurrency=%d)",
        len(sources),
        SCRAPE_CONCURRENCY,
    )
    results_or_errors = await asyncio.gather(
        *[_one(source) for source in sources],
        return_exceptions=True,
    )

    listings: list[RawListing] = []
    succeeded = 0
    failed = 0
    for i, result in enumerate(results_or_errors):
        source = sources[i]
        if isinstance(result, BaseException):
            logger.error("Scrape %s failed: %s", source.company, result)
            failed += 1
        else:
            listings.extend(result)
            succeeded += 1

    logger.info(
        "Scraping (entry-level): %d/%d sources succeeded, %d listings found",
        succeeded, succeeded + failed, len(listings),
    )
    return listings


async def _run_github_monitors(config: AppConfig) -> list[RawListing]:
    """Monitor entry-level GitHub repos (falls back to internship monitors)."""
    monitors = config.entry_level_github_monitors or config.github_monitors
    if not monitors:
        return []

    tasks = [monitor_github_repo(monitor) for monitor in monitors]
    results_or_errors = await asyncio.gather(*tasks, return_exceptions=True)

    listings: list[RawListing] = []
    succeeded = 0
    failed = 0
    for i, result in enumerate(results_or_errors):
        monitor = monitors[i]
        if isinstance(result, BaseException):
            logger.error("GitHub monitor %s failed: %s", monitor.repo, result)
            failed += 1
        else:
            listings.extend(result)
            succeeded += 1

    logger.info(
        "GitHub monitors (entry-level): %d/%d succeeded, %d listings found",
        succeeded, succeeded + failed, len(listings),
    )
    return listings


def _save_raw_results(listings: list[RawListing]) -> Path:
    """Save raw entry-level discovery results to a timestamped JSON file."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_path = DATA_DIR / f"raw_el_discovery_{timestamp}.json"

    serialized: list[dict[str, Any]] = []
    for listing in listings:
        data = listing.model_dump(mode="json")
        serialized.append(data)

    payload = {
        "discovered_at": datetime.now(timezone.utc).isoformat(),
        "total_count": len(serialized),
        "listings": serialized,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, default=str)

    logger.info("Saved %d raw entry-level listings to %s", len(serialized), output_path)
    return output_path


async def discover_entry_level() -> list[RawListing]:
    """Run all discovery sources for entry-level jobs and return combined results.

    Uses entry_level_filters from config.yaml instead of internship filters.
    Tags all discovered listings with listing_type="entry_level".

    Returns:
        Combined list of all discovered RawListing objects.
    """
    config = load_config()
    filters = _EntryLevelFilters(config)

    logger.info(
        "Starting entry-level discovery across %d configured sources",
        config.total_sources,
    )

    source_tasks = [
        _run_greenhouse(config, filters),
        _run_lever(config, filters),
        _run_ashby(config, filters),
        _run_workday(config, filters),
        _run_smartrecruiters(config, filters),
        _run_scraping(config),
        _run_github_monitors(config),
    ]

    results = await asyncio.gather(*source_tasks, return_exceptions=True)

    all_listings: list[RawListing] = []
    source_names = [
        "Greenhouse", "Lever", "Ashby", "Workday",
        "SmartRecruiters", "Scraping", "GitHub Monitors",
    ]

    sources_succeeded = 0
    sources_failed = 0

    for name, result in zip(source_names, results):
        if isinstance(result, BaseException):
            logger.error("Source category %s failed entirely: %s", name, result)
            sources_failed += 1
        else:
            all_listings.extend(result)
            sources_succeeded += 1

    # Tag all listings as entry-level
    for listing in all_listings:
        listing.listing_type = "entry_level"

    logger.info(
        "Entry-level discovery complete: %d total listings from %d/%d source categories",
        len(all_listings), sources_succeeded, sources_succeeded + sources_failed,
    )

    try:
        from scripts.discover_ga_companies import run_ga_company_discovery

        await run_ga_company_discovery(apply=True)
    except Exception:
        logger.exception("GA company discovery failed (non-fatal)")

    if all_listings:
        _save_raw_results(all_listings)
    else:
        logger.warning("No entry-level listings discovered from any source")

    return all_listings


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    results = asyncio.run(discover_entry_level())
    logging.getLogger(__name__).info("Discovered %d raw entry-level listings", len(results))
