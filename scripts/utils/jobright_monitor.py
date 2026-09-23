"""Dedicated parser for jobright-ai new-grad README tables.

Expected columns: Company | Job Title | Location | Work Model | Date Posted
Continuation rows use a leading ↳ in the company cell.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from bs4 import BeautifulSoup

from scripts.utils.posting_age import parse_month_day_date, parse_simplify_age

logger = logging.getLogger(__name__)

_GEORGIA_STATE = re.compile(r"(?:,\s*ga\b|\bgeorgia\b)", re.IGNORECASE)
_GEORGIA_CITIES = (
    "atlanta",
    "alpharetta",
    "marietta",
    "savannah",
    "augusta",
    "roswell",
    "sandy springs",
    "johns creek",
    "kennesaw",
    "lawrenceville",
    "duluth",
    "peachtree",
    "decatur",
    "athens",
    "columbus",
    "macon",
    "warner robins",
)


def is_georgia_location(location: str) -> bool:
    """Return True if a location string indicates Georgia."""
    if not location:
        return False
    loc = location.lower()
    if _GEORGIA_STATE.search(loc):
        return True
    return any(city in loc for city in _GEORGIA_CITIES)


def _strip_markup(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _extract_link(cell) -> tuple[str, str]:
    """Return (display_text, href) from a BeautifulSoup cell."""
    anchor = cell.find("a") if cell is not None else None
    if anchor is not None:
        text = _strip_markup(anchor.get_text(" ", strip=True))
        href = (anchor.get("href") or "").strip()
        return text, href
    return _strip_markup(cell.get_text(" ", strip=True) if cell else ""), ""


def parse_jobright_readme(content: str) -> list[dict[str, Any]]:
    """Parse jobright README HTML/markdown tables into entry dicts.

    Each dict has: company, role, location, url, date_posted, work_model.
    """
    entries: list[dict[str, Any]] = []
    soup = BeautifulSoup(content, "lxml")
    tables = soup.find_all("table")
    last_company = ""

    for table in tables:
        rows = table.find_all("tr")
        if not rows:
            continue
        # Detect header
        header_cells = [c.get_text(" ", strip=True).lower() for c in rows[0].find_all(["th", "td"])]
        header_joined = " | ".join(header_cells)
        if "job title" not in header_joined and "date posted" not in header_joined:
            # Still try if it looks like company/role/location
            if "company" not in header_joined:
                continue
        body_rows = rows[1:] if header_cells else rows

        for row in body_rows:
            cells = row.find_all(["td", "th"])
            if len(cells) < 3:
                continue
            company_text, company_url = _extract_link(cells[0])
            role_text, role_url = _extract_link(cells[1])
            location = _strip_markup(cells[2].get_text(" ", strip=True))
            work_model = ""
            date_posted = ""
            if len(cells) >= 5:
                work_model = _strip_markup(cells[3].get_text(" ", strip=True))
                date_posted = _strip_markup(cells[4].get_text(" ", strip=True))
            elif len(cells) >= 4:
                date_posted = _strip_markup(cells[3].get_text(" ", strip=True))

            if company_text.startswith("↳") or company_text == "↳":
                company_text = last_company
            elif company_text:
                last_company = company_text
            else:
                company_text = last_company

            apply_url = role_url or company_url
            if not company_text or not role_text or not apply_url:
                continue

            entries.append(
                {
                    "company": company_text,
                    "role": role_text,
                    "location": location or "Unknown",
                    "url": apply_url,
                    "date_posted": date_posted,
                    "work_model": work_model,
                    "age": date_posted,
                }
            )

    if entries:
        return entries

    # Fallback: markdown pipe tables
    return _parse_jobright_markdown_pipes(content)


def _parse_jobright_markdown_pipes(content: str) -> list[dict[str, Any]]:
    """Parse markdown pipe tables when HTML tables are absent."""
    entries: list[dict[str, Any]] = []
    last_company = ""
    link_re = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

    for line in content.splitlines():
        if not line.strip().startswith("|"):
            continue
        if re.match(r"^\|\s*-+", line.strip()):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3:
            continue
        header_probe = " ".join(cells).lower()
        if "company" in header_probe and "job title" in header_probe:
            continue

        company_m = link_re.search(cells[0])
        role_m = link_re.search(cells[1])
        company_text = company_m.group(1) if company_m else re.sub(r"[*_`]", "", cells[0]).strip()
        role_text = role_m.group(1) if role_m else re.sub(r"[*_`]", "", cells[1]).strip()
        apply_url = (role_m.group(2) if role_m else "") or (company_m.group(2) if company_m else "")
        location = re.sub(r"[*_`]", "", cells[2]).strip()
        date_posted = re.sub(r"[*_`]", "", cells[4] if len(cells) >= 5 else (cells[3] if len(cells) >= 4 else "")).strip()

        if company_text.startswith("↳") or company_text == "↳":
            company_text = last_company
        elif company_text:
            last_company = company_text
        else:
            company_text = last_company

        if not company_text or not role_text or not apply_url:
            continue

        entries.append(
            {
                "company": company_text,
                "role": role_text,
                "location": location or "Unknown",
                "url": apply_url,
                "date_posted": date_posted,
                "work_model": "",
                "age": date_posted,
            }
        )
    return entries


def filter_georgia_entries(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Keep only Georgia-located jobright entries."""
    return [e for e in entries if is_georgia_location(e.get("location", ""))]


def jobright_raw_meta(entry: dict[str, Any], repo: str, branch: str) -> dict[str, Any]:
    """Build raw_data metadata for age filtering and date_posted extraction."""
    meta: dict[str, Any] = {
        "source_repo": repo,
        "branch": branch,
        "date_posted": entry.get("date_posted", ""),
        "age": entry.get("date_posted", ""),
        "work_model": entry.get("work_model", ""),
    }
    # If parse_month_day_date works, extract_posted_at will use date_posted key.
    # Also set age_days when possible for is_within_max_age.
    posted = parse_month_day_date(entry.get("date_posted", "") or "")
    if posted is not None:
        from datetime import datetime, timezone

        age_days = (datetime.now(timezone.utc) - posted).days
        meta["age_days"] = max(0, age_days)
    else:
        age_days = parse_simplify_age(entry.get("age", "") or "")
        if age_days is not None:
            meta["age_days"] = age_days
    return meta


def is_jobright_repo(repo: str) -> bool:
    """Return True if this monitor targets the jobright-ai new-grad board."""
    return "jobright-ai" in (repo or "").lower()
