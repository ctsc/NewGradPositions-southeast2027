"""Shared title include/exclude helpers for ATS and scrape discovery."""

from __future__ import annotations

import re

# Seniority markers that mean the role is not new-grad / early-career.
_SENIORITY_RE = re.compile(
    # Sr / S.R / Sr. / SrAssc / SrAssoc glued forms
    r"(?:^|[^a-z0-9])(?:sr|s\.r)(?:\.|[a-z]|\b)|"
    r"\bsenior\b|\bstaff\b|\bprincipal\b|\bdirector\b",
    re.IGNORECASE,
)

# Allowed manager titles (product / program / project family only).
_ALLOWED_MANAGER_RE = re.compile(
    r"(?:"
    r"(?:associate\s+)?(?:product|program|project)\s+manager|"
    r"technical\s+program\s+manager|"
    r"technical\s+project\s+manager|"
    r"\b(?:apm|tpm)\b"
    r")",
    re.IGNORECASE,
)

_MANAGER_RE = re.compile(r"\bmanagers?\b", re.IGNORECASE)

_VP_RE = re.compile(
    r"\b(?:vp|v\.p\.|vice\s+president)\b",
    re.IGNORECASE,
)

_TECHNICIAN_RE = re.compile(r"\btechnician\b", re.IGNORECASE)

_CX_ASSOCIATE_RE = re.compile(
    r"customer\s+experience\s+associate",
    re.IGNORECASE,
)


def _normalize_title(title: str) -> str:
    """Normalize scraped titles so word-boundary filters still match."""
    text = title.replace("_", " ").replace("/", " ")
    # Split CamelCase glue like "TechnicianHerzliya"
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    return text


def is_senior_or_staff_title(title: str) -> bool:
    """Return True if the title indicates senior/staff/principal/Sr level."""
    if not title:
        return False
    return bool(_SENIORITY_RE.search(_normalize_title(title)))


def is_disallowed_manager_title(title: str) -> bool:
    """Return True for manager titles that are not product/program/project manager."""
    if not title:
        return False
    normalized = _normalize_title(title)
    if not _MANAGER_RE.search(normalized):
        return False
    return not _ALLOWED_MANAGER_RE.search(normalized)


def is_engineering_manager_title(title: str) -> bool:
    """Backward-compatible alias for disallowed manager titles."""
    return is_disallowed_manager_title(title)


def is_vp_title(title: str) -> bool:
    """Return True if the title is a VP / vice president role."""
    if not title:
        return False
    return bool(_VP_RE.search(_normalize_title(title)))


def is_technician_title(title: str) -> bool:
    """Return True if the title is a technician role."""
    if not title:
        return False
    return bool(_TECHNICIAN_RE.search(_normalize_title(title)))


def is_customer_experience_associate_title(title: str) -> bool:
    """Return True for customer experience associate titles."""
    if not title:
        return False
    return bool(_CX_ASSOCIATE_RE.search(_normalize_title(title)))


def is_excluded_role_title(title: str) -> bool:
    """Return True if the title should never appear on the board."""
    return (
        is_senior_or_staff_title(title)
        or is_disallowed_manager_title(title)
        or is_vp_title(title)
        or is_technician_title(title)
        or is_customer_experience_associate_title(title)
    )


def title_matches_exclude(title: str, keywords: list[str]) -> bool:
    """Return True if the title should be excluded by keywords or role rules."""
    if is_excluded_role_title(title):
        return True
    title_lower = title.lower()
    return any(kw in title_lower for kw in keywords)


def title_matches_include(title: str, keywords: list[str]) -> bool:
    """Return True if any include keyword appears as a whole-word/phrase match."""
    if not keywords:
        return True
    title_lower = title.lower()
    for kw in keywords:
        pattern = r"(?<!\w)" + re.escape(kw.lower()) + r"(?!\w)"
        if re.search(pattern, title_lower):
            return True
    return False
