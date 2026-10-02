"""CLI entry point for the Southeast Tech Internships pipeline.

Supports running the full pipeline or individual stages:
    python main.py --full             # Run complete pipeline (default)
    python main.py --discover-only    # Discovery only
    python main.py --readme-only      # Regenerate README only
    python main.py --check-links-only # Link checking only
    python main.py --clean            # Re-filter existing jobs.json
    python main.py                    # Local update and README regeneration
    python main.py --entry-level      # Same local update
"""

import argparse
import asyncio
import logging
import re
import sys
import time

logger = logging.getLogger("internship_pipeline")

EL_JOBS_PATH_NAME = "entry_level_jobs.json"
EL_ARCHIVED_PATH_NAME = "entry_level_archived.json"


def _setup_logging() -> None:
    """Configure root logging to INFO with a timestamped format."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def _run_step(name: str, func: object, is_async: bool = False) -> bool:
    """Execute a single pipeline step with error isolation.

    Args:
        name: Human-readable step name for logging.
        func: Callable to execute (sync or async).
        is_async: Whether func is an async coroutine function.

    Returns:
        True if the step succeeded, False otherwise.
    """
    logger.info("Starting step: %s", name)
    start = time.monotonic()
    try:
        if is_async:
            asyncio.run(func())
        else:
            func()
        elapsed = time.monotonic() - start
        logger.info("Completed step: %s (%.1fs)", name, elapsed)
        return True
    except Exception:
        elapsed = time.monotonic() - start
        logger.exception("Step failed: %s (%.1fs)", name, elapsed)
        return False


def _el_jobs_path():
    from scripts.utils.config import PROJECT_ROOT
    return PROJECT_ROOT / "data" / EL_JOBS_PATH_NAME


def _el_archived_path():
    from scripts.utils.config import PROJECT_ROOT
    return PROJECT_ROOT / "data" / EL_ARCHIVED_PATH_NAME


def _process_community_issues() -> None:
    """Apply open contribution issues when a local GitHub token is configured."""
    from scripts.process_issues import process_issues
    from scripts.utils.config import get_secret

    if not get_secret("GITHUB_TOKEN"):
        logger.info("GITHUB_TOKEN not set — skipping community issue processing")
        return
    asyncio.run(process_issues())


def run_entry_level_pipeline() -> None:
    """Run entry-level discover -> validate -> dedup -> link check -> archive -> README.

    Community issues are applied when GITHUB_TOKEN is set. This command does not
    commit or push.
    """
    from scripts.archive_stale import archive_stale
    from scripts.check_links import check_all_links
    from scripts.deduplicate import deduplicate_all
    from scripts.el_discover import discover_entry_level
    from scripts.el_validate import validate_entry_level
    from scripts.generate_readme import generate_readme

    el_path = _el_jobs_path()
    el_archived = _el_archived_path()

    steps: list[tuple[str, object, bool]] = [
        ("Discover entry-level listings", discover_entry_level, True),
        ("Validate entry-level listings", validate_entry_level, False),
        ("Deduplicate entry-level listings", lambda: deduplicate_all(el_path), False),
        ("Check entry-level link health", lambda: check_all_links(el_path), True),
        (
            "Archive stale entry-level listings",
            lambda: archive_stale(jobs_path=el_path, archived_path=el_archived),
            False,
        ),
        ("Process community submissions", _process_community_issues, False),
        ("Generate README", generate_readme, False),
    ]

    succeeded = 0
    failed = 0
    failed_steps: list[str] = []
    for name, func, is_async in steps:
        if _run_step(name, func, is_async):
            succeeded += 1
        else:
            failed += 1
            failed_steps.append(name)

    logger.info(
        "Entry-level pipeline complete: %d/%d steps succeeded, %d failed",
        succeeded,
        succeeded + failed,
        failed,
    )
    if failed > 0:
        logger.error("Failed entry-level steps: %s", ", ".join(failed_steps))
        sys.exit(1)


def run_full_pipeline() -> None:
    """Run the full-time (entry-level) pipeline and regenerate the README."""
    from scripts.generate_readme import generate_readme

    # Full-time roles only — internship discovery is disabled.
    run_entry_level_pipeline()
    if not _run_step("Generate README", generate_readme, is_async=False):
        sys.exit(1)


def run_discover_only() -> None:
    """Run only the discovery step."""
    from scripts.discover import discover_all

    _run_step("Discover new listings", discover_all, is_async=True)


def run_readme_only() -> None:
    """Run only the README generation step."""
    from scripts.generate_readme import generate_readme

    _run_step("Generate README", generate_readme, is_async=False)


def run_check_links_only() -> None:
    """Run only the link health check step."""
    from scripts.check_links import check_all_links

    _run_step("Check link health", check_all_links, is_async=True)


def run_clean() -> None:
    """Re-filter existing jobs.json and archive inactive-season listings.

    Removes listings whose titles match expanded exclude keywords or whose
    titles don't pass word-boundary intern keyword matching. Moves listings
    whose season is not in project.active_seasons into archived.json.
    """
    import json
    from datetime import datetime, timezone

    from scripts.utils.config import PROJECT_ROOT, get_config
    from scripts.utils.db_io import load_database, save_database
    from scripts.utils.models import JobsDatabase, JobListing

    config = get_config()
    jobs_path = PROJECT_ROOT / "data" / "jobs.json"
    archived_path = PROJECT_ROOT / "data" / "archived.json"
    active_seasons = set(config.project.active_seasons)

    if not jobs_path.exists():
        logger.warning("jobs.json not found — nothing to clean")
        return

    with open(jobs_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    listings = data.get("listings", [])
    original_count = len(listings)

    exclude_keywords = [kw.lower() for kw in config.filters.keywords_exclude]
    include_keywords = [kw.lower() for kw in config.filters.keywords_include]

    cleaned: list[dict] = []
    removed = 0
    for listing in listings:
        title = listing.get("role", "").lower()

        # Check word-boundary include match
        has_include = False
        for kw in include_keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', title):
                has_include = True
                break

        if not has_include:
            logger.info("Removing (no intern keyword): %s — %s", listing.get("company"), listing.get("role"))
            removed += 1
            continue

        # Check exclude keywords (substring match is fine for excludes)
        has_exclude = any(kw in title for kw in exclude_keywords)
        if has_exclude:
            logger.info("Removing (exclude keyword): %s — %s", listing.get("company"), listing.get("role"))
            removed += 1
            continue

        cleaned.append(listing)

    # Backfill industry from config mapping for existing listings
    config_industries = config.company_industries
    industry_updated = 0
    for listing in cleaned:
        current_industry = listing.get("industry", "other")
        if current_industry == "other":
            company = listing.get("company", "")
            mapped = config_industries.get(company)
            if mapped:
                listing["industry"] = mapped
                industry_updated += 1

    if industry_updated:
        logger.info("Backfilled industry for %d listings", industry_updated)

    # Backfill is_faang_plus from centralized big tech list
    from scripts.utils.config import is_big_tech

    faang_updated = 0
    for listing in cleaned:
        if not listing.get("is_faang_plus", False):
            company = listing.get("company", "")
            if is_big_tech(company, config):
                listing["is_faang_plus"] = True
                faang_updated += 1

    if faang_updated:
        logger.info("Backfilled is_faang_plus for %d listings", faang_updated)

    # Re-classify season from title when missing/none
    from scripts.validate import _extract_season_from_text

    season_updated = 0
    for listing in cleaned:
        current_season = listing.get("season", "spring_2027")
        if current_season in ("none", "", None):
            title = listing.get("role", "")
            regex_season, regex_start, regex_end = _extract_season_from_text(title)
            if regex_season:
                listing["season"] = regex_season
                if regex_start and not listing.get("start_date"):
                    listing["start_date"] = regex_start
                if regex_end and not listing.get("end_date"):
                    listing["end_date"] = regex_end
                season_updated += 1

    if season_updated:
        logger.info("Backfilled season for %d listings", season_updated)

    # Backfill preferred_class_years / graduate_friendly from title text
    from scripts.validate import _extract_class_years_from_text as _extract_cy

    class_year_updated = 0
    for listing in cleaned:
        if not listing.get("preferred_class_years"):
            title = listing.get("role", "")
            years = _extract_cy(title)
            if years:
                listing["preferred_class_years"] = years
                class_year_updated += 1
        years = listing.get("preferred_class_years") or []
        if listing.get("requires_advanced_degree") or any(y in ("masters", "phd") for y in years):
            listing["graduate_friendly"] = True

    if class_year_updated:
        logger.info("Backfilled preferred_class_years for %d listings", class_year_updated)

    # Archive listings whose season is explicitly set and not in active_seasons.
    # Missing / "none" seasons are assigned the primary active season instead.
    keep: list[dict] = []
    to_archive: list[dict] = []
    default_season = (
        "spring_2027"
        if "spring_2027" in active_seasons
        else (sorted(active_seasons)[0] if active_seasons else "spring_2027")
    )
    for listing in cleaned:
        season = listing.get("season") or ""
        if not season or season == "none":
            listing["season"] = default_season
            keep.append(listing)
        elif season not in active_seasons:
            logger.info(
                "Archiving inactive season (%s): %s — %s",
                season, listing.get("company"), listing.get("role"),
            )
            to_archive.append(listing)
        else:
            keep.append(listing)

    # Archive dropped-domain / dropped-category listings
    from scripts.validate import (
        DROPPED_CATEGORIES,
        _is_dropped_domain_title,
        _map_category,
    )

    still_keep: list[dict] = []
    dropped_archived = 0
    for listing in keep:
        title = listing.get("role", "")
        category_raw = listing.get("category", "other")
        try:
            category = _map_category(str(category_raw))
        except Exception:
            category = None
        if _is_dropped_domain_title(title) or (
            category is not None and category in DROPPED_CATEGORIES
        ):
            logger.info(
                "Archiving dropped domain/category: %s — %s [%s]",
                listing.get("company"), title, category_raw,
            )
            to_archive.append(listing)
            dropped_archived += 1
        else:
            still_keep.append(listing)
    keep = still_keep

    if to_archive:
        if archived_path.exists():
            archived_db = load_database(archived_path)
        else:
            archived_db = JobsDatabase(
                listings=[],
                last_updated=datetime.now(timezone.utc),
                total_open=0,
            )
        for item in to_archive:
            try:
                archived_db.listings.append(JobListing.model_validate(item))
            except Exception as exc:
                logger.warning("Could not archive listing %s: %s", item.get("id"), exc)
        save_database(archived_db, archived_path)
        logger.info(
            "Archived %d listings to %s (%d wrong season / dropped domain)",
            len(to_archive), archived_path, dropped_archived,
        )

    data["listings"] = keep
    data["last_updated"] = datetime.now(timezone.utc).isoformat()
    data["total_open"] = len([x for x in keep if x.get("status") == "open"])

    tmp_path = jobs_path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    tmp_path.replace(jobs_path)

    logger.info(
        "Clean complete: %d -> %d listings (%d removed by filters, %d archived)",
        original_count,
        len(keep),
        removed,
        len(to_archive),
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        argv: Argument list (defaults to sys.argv[1:]).

    Returns:
        Parsed namespace with the selected mode.
    """
    parser = argparse.ArgumentParser(
        description="Southeast Tech Internships — automated pipeline",
    )

    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--full",
        action="store_true",
        help="Run the complete pipeline (default)",
    )
    group.add_argument(
        "--discover-only",
        action="store_true",
        help="Run only the discovery step",
    )
    group.add_argument(
        "--readme-only",
        action="store_true",
        help="Regenerate README.md from current data",
    )
    group.add_argument(
        "--check-links-only",
        action="store_true",
        help="Run only the link health checker",
    )
    group.add_argument(
        "--clean",
        action="store_true",
        help="Re-filter existing jobs.json and archive inactive-season listings",
    )
    group.add_argument(
        "--entry-level",
        action="store_true",
        help="Run the entry-level discovery and validation pipeline",
    )

    return parser.parse_args(argv)


def _commit_and_push() -> None:
    """Commit board files and push them to the Southeast repo."""
    import json
    import subprocess
    from scripts.utils.config import PROJECT_ROOT

    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", *args],
            cwd=PROJECT_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

    added = git("add", "data/", "README.md")
    if added.returncode != 0:
        logger.error("git add failed: %s", added.stderr.strip())
        sys.exit(added.returncode)
    staged = git("diff", "--staged", "--quiet")
    if staged.returncode == 0:
        logger.info("No board changes to commit")
        return
    jobs_path = PROJECT_ROOT / "data" / "entry_level_jobs.json"
    open_count = 0
    if jobs_path.exists():
        data = json.loads(jobs_path.read_text(encoding="utf-8"))
        open_count = len([j for j in data.get("listings", []) if j.get("status") == "open"])
    message = f"Update listings — {open_count} open full-time roles"
    committed = git("commit", "-m", message)
    if committed.returncode != 0:
        logger.error("git commit failed: %s", committed.stderr.strip())
        sys.exit(committed.returncode)
    pushed = git("push")
    if pushed.returncode != 0:
        logger.error("git push failed: %s", pushed.stderr.strip())
        sys.exit(pushed.returncode)
    logger.info("Committed and pushed board update")


def main(argv: list[str] | None = None) -> bool:
    """Entry point that dispatches to the selected pipeline mode.

    Args:
        argv: Argument list (defaults to sys.argv[1:]).

    Returns:
        True when this run should commit and push the board files.
    """
    _setup_logging()
    args = parse_args(argv)

    if args.discover_only:
        run_discover_only()
        return False
    if args.readme_only:
        run_readme_only()
        return False
    if args.check_links_only:
        run_check_links_only()
        return False
    if args.clean:
        run_clean()
        return False
    if args.entry_level:
        run_entry_level_pipeline()
        return True
    # Default to full pipeline (covers --full and no args)
    run_full_pipeline()
    return True


if __name__ == "__main__":
    if main():
        _commit_and_push()
