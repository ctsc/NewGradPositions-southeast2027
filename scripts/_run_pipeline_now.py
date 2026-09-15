"""Run the full discovery pipeline in CI order (entry-level first)."""

from __future__ import annotations

import asyncio
import logging
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_PATH = LOG_DIR / f"pipeline_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
(LOG_DIR / "pipeline_latest.txt").write_text(str(LOG_PATH), encoding="utf-8")


def _setup_logging() -> None:
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    # File only — StreamHandler can block the asyncio loop when the pipe fills.
    file_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(fmt)
    root.handlers.clear()
    root.addHandler(file_handler)
    print(f"Pipeline log: {LOG_PATH}", flush=True)


def _run(name: str, fn) -> bool:
    log = logging.getLogger("pipeline")
    log.info("==== START %s ====", name)
    start = time.monotonic()
    try:
        result = fn()
        if asyncio.iscoroutine(result):
            asyncio.run(result)
        elapsed = time.monotonic() - start
        log.info("==== OK %s (%.1fs) ====", name, elapsed)
        return True
    except SystemExit as exc:
        elapsed = time.monotonic() - start
        code = exc.code if isinstance(exc.code, int) else 1
        if code:
            log.error("==== FAIL %s exit=%s (%.1fs) ====", name, code, elapsed)
            return False
        log.info("==== OK %s (%.1fs) ====", name, elapsed)
        return True
    except Exception:
        elapsed = time.monotonic() - start
        log.error("==== FAIL %s (%.1fs) ====\n%s", name, elapsed, traceback.format_exc())
        return False


def main() -> int:
    _setup_logging()
    log = logging.getLogger("pipeline")
    log.info("Pipeline log: %s", LOG_PATH)
    log.info("Started at %s", datetime.now(timezone.utc).isoformat())

    from scripts.archive_stale import archive_stale
    from scripts.check_links import check_all_links
    from scripts.deduplicate import deduplicate_all
    from scripts.discover import discover_all
    from scripts.el_discover import discover_entry_level
    from scripts.el_validate import validate_entry_level
    from scripts.generate_readme import generate_readme
    from scripts.utils.config import PROJECT_ROOT
    from scripts.validate import validate_all

    el_jobs = PROJECT_ROOT / "data" / "entry_level_jobs.json"
    el_archived = PROJECT_ROOT / "data" / "entry_level_archived.json"

    steps = [
        ("el_discover", lambda: discover_entry_level()),
        ("el_validate", validate_entry_level),
        ("el_dedup", lambda: deduplicate_all(el_jobs)),
        ("el_links", lambda: check_all_links(el_jobs)),
        (
            "el_archive",
            lambda: archive_stale(jobs_path=el_jobs, archived_path=el_archived),
        ),
        ("readme_after_el", generate_readme),
        ("intern_discover", lambda: discover_all()),
        ("intern_validate", validate_all),
        ("intern_dedup", deduplicate_all),
        ("intern_links", lambda: check_all_links()),
        ("intern_archive", archive_stale),
        ("readme_final", generate_readme),
    ]

    failed: list[str] = []
    for name, fn in steps:
        if not _run(name, fn):
            failed.append(name)
            log.warning("Continuing after failure: %s", name)

    log.info("PIPELINE_COMPLETE failed=%s", failed or "none")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
