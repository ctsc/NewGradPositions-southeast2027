"""Shared title include/exclude helpers for ATS and scrape discovery."""

from __future__ import annotations

import re

# Seniority markers that mean the role is not new-grad / early-career.
_SENIORITY_RE = re.compile(
    # Sr / S.R / Sr. / SrAssc / SrAssoc glued forms
    r"(?:^|[^a-z0-9])(?:sr|s\.r)(?:\.|[a-z]|\b)|"
    r"\bsenior\b|\bstaff\b|\bprincipal\b|\bdirector\b|"
    r"\bmid[- ]?level\b|\bmidlevel\b|"
    r"\blead\b|\bhead of\b|\bchief\b",
    re.IGNORECASE,
)

# Engineer/developer level III/IV (and 3/4 adjacent to eng titles).
_ENG_LEVEL_HIGH_RE = re.compile(
    r"(?:"
    r"(?:software|systems|data|platform|backend|frontend|full[- ]?stack|"
    r"machine learning|ml|devops|security|qa|sdet|site reliability|"
    r"firmware|embedded|cloud|infrastructure|application|product)"
    r"\s+(?:engineer|developer|swe)\s*(?:iii|iv|3|4)\b|"
    r"\b(?:engineer|developer|swe)\s*(?:iii|iv)\b|"
    r"\bswe\s*(?:iii|iv|3|4)\b"
    r")",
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

_INTERNSHIP_RE = re.compile(
    r"\bintern(?:ship)?s?\b|\bco-?ops?\b|\bco ops?\b",
    re.IGNORECASE,
)

# Capture years-of-experience requirements; reject when max > 2.
_YOE_MIN_RE = re.compile(
    r"(?:minimum|min\.?|at\s+least|requires?(?:\s+at\s+least)?)\s+"
    r"(\d+)\s*\+?\s*years?",
    re.IGNORECASE,
)
_YOE_PLUS_RE = re.compile(
    r"(\d+)\s*\+\s*years?(?:\s+of)?(?:\s+(?:experience|exp\.?))?",
    re.IGNORECASE,
)
_YOE_RANGE_RE = re.compile(
    r"(\d+)\s*(?:[-–]|to)\s*(\d+)\s*years?(?:\s+of)?(?:\s+experience)?",
    re.IGNORECASE,
)
_YOE_PLAIN_RE = re.compile(
    r"(\d+)\s*years?(?:\s+of)?\s+(?:experience|exp\.?|relevant)",
    re.IGNORECASE,
)


def _normalize_title(title: str) -> str:
    """Normalize scraped titles so word-boundary filters still match."""
    text = title.replace("_", " ").replace("/", " ")
    # Split CamelCase glue like "TechnicianHerzliya"
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    return text


def is_senior_or_staff_title(title: str) -> bool:
    """Return True if the title indicates senior/staff/principal/Sr/mid/lead level."""
    if not title:
        return False
    normalized = _normalize_title(title)
    return bool(_SENIORITY_RE.search(normalized) or _ENG_LEVEL_HIGH_RE.search(normalized))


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


def is_internship_title(title: str) -> bool:
    """Return True if the title is an internship / co-op role."""
    if not title:
        return False
    return bool(_INTERNSHIP_RE.search(_normalize_title(title)))


def max_years_required(text: str) -> float | None:
    """Return the highest years-of-experience number found in text, if any."""
    if not text:
        return None
    found: list[float] = []
    for pattern in (_YOE_MIN_RE, _YOE_PLUS_RE, _YOE_PLAIN_RE):
        for match in pattern.finditer(text):
            try:
                found.append(float(match.group(1)))
            except (TypeError, ValueError, IndexError):
                continue
    for match in _YOE_RANGE_RE.finditer(text):
        try:
            # Use the upper bound of ranges like "1-3 years"
            found.append(float(match.group(2)))
        except (TypeError, ValueError, IndexError):
            continue
    return max(found) if found else None


def exceeds_max_yoe(
    title: str,
    description: str = "",
    *,
    max_allowed: float = 2.0,
) -> bool:
    """Return True if title/description require more than max_allowed years."""
    for blob in (title or "", description or ""):
        years = max_years_required(blob)
        if years is not None and years > max_allowed:
            return True
    return False


def is_excluded_role_title(
    title: str,
    description: str = "",
    *,
    allow_internships: bool = False,
) -> bool:
    """Return True if the title (and optional description) should never appear.

    Args:
        title: Job title.
        description: Optional job description for YOE checks.
        allow_internships: When True, internship titles are not auto-excluded
            (used by the legacy internship validator).
    """
    if (
        is_senior_or_staff_title(title)
        or is_disallowed_manager_title(title)
        or is_vp_title(title)
        or is_technician_title(title)
        or is_customer_experience_associate_title(title)
        or exceeds_max_yoe(title, description)
    ):
        return True
    if not allow_internships and is_internship_title(title):
        return True
    return False


def title_matches_exclude(
    title: str,
    keywords: list[str],
    *,
    allow_internships: bool = False,
) -> bool:
    """Return True if the title should be excluded by keywords or role rules."""
    if is_excluded_role_title(title, allow_internships=allow_internships):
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
