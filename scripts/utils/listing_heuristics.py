"""Deterministic listing metadata from title, location, and description."""

from __future__ import annotations

import re
from typing import Any, Optional

from scripts.utils.config import AppConfig, get_config
from scripts.utils.models import RawListing
from scripts.utils.title_filters import (
    exceeds_max_yoe,
    is_internship_title,
    max_years_required,
)

_NEW_GRAD_RE = re.compile(
    r"\b(?:new[- ]?grad(?:uate)?|university|early[- ]career|entry[- ]level|"
    r"campus|rotational)\b",
    re.IGNORECASE,
)
_SWE2_RE = re.compile(
    r"(?:\bii\b|\bswe\s*2\b|engineer\s*ii\b|developer\s*ii\b)",
    re.IGNORECASE,
)
_SWE1_RE = re.compile(
    r"(?:\bi\b|\bswe\s*1\b|engineer\s*i\b|developer\s*i\b|\bjunior\b)",
    re.IGNORECASE,
)

_REMOTE_RE = re.compile(
    r"\b(?:remote|work[- ]from[- ]home|wfh|hybrid)\b",
    re.IGNORECASE,
)
_SPONSORS_RE = re.compile(
    r"(?:visa\s+sponsorship|sponsors?\s+visas?|h-?1b|immigration\s+support|"
    r"international\s+candidates?\s+welcome)",
    re.IGNORECASE,
)
_NO_SPONSOR_RE = re.compile(
    r"(?:no\s+visa\s+sponsorship|does\s+not\s+sponsor|cannot\s+sponsor|"
    r"without\s+sponsorship)",
    re.IGNORECASE,
)
_CITIZENSHIP_RE = re.compile(
    r"(?:u\.?s\.?\s+citizenship|us\s+citizen|permanent\s+resident|"
    r"green\s+card|security\s+clearance)",
    re.IGNORECASE,
)
_ADVANCED_DEGREE_RE = re.compile(
    r"\b(?:ph\.?d|doctorate|master'?s\s+required|ms\s+required)\b",
    re.IGNORECASE,
)

_TECH_KEYWORDS = [
    "python",
    "java",
    "javascript",
    "typescript",
    "react",
    "node",
    "golang",
    "rust",
    "kotlin",
    "swift",
    "ruby",
    "sql",
    "aws",
    "gcp",
    "azure",
    "kubernetes",
    "docker",
    "tensorflow",
    "pytorch",
]


def _infer_category_from_title(
    title: str, role_categories: dict[str, list[str]]
) -> str:
    """Infer category key from title keywords (mirrors validate helper)."""
    title_lower = title.lower()
    for category, keywords in role_categories.items():
        for keyword in keywords:
            if keyword.lower() in title_lower:
                return category
    return "other"


def infer_seniority_from_title(title: str) -> str:
    """Infer display seniority token from a job title."""
    if not title:
        return "new_grad"
    if _NEW_GRAD_RE.search(title):
        return "new_grad"
    if _SWE2_RE.search(title):
        return "swe2"
    if _SWE1_RE.search(title):
        return "swe1"
    return "new_grad"


def _infer_sponsorship(description: str) -> str:
    if not description:
        return "unknown"
    if _CITIZENSHIP_RE.search(description):
        return "us_citizenship"
    if _NO_SPONSOR_RE.search(description):
        return "no_sponsorship"
    if _SPONSORS_RE.search(description):
        return "sponsors"
    return "unknown"


def _infer_tech_stack(description: str) -> list[str]:
    if not description:
        return []
    lower = description.lower()
    found: list[str] = []
    for kw in _TECH_KEYWORDS:
        if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", lower):
            label = "Go" if kw == "golang" else kw
            found.append(label)
    seen: set[str] = set()
    out: list[str] = []
    for item in found:
        key = item.lower()
        if key not in seen:
            seen.add(key)
            out.append(item if item[0].isupper() else item.capitalize())
    return out


def build_listing_metadata(
    raw: RawListing,
    config: Optional[AppConfig] = None,
) -> dict[str, Any]:
    """Build validation metadata from title/description without AI."""
    if config is None:
        config = get_config()

    title = raw.title or ""
    description = getattr(raw, "description", "") or ""
    try:
        role_categories = config.filters.role_categories or {}
    except Exception:
        role_categories = {}

    try:
        industry = (config.company_industries or {}).get(raw.company, "other")
    except Exception:
        industry = "other"

    is_intern = is_internship_title(title) or bool(
        description and is_internship_title(description)
    )
    too_senior = exceeds_max_yoe(title, description)
    years = max_years_required(f"{title}\n{description}")

    category = _infer_category_from_title(title, role_categories)
    seniority = infer_seniority_from_title(title)
    if too_senior:
        seniority = "senior"

    sponsorship = _infer_sponsorship(description)
    remote = bool(description and _REMOTE_RE.search(description))
    open_intl = sponsorship == "sponsors" or (
        bool(description)
        and not _CITIZENSHIP_RE.search(description)
        and not _NO_SPONSOR_RE.search(description)
    )

    return {
        "is_internship": is_intern,
        "is_entry_level": (not is_intern) and (not too_senior),
        "seniority": seniority,
        "max_years_required": years,
        "category": category,
        "locations": [],
        "sponsorship": sponsorship,
        "requires_advanced_degree": bool(
            description and _ADVANCED_DEGREE_RE.search(description)
        ),
        "remote_friendly": remote,
        "open_to_international": open_intl and sponsorship != "us_citizenship",
        "tech_stack": _infer_tech_stack(description),
        "industry": industry,
        "confidence": 1.0,
        "season": "none",
    }
