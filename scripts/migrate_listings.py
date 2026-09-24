"""One-shot migration: remap categories and drop known-stale listings."""

from __future__ import annotations

import argparse
import logging
from datetime import date, timedelta
from pathlib import Path

from scripts.utils.config import PROJECT_ROOT
from scripts.utils.db_io import load_database, save_database
from scripts.utils.models import normalize_role_category
from scripts.utils.title_filters import is_excluded_role_title


logger = logging.getLogger(__name__)

MAX_AGE_DAYS = 14


def migrate_jobs_file(
    path: Path,
    *,
    max_age_days: int = MAX_AGE_DAYS,
    allow_internships: bool = False,
) -> dict[str, int]:
    """Remap categories, strip senior/manager titles, drop known-stale postings."""
    if not path.exists():
        logger.warning("Missing %s — skipping", path)
        return {"kept": 0, "removed_stale": 0, "removed_senior": 0, "remapped": 0}

    db = load_database(path)
    today = date.today()
    kept = []
    remapped = 0
    removed_stale = 0
    removed_senior = 0

    for listing in db.listings:
        old_cat = listing.category
        listing.category = normalize_role_category(listing.category)
        if listing.category != old_cat:
            remapped += 1

        if is_excluded_role_title(listing.role, allow_internships=allow_internships):
            removed_senior += 1
            continue

        if listing.date_posted is not None:
            age = (today - listing.date_posted).days
            if age > max_age_days:
                removed_stale += 1
                continue

        kept.append(listing)

    db.listings = kept
    db.compute_stats()
    save_database(db, path)
    summary = {
        "kept": len(kept),
        "removed_stale": removed_stale,
        "removed_senior": removed_senior,
        "remapped": remapped,
    }
    logger.info("Migrated %s: %s", path.name, summary)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--max-age-days",
        type=int,
        default=MAX_AGE_DAYS,
        help="Drop listings with known date_posted older than this many days",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)

    data = PROJECT_ROOT / "data"
    # Internship DB may keep intern titles; full-time DB excludes them.
    migrate_jobs_file(
        data / "jobs.json",
        max_age_days=args.max_age_days,
        allow_internships=True,
    )
    migrate_jobs_file(
        data / "entry_level_jobs.json",
        max_age_days=args.max_age_days,
        allow_internships=False,
    )


if __name__ == "__main__":
    main()
