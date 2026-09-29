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


def ats_company_names(config: AppConfig) -> set[str]:
    """Lowercased company names that already have an ATS API board."""
    names: set[str] = set()
    for boards in (
        config.greenhouse_boards,
        config.lever_boards,
        config.ashby_boards,
        config.workday_boards,
        config.smartrecruiters_boards,
    ):
        for board in boards:
            company = (board.company or "").strip().lower()
            if company:
                names.add(company)
    return names


def scrape_only_sources(config: AppConfig) -> list[ScrapeSource]:
    """Career pages for companies that have no ATS API board."""
    tracked = ats_company_names(config)
    return [
        source
        for source in config.scrape_sources
        if source.company.strip().lower() not in tracked
    ]


def load_known_apply_urls() -> set[str]:
    """Normalized apply URLs already stored or archived for entry-level roles."""
    from scripts.utils.url_normalize import normalize_apply_url

    urls: set[str] = set()
    for name in ("entry_level_jobs.json", "entry_level_archived.json"):
        path = DATA_DIR / name
        if not path.exists():
            continue
        try:
            with open(path, encoding="utf-8") as f:
                payload = json.load(f)
        except (OSError, json.JSONDecodeError):
            continue
        for listing in payload.get("listings") or []:
            apply_url = listing.get("apply_url")
            if apply_url:
                urls.add(normalize_apply_url(str(apply_url)))
    return urls


async def _run_scraping(config: AppConfig) -> list[RawListing]:
    """Scrape career pages that have no ATS API, using entry-level URLs."""
    sources = [
        resolve_entry_level_scrape_source(source)
        for source in scrape_only_sources(config)
    ]
    if not sources:
        return []

    from scripts.discover import SCRAPE_CONCURRENCY

    el = config.entry_level_filters
    scraper = GenericScraper(
        keywords_include=el.keywords_include,
        keywords_exclude=el.keywords_exclude,
        role_categories=config.filters.role_categories,
        require_tech_signal=False,
    )
    scraper.set_known_urls(load_known_apply_urls())
    logger.info(
        "Scraping %d scrape-only career pages (concurrency=%d)",
        len(sources),
        SCRAPE_CONCURRENCY,
    )
    results_or_errors = await scraper.scrape_career_pages(sources)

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


async def _safe_source(name: str, coro) -> list[RawListing] | BaseException:
    """Run one discovery source and return listings, or the exception."""
    try:
        result = await coro
        logger.info("Source category %s returned %d listings", name, len(result))
        return result
    except Exception as exc:
        logger.error("Source category %s failed entirely: %s", name, exc)
        return exc


async def discover_entry_level(sources: str = "all") -> list[RawListing]:
    """Discover entry-level jobs and return combined results.

    Order is fixed so fast sources finish before career-page scraping:

    1. GitHub job boards (Simplify New Grad + jobright new-grad)
    2. ATS APIs (Greenhouse, Lever, Ashby, Workday, SmartRecruiters)
    3. Career pages for companies that have no ATS API

    ``sources`` is ``all``, ``github``, ``ats``, or ``scrape``.
    """
    if sources not in {"all", "github", "ats", "scrape"}:
        raise ValueError(f"Unknown discovery sources: {sources}")

    config = load_config()
    filters = _EntryLevelFilters(config)

    logger.info(
        "Starting entry-level discovery (%s) across %d configured sources",
        sources,
        config.total_sources,
    )

    ordered: list[tuple[str, object]] = []
    if sources in {"all", "github"}:
        ordered.append(("GitHub Monitors", _run_github_monitors(config)))
    if sources in {"all", "ats"}:
        ordered.extend([
            ("Greenhouse", _run_greenhouse(config, filters)),
            ("Lever", _run_lever(config, filters)),
            ("Ashby", _run_ashby(config, filters)),
            ("Workday", _run_workday(config, filters)),
            ("SmartRecruiters", _run_smartrecruiters(config, filters)),
        ])
    if sources in {"all", "scrape"}:
        ordered.append(("Scraping", _run_scraping(config)))

    all_listings: list[RawListing] = []
    sources_succeeded = 0
    sources_failed = 0
    for name, coro in ordered:
        result = await _safe_source(name, coro)
        if isinstance(result, BaseException):
            sources_failed += 1
        else:
            all_listings.extend(result)
            sources_succeeded += 1

    for listing in all_listings:
        listing.listing_type = "entry_level"

    logger.info(
        "Entry-level discovery complete: %d total listings from %d/%d source categories",
        len(all_listings), sources_succeeded, sources_succeeded + sources_failed,
    )

    if sources in {"all", "github"}:
        try:
            from scripts.discover_ga_companies import run_ga_company_discovery

            # Log new Georgia names. Do not append scrape targets during the
            # timed run; that grows config.yaml and the next scrape.
            await run_ga_company_discovery(apply=False)
        except Exception:
            logger.exception("GA company discovery failed (non-fatal)")

    if all_listings:
        _save_raw_results(all_listings)
    else:
        logger.warning("No entry-level listings discovered from any source")

    return all_listings


if __name__ == "__main__":
    import argparse

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    parser = argparse.ArgumentParser(description="Entry-level discovery")
    parser.add_argument(
        "--sources",
        choices=["all", "github", "ats", "scrape"],
        default="all",
        help="github = GitHub boards; ats = ATS APIs; scrape = career pages with no API",
    )
    args = parser.parse_args()
    results = asyncio.run(discover_entry_level(sources=args.sources))
    logging.getLogger(__name__).info("Discovered %d raw entry-level listings", len(results))
