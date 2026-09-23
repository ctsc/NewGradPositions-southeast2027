"""URL canonicalization for deduplication."""

from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

_TRACKING_PREFIXES = ("utm_",)
_TRACKING_KEYS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
    "ref",
    "ref_src",
    "source",
}


def normalize_apply_url(url: str) -> str:
    """Normalize an apply URL for equality checks.

    Strips fragments, trailing slashes on the path, and common tracking
    query parameters (utm_*, gclid, etc.). Lowercases scheme and host.
    """
    if not url:
        return ""
    text = str(url).strip()
    try:
        parsed = urlparse(text)
    except ValueError:
        return text.lower()

    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    path = parsed.path or ""
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")

    query_pairs = []
    for key, value in parse_qsl(parsed.query, keep_blank_values=True):
        key_lower = key.lower()
        if key_lower.startswith(_TRACKING_PREFIXES) or key_lower in _TRACKING_KEYS:
            continue
        query_pairs.append((key, value))
    query = urlencode(query_pairs, doseq=True)

    return urlunparse((scheme, netloc, path, "", query, ""))
