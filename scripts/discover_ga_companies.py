"""Discover Georgia companies from tracked GitHub job-board READMEs.

Scans monitored board tables for Georgia locations, diffs against companies
already in config.yaml, and appends resolvable careers URLs as scrape_sources.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

import httpx

from scripts.import_atlanta_companies import (
    CAREERS_MAP_PATH,
    CONFIG_PATH,
    append_scrape_sources,
    excluded_company_names,
    load_config_dict,
    normalize_company_name,
    resolve_scrape_source,
    tracked_company_names,
)
from scripts.utils.config import PROJECT_ROOT, get_config
from scripts.utils.jobright_monitor import is_georgia_location, parse_jobright_readme
from scripts.utils.scraper import USER_AGENT, _parse_readme_table

logger = logging.getLogger(__name__)

STATE_PATH = PROJECT_ROOT / "data" / "ga_company_discovery_state.json"


def _load_state(path: Path = STATE_PATH) -> dict[str, Any]:
    if not path.exists():
        return {"seen_unresolved": [], "added": []}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {
            "seen_unresolved": list(data.get("seen_unresolved") or []),
            "added": list(data.get("added") or []),
        }
    except (OSError, json.JSONDecodeError):
        return {"seen_unresolved": [], "added": []}


def _save_state(state: dict[str, Any], path: Path = STATE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def _company_from_entry(entry: dict[str, Any]) -> tuple[str, str]:
    company = (entry.get("company") or "").strip()
    location = (entry.get("location") or "").strip()
    return company, location


def extract_georgia_companies_from_entries(
    entries: list[dict[str, Any]],
) -> list[str]:
    """Unique company names whose rows are Georgia-located."""
    found: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        company, location = _company_from_entry(entry)
        if not company or company.startswith("↳"):
            continue
        if not is_georgia_location(location):
            continue
        key = normalize_company_name(company)
        if key in seen:
            continue
        seen.add(key)
        found.append(company)
    return found


async def fetch_readme(repo: str, branch: str, file: str) -> str:
    """Fetch raw README content from GitHub."""
    raw_url = f"https://raw.githubusercontent.com/{repo}/{branch}/{file}"
    async with httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=20.0,
        follow_redirects=True,
    ) as client:
        resp = await client.get(raw_url)
        resp.raise_for_status()
        return resp.text


def parse_board_entries(content: str, repo: str) -> list[dict[str, Any]]:
    """Parse a board README into company/role/location entries."""
    if "jobright-ai" in repo.lower():
        return parse_jobright_readme(content)
    return _parse_readme_table(content, repo)


def _load_careers_map(path: Path = CAREERS_MAP_PATH) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {}


def discover_ga_companies_from_content(
    content: str,
    repo: str,
    *,
    config_path: Path = CONFIG_PATH,
    state_path: Path = STATE_PATH,
    apply: bool = True,
) -> dict[str, Any]:
    """Scan README content for new Georgia companies and optionally append them.

    Returns a summary dict with keys: found, already_tracked, unresolved, added.
    """
    entries = parse_board_entries(content, repo)
    companies = extract_georgia_companies_from_entries(entries)
    config = load_config_dict(config_path)
    tracked = tracked_company_names(config)
    excluded = excluded_company_names(config)
    careers_map = _load_careers_map()
    state = _load_state(state_path)
    seen_unresolved = {normalize_company_name(x) for x in state["seen_unresolved"]}

    already: list[str] = []
    unresolved: list[str] = []
    to_append: list[dict[str, Any]] = []

    for company in companies:
        key = normalize_company_name(company)
        if key in tracked or key in excluded:
            already.append(company)
            continue
        entry = resolve_scrape_source({"company": company}, careers_map)
        if not entry:
            if key not in seen_unresolved:
                unresolved.append(company)
                state["seen_unresolved"].append(company)
            continue
        to_append.append(entry)

    added: list[str] = []
    if apply and to_append:
        n = append_scrape_sources(config_path, to_append)
        # append returns count; collect names that are now tracked
        if n:
            refreshed = tracked_company_names(load_config_dict(config_path))
            for entry in to_append:
                name = entry["company"]
                if normalize_company_name(name) in refreshed:
                    added.append(name)
                    if name not in state["added"]:
                        state["added"].append(name)

    _save_state(state, state_path)
    summary = {
        "repo": repo,
        "found": companies,
        "already_tracked": already,
        "unresolved": unresolved,
        "added": added,
    }
    logger.info(
        "GA company discovery (%s): %d GA companies, %d tracked, %d unresolved, %d added",
        repo,
        len(companies),
        len(already),
        len(unresolved),
        len(added),
    )
    for name in unresolved:
        logger.info("GA company needs careers URL (manual): %s", name)
    return summary


async def run_ga_company_discovery(*, apply: bool = True) -> list[dict[str, Any]]:
    """Run Georgia company discovery across all configured GitHub monitors."""
    config = get_config()
    monitors = list(config.github_monitors or []) + list(
        config.entry_level_github_monitors or []
    )
    summaries: list[dict[str, Any]] = []
    seen_repos: set[str] = set()
    for monitor in monitors:
        if monitor.repo in seen_repos:
            continue
        seen_repos.add(monitor.repo)
        try:
            content = await fetch_readme(monitor.repo, monitor.branch, monitor.file)
        except Exception:
            logger.exception("Failed fetching README for GA discovery: %s", monitor.repo)
            continue
        summaries.append(
            discover_ga_companies_from_content(
                content, monitor.repo, apply=apply
            )
        )
    return summaries


def main() -> None:
    import asyncio

    logging.basicConfig(level=logging.INFO)
    summaries = asyncio.run(run_ga_company_discovery(apply=True))
    print(json.dumps(summaries, indent=2))


if __name__ == "__main__":
    main()
