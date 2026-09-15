"""Additive importer for Atlanta Top 500 tech companies.

Loads data/atlanta_top_500.json, compares against companies already present in
config.yaml, and appends ONLY missing companies as scrape_sources (or known ATS
boards when explicitly mapped). Never removes or rewrites existing sources.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from pathlib import Path
from typing import Any

import yaml

from scripts.utils.config import PROJECT_ROOT

logger = logging.getLogger(__name__)

SEED_PATH = PROJECT_ROOT / "data" / "atlanta_top_500.json"
CONFIG_PATH = PROJECT_ROOT / "config.yaml"
CAREERS_MAP_PATH = PROJECT_ROOT / "data" / "atlanta_careers_urls.json"

# Canonical aliases so Excel names match config names.
NAME_ALIASES: dict[str, str] = {
    "alphabet": "google",
    "meta platforms": "meta",
    "the home depot": "home depot",
    "automatic data processing": "adp",
    "mailchimp": "mailchimp (intuit)",
    "block": "block (square)",
    "ncr": "ncr voyix",
    "tata consultancy services": "tcs",
}


def normalize_company_name(name: str) -> str:
    """Normalize a company name for fuzzy membership checks."""
    s = (name or "").lower().strip()
    s = NAME_ALIASES.get(s, s)
    for old, new in (
        ("the ", ""),
        (" & ", " and "),
        ("platforms", ""),
        (",", ""),
        (".", ""),
        ("'", ""),
        (" inc", ""),
        (" incorporated", ""),
        (" corporation", ""),
        (" corp", ""),
        (" company", ""),
        (" ltd", ""),
        (" limited", ""),
        (" plc", ""),
        (" co", ""),
    ):
        s = s.replace(old, new)
    return re.sub(r"\s+", " ", s).strip()


def load_seed(path: Path = SEED_PATH) -> dict[str, Any]:
    """Load the Atlanta Top 500 seed JSON."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_config_dict(path: Path = CONFIG_PATH) -> dict[str, Any]:
    """Load config.yaml as a raw dict (additive edits only)."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def tracked_company_names(config: dict[str, Any]) -> set[str]:
    """Return normalized names already present in any discovery channel."""
    names: set[str] = set()
    for key in (
        "greenhouse_boards",
        "lever_boards",
        "ashby_boards",
        "workday_boards",
        "smartrecruiters_boards",
        "scrape_sources",
    ):
        for item in config.get(key) or []:
            company = (item or {}).get("company") or ""
            if company:
                names.add(normalize_company_name(company))
    return names


def excluded_company_names(config: dict[str, Any]) -> set[str]:
    """Return normalized exclude_companies from filters."""
    filters = config.get("filters") or {}
    return {normalize_company_name(x) for x in (filters.get("exclude_companies") or [])}


def _name_matches(candidate: str, known: set[str]) -> bool:
    """Return True if candidate is already tracked (exact or containment)."""
    n = normalize_company_name(candidate)
    if n in known:
        return True
    for k in known:
        if len(n) >= 4 and len(k) >= 4 and (n in k or k in n):
            return True
    return False


def classify_seed_companies(
    seed: dict[str, Any],
    config: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Split seed companies into already_tracked / excluded / missing."""
    known = tracked_company_names(config)
    excluded = excluded_company_names(config)

    already: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []

    for company in seed.get("companies") or []:
        name = company.get("company") or ""
        n = normalize_company_name(name)
        if _name_matches(name, known):
            already.append(company)
        elif n in excluded or any(e and (e in n or n in e) for e in excluded):
            skipped.append(company)
        else:
            missing.append(company)

    return {
        "already_tracked": already,
        "excluded": skipped,
        "missing": missing,
    }


def load_careers_map(path: Path = CAREERS_MAP_PATH) -> dict[str, dict[str, Any]]:
    """Load optional company -> careers URL map (keys are display names)."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("companies") or data


def resolve_scrape_source(
    company: dict[str, Any],
    careers_map: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Build a scrape_sources entry for a missing company, or None if unresolved."""
    name = company["company"]
    mapped = careers_map.get(name) or careers_map.get(normalize_company_name(name))
    if not mapped:
        # Try case-insensitive key match
        lower_map = {k.lower(): v for k, v in careers_map.items()}
        mapped = lower_map.get(name.lower())
    if not mapped or not mapped.get("url"):
        return None

    entry: dict[str, Any] = {
        "company": name,
        "url": mapped["url"],
        "is_faang_plus": bool(mapped.get("is_faang_plus", False)),
    }
    if mapped.get("entry_level_url"):
        entry["entry_level_url"] = mapped["entry_level_url"]
    return entry


def tier_sort_key(company: dict[str, Any]) -> tuple[int, int, int]:
    """Sort missing companies: Top100+High first, then High, then Medium."""
    top = 0 if company.get("top_100") else 1
    evidence = 0 if (company.get("evidence_level") or "").startswith("High") else 1
    rank = int(company.get("rank") or 9999)
    return (top, evidence, rank)


def build_append_sources(
    missing: list[dict[str, Any]],
    careers_map: dict[str, dict[str, Any]],
    *,
    tiers: str = "all",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (resolved scrape sources, unresolved companies).

    tiers:
      - 'a': Top 100 or High evidence
      - 'b': remaining High evidence (same as High when a already done)
      - 'c': Medium evidence
      - 'all': everything
    """
    selected: list[dict[str, Any]] = []
    for company in sorted(missing, key=tier_sort_key):
        evidence = company.get("evidence_level") or ""
        is_high = evidence.startswith("High")
        is_top = bool(company.get("top_100"))
        if tiers == "a" and not (is_top or is_high):
            continue
        if tiers == "b" and not is_high:
            continue
        if tiers == "c" and is_high:
            continue
        selected.append(company)

    resolved: list[dict[str, Any]] = []
    unresolved: list[dict[str, Any]] = []
    for company in selected:
        entry = resolve_scrape_source(company, careers_map)
        if entry:
            resolved.append(entry)
        else:
            unresolved.append(company)
    return resolved, unresolved


def append_scrape_sources(
    config_path: Path,
    new_sources: list[dict[str, Any]],
) -> int:
    """Append scrape sources to config.yaml without removing existing entries.

    Returns number of sources actually appended (skips duplicate company names).
    """
    if not new_sources:
        return 0

    text = config_path.read_text(encoding="utf-8")
    config = yaml.safe_load(text)
    existing = {
        normalize_company_name(s.get("company", ""))
        for s in (config.get("scrape_sources") or [])
    }

    to_add = [
        s for s in new_sources
        if normalize_company_name(s["company"]) not in existing
    ]
    if not to_add:
        return 0

    # Insert before github_monitors: block to keep scrape_sources contiguous.
    marker = "\ngithub_monitors:\n"
    if marker not in text:
        raise RuntimeError("Could not find github_monitors marker in config.yaml")

    lines = []
    for source in to_add:
        company = source["company"]
        # Quote company names that would break YAML plain scalars.
        if any(ch in company for ch in (":", "#", "{", "}", "[", "]", ",", "&", "*", "!", "|", ">", "'", '"', "%", "@", "`")):
            company_yaml = json.dumps(company)
        else:
            company_yaml = company
        lines.append(f"- company: {company_yaml}")
        lines.append(f"  url: {source['url']}")
        if source.get("entry_level_url"):
            lines.append(f"  entry_level_url: {source['entry_level_url']}")
        faang = "true" if source.get("is_faang_plus") else "false"
        lines.append(f"  is_faang_plus: {faang}")
    block = "\n".join(lines) + "\n"

    text = text.replace(marker, "\n" + block + marker.lstrip("\n"), 1)
    config_path.write_text(text, encoding="utf-8")
    return len(to_add)


def gap_report(
    seed: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    careers_map: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a structured gap report for the Atlanta Top 500 seed."""
    seed = seed or load_seed()
    config = config or load_config_dict()
    careers_map = careers_map if careers_map is not None else load_careers_map()
    classified = classify_seed_companies(seed, config)
    resolved, unresolved = build_append_sources(
        classified["missing"], careers_map, tiers="all",
    )
    return {
        "seed_count": seed.get("count", len(seed.get("companies") or [])),
        "already_tracked": len(classified["already_tracked"]),
        "excluded": len(classified["excluded"]),
        "excluded_names": [c["company"] for c in classified["excluded"]],
        "missing": len(classified["missing"]),
        "resolvable": len(resolved),
        "unresolved": len(unresolved),
        "unresolved_names": [c["company"] for c in unresolved[:50]],
        "projected_unique_companies": (
            len(tracked_company_names(config)) + len(classified["missing"])
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--report",
        action="store_true",
        help="Print gap report only (no config changes)",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Append resolvable missing companies to config.yaml scrape_sources",
    )
    parser.add_argument(
        "--tiers",
        choices=("a", "b", "c", "all"),
        default="all",
        help="Which evidence tiers to append when using --apply",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    seed = load_seed()
    config = load_config_dict()
    careers_map = load_careers_map()
    classified = classify_seed_companies(seed, config)
    report = gap_report(seed, config, careers_map)
    print(json.dumps(report, indent=2))

    if args.report and not args.apply:
        return 0

    if not args.apply:
        logger.info("Dry run only. Re-run with --apply to append sources.")
        return 0

    resolved, unresolved = build_append_sources(
        classified["missing"], careers_map, tiers=args.tiers,
    )
    added = append_scrape_sources(CONFIG_PATH, resolved)
    logger.info(
        "Appended %d scrape sources (tiers=%s). Unresolved in selection: %d",
        added,
        args.tiers,
        len(unresolved),
    )
    if unresolved:
        logger.info(
            "Unresolved examples: %s",
            ", ".join(c["company"] for c in unresolved[:20]),
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
