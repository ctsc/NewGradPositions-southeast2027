"""Generic career page scraper and GitHub repo monitor.

Provides GenericScraper for scraping career pages via httpx + BeautifulSoup,
and monitor_github_repo for tracking new listings from other GitHub repos.
"""

import asyncio
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from scripts.utils.config import GitHubMonitor, ScrapeSource, get_config, PROJECT_ROOT
from scripts.utils.models import RawListing
from scripts.utils.posting_age import is_within_max_age, parse_simplify_age
from scripts.utils.url_normalize import normalize_apply_url

logger = logging.getLogger(__name__)

USER_AGENT = (
    "InternshipTracker/1.0 "
    "(github.com/ctsc/southeast-tech-internships-2026-2027)"
)

# Default intern-related keywords used to identify internship links/titles.
INTERN_KEYWORDS = ("intern", "internship", "co-op", "coop")

# Career-page fetches. One retry and a short timeout so a dead host cannot
# hold a concurrency slot for tens of seconds.
SCRAPE_CONCURRENCY = 40
PAGE_TIMEOUT = 8.0
PAGE_ATTEMPTS = 2


class _DomainRateLimiter:
    """Tracks per-domain request timestamps to enforce rate limits."""

    def __init__(self, max_per_second: float = 2.0):
        self._min_interval = 1.0 / max_per_second
        self._last_request: dict[str, float] = {}

    async def wait(self, domain: str) -> None:
        now = time.monotonic()
        last = self._last_request.get(domain, 0.0)
        elapsed = now - last
        if elapsed < self._min_interval:
            await asyncio.sleep(self._min_interval - elapsed)
        self._last_request[domain] = time.monotonic()


class GenericScraper:
    """Scrapes career pages for internship listings.

    Uses httpx.AsyncClient with rate limiting, retries, and randomized delays.
    Parses HTML with BeautifulSoup + lxml to find intern-related links.
    """

    def __init__(
        self,
        keywords_include: list[str] | None = None,
        keywords_exclude: list[str] | None = None,
        role_categories: dict[str, list[str]] | None = None,
        require_tech_signal: bool | None = None,
    ) -> None:
        self._rate_limiter = _DomainRateLimiter(max_per_second=2.0)
        self._config = get_config()
        self._client: httpx.AsyncClient | None = None
        self._robots_cache: dict[str, bool] = {}
        self._known_urls: set[str] = set()
        if keywords_include is not None:
            self._intern_keywords = list(keywords_include) or list(INTERN_KEYWORDS)
        else:
            self._intern_keywords = (
                self._config.filters.keywords_include or list(INTERN_KEYWORDS)
            )
        if keywords_exclude is not None:
            self._exclude_keywords = list(keywords_exclude)
        else:
            self._exclude_keywords = self._config.filters.keywords_exclude or []
        if role_categories is not None:
            self._role_categories = role_categories
        else:
            self._role_categories = self._config.filters.role_categories or {}
        if require_tech_signal is not None:
            self._require_tech_signal = require_tech_signal
        else:
            markers = {"intern", "internship", "co-op", "coop"}
            self._require_tech_signal = any(
                kw.lower() in markers for kw in self._intern_keywords
            )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def scrape_career_page(
        self, source: ScrapeSource
    ) -> list[RawListing]:
        """Scrape a single career page for internship listings.

        Args:
            source: A ScrapeSource from config with company, url, is_faang_plus.

        Returns:
            List of RawListing objects discovered from the page.
        """
        logger.info("Scraping career page for %s: %s", source.company, source.url)

        # Respect robots.txt
        allowed = await self.check_robots_txt(source.url)
        if not allowed:
            logger.warning(
                "Blocked by robots.txt for %s — skipping", source.url
            )
            return []

        try:
            html = await self._fetch_page(source.url)
        except Exception:
            logger.exception(
                "Failed to fetch career page for %s", source.company
            )
            return []

        if not html:
            logger.warning("Empty response from %s", source.url)
            return []

        soup = BeautifulSoup(html, "lxml")
        listings = self._extract_listings(soup, source)
        logger.info(
            "Found %d intern listings on %s career page",
            len(listings),
            source.company,
        )
        return listings

    async def check_robots_txt(self, base_url: str) -> bool:
        """Check if our User-Agent is allowed by robots.txt.

        Args:
            base_url: The URL whose domain we check robots.txt for.

        Returns:
            True if scraping is allowed or robots.txt doesn't exist.
        """
        parsed = urlparse(base_url)
        domain = parsed.netloc
        cached = self._robots_cache.get(domain)
        if cached is not None:
            return cached

        robots_url = f"{parsed.scheme}://{domain}/robots.txt"
        await self._rate_limiter.wait(domain)

        try:
            resp = await self._get(robots_url, timeout=PAGE_TIMEOUT)
            if resp.status_code != 200:
                allowed = True
            else:
                allowed = self._parse_robots_txt(resp.text)
        except (httpx.HTTPError, httpx.TimeoutException):
            logger.debug(
                "Could not fetch robots.txt for %s — assuming allowed", domain
            )
            allowed = True

        self._robots_cache[domain] = allowed
        return allowed

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get(self, url: str, timeout: float) -> httpx.Response:
        """GET via the shared client when a batch scrape is in progress."""
        if self._client is not None:
            return await self._client.get(url, timeout=timeout)
        async with httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            follow_redirects=True,
        ) as client:
            return await client.get(url)

    async def _fetch_page(self, url: str) -> str:
        """Fetch a URL with one retry and rate limiting.

        Returns the response text body.
        """
        domain = urlparse(url).netloc
        await self._rate_limiter.wait(domain)

        last_error: Exception | None = None
        for attempt in range(PAGE_ATTEMPTS):
            try:
                resp = await self._get(url, timeout=PAGE_TIMEOUT)
                resp.raise_for_status()
                return resp.text
            except (httpx.HTTPError, httpx.TimeoutException) as exc:
                last_error = exc
                if attempt + 1 < PAGE_ATTEMPTS:
                    await asyncio.sleep(0.5)
        assert last_error is not None
        raise last_error

    def set_known_urls(self, urls: set[str]) -> None:
        """Skip listings whose normalized apply URL is already stored."""
        self._known_urls = set(urls)

    def _is_known_url(self, url: str) -> bool:
        known = getattr(self, "_known_urls", None)
        if not known:
            return False
        return normalize_apply_url(url) in known

    async def scrape_career_pages(
        self, sources: list[ScrapeSource]
    ) -> list[list[RawListing] | BaseException]:
        """Scrape many career pages with one HTTP client."""
        if not sources:
            return []
        limits = httpx.Limits(
            max_connections=SCRAPE_CONCURRENCY * 2,
            max_keepalive_connections=SCRAPE_CONCURRENCY,
        )
        async with httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            timeout=PAGE_TIMEOUT,
            follow_redirects=True,
            limits=limits,
        ) as client:
            self._client = client
            sem = asyncio.Semaphore(SCRAPE_CONCURRENCY)

            async def _one(source: ScrapeSource) -> list[RawListing] | BaseException:
                async with sem:
                    try:
                        return await self.scrape_career_page(source)
                    except Exception as exc:
                        return exc

            try:
                return list(await asyncio.gather(*[_one(source) for source in sources]))
            finally:
                self._client = None

    def _extract_listings(
        self, soup: BeautifulSoup, source: ScrapeSource
    ) -> list[RawListing]:
        """Parse HTML and extract internship-related links.

        Looks for <a> tags whose text or href contains intern keywords.
        Also searches common job listing container patterns.
        """
        results: list[RawListing] = []
        seen_urls: set[str] = set()

        base_url = source.url
        company_slug = re.sub(r"[^a-z0-9]+", "-", source.company.lower()).strip("-")

        # Strategy 1: Find all <a> tags with intern keywords in text or href
        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            link_text = anchor.get_text(strip=True)

            # Combine text + href for keyword matching
            searchable = f"{link_text} {href}".lower()

            if not self._passes_title_filters(searchable):
                continue

            # Resolve relative URLs
            full_url = urljoin(base_url, href)

            if full_url in seen_urls or self._is_known_url(full_url):
                continue
            seen_urls.add(full_url)

            # Try to extract location from nearby elements
            location = self._extract_nearby_location(anchor)

            listing = RawListing(
                company=source.company,
                company_slug=company_slug,
                title=link_text or "Unknown Role",
                location=location,
                url=full_url,
                source="scrape",
                is_faang_plus=source.is_faang_plus,
                raw_data={"link_text": link_text, "href": href},
            )
            results.append(listing)

        # Strategy 2: Look for common job listing containers
        # (div/li with class containing "job", "position", "opening", "listing")
        job_containers = soup.find_all(
            ["div", "li", "article", "tr"],
            class_=re.compile(
                r"job|position|opening|listing|posting|career|role|opportunity",
                re.IGNORECASE,
            ),
        )

        for container in job_containers:
            text = container.get_text(" ", strip=True).lower()
            if not self._passes_title_filters(text):
                continue

            # Find the first link inside this container
            link = container.find("a", href=True)
            if not link:
                continue

            full_url = urljoin(base_url, link["href"])
            if full_url in seen_urls or self._is_known_url(full_url):
                continue
            seen_urls.add(full_url)

            title = link.get_text(strip=True)
            if not title:
                # Try the first heading or strong tag
                heading = container.find(["h1", "h2", "h3", "h4", "strong"])
                title = heading.get_text(strip=True) if heading else "Unknown Role"

            location = self._extract_location_from_container(container)

            listing = RawListing(
                company=source.company,
                company_slug=company_slug,
                title=title,
                location=location,
                url=full_url,
                source="scrape",
                is_faang_plus=source.is_faang_plus,
                raw_data={"container_text": text[:500]},
            )
            results.append(listing)

        return results

    def _matches_intern_keywords(self, text: str) -> bool:
        """Check if text contains any intern-related keywords (word-boundary match)."""
        text_lower = text.lower()
        for kw in self._intern_keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', text_lower):
                return True
        return False

    def _matches_exclude_keywords(self, text: str) -> bool:
        """Check if text should be excluded (senior/Sr, eng-manager, keywords)."""
        from scripts.utils.title_filters import title_matches_exclude

        markers = {"intern", "internship", "co-op", "coop"}
        allow_internships = any(
            kw.lower() in markers for kw in self._intern_keywords
        )
        return title_matches_exclude(
            text,
            [kw.lower() for kw in self._exclude_keywords],
            allow_internships=allow_internships,
        )

    def _matches_tech_signal(self, text: str) -> bool:
        """For internship scrapes, require a role-category tech keyword."""
        if not self._require_tech_signal or not self._role_categories:
            return True
        text_lower = text.lower()
        for keywords in self._role_categories.values():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    return True
        return False

    def _passes_title_filters(self, text: str) -> bool:
        """Combined include / exclude / tech-signal gate for scraped titles."""
        if not self._matches_intern_keywords(text):
            return False
        if self._matches_exclude_keywords(text):
            return False
        if not self._matches_tech_signal(text):
            return False
        return True

    def _extract_nearby_location(self, anchor) -> str:
        """Try to find a location string near an anchor element.

        Looks at parent and sibling elements for location-like text.
        """
        # Check parent for location elements
        parent = anchor.parent
        if parent:
            # Common patterns: a sibling span/div with class "location"
            loc_el = parent.find(
                ["span", "div", "p"],
                class_=re.compile(r"location|city|place|region", re.IGNORECASE),
            )
            if loc_el:
                return loc_el.get_text(strip=True)

            # Check grandparent too
            grandparent = parent.parent
            if grandparent:
                loc_el = grandparent.find(
                    ["span", "div", "p"],
                    class_=re.compile(
                        r"location|city|place|region", re.IGNORECASE
                    ),
                )
                if loc_el:
                    return loc_el.get_text(strip=True)

        return "Unknown"

    def _extract_location_from_container(self, container) -> str:
        """Extract location from a job listing container element."""
        loc_el = container.find(
            ["span", "div", "p", "td"],
            class_=re.compile(r"location|city|place|region", re.IGNORECASE),
        )
        if loc_el:
            return loc_el.get_text(strip=True)

        # Look for text that looks like "City, ST" pattern
        text = container.get_text(" ", strip=True)
        match = re.search(
            r"([A-Z][a-z]+(?:\s[A-Z][a-z]+)*,\s*[A-Z]{2})", text
        )
        if match:
            return match.group(1)

        return "Unknown"

    def _parse_robots_txt(self, content: str) -> bool:
        """Simple robots.txt parser. Returns True if our agent is allowed.

        Checks User-Agent blocks for our bot name. Defaults to allowing
        if no specific Disallow rules match.
        """
        lines = content.strip().splitlines()
        applies_to_us = False
        applies_to_all = False

        # Two passes: first check for our specific user-agent, then wildcard
        for line in lines:
            line = line.strip()
            if line.startswith("#") or not line:
                continue

            if line.lower().startswith("user-agent:"):
                agent = line.split(":", 1)[1].strip().lower()
                if "internshiptracker" in agent:
                    applies_to_us = True
                    applies_to_all = False
                elif agent == "*":
                    if not applies_to_us:
                        applies_to_all = True
                else:
                    applies_to_us = False
                    applies_to_all = False
            elif (applies_to_us or applies_to_all) and line.lower().startswith(
                "disallow:"
            ):
                path = line.split(":", 1)[1].strip()
                if path == "/" or path == "/*":
                    return False

        return True


# ======================================================================
# GitHub Repo Monitor
# ======================================================================


async def monitor_github_repo(monitor: GitHubMonitor) -> list[RawListing]:
    """Monitor a GitHub repo's README for new internship listings.

    Fetches the raw README markdown, parses tables for job listings,
    diffs against previously seen URLs (stored in data/monitor_state.json),
    and returns only newly added entries.

    Args:
        monitor: A GitHubMonitor config with repo, branch, file.

    Returns:
        List of RawListing objects for newly discovered entries.
    """
    raw_url = (
        f"https://raw.githubusercontent.com/{monitor.repo}"
        f"/{monitor.branch}/{monitor.file}"
    )

    logger.info(
        "Monitoring GitHub repo %s (branch: %s, file: %s)",
        monitor.repo,
        monitor.branch,
        monitor.file,
    )

    try:
        async with httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            timeout=15.0,
            follow_redirects=True,
        ) as client:
            resp = await client.get(raw_url)
            resp.raise_for_status()
            content = resp.text
    except httpx.HTTPStatusError as exc:
        logger.error(
            "Failed to fetch %s — HTTP %d", raw_url, exc.response.status_code
        )
        return []
    except (httpx.HTTPError, httpx.TimeoutException):
        logger.exception("Error fetching GitHub repo %s", monitor.repo)
        return []

    # Parse markdown tables for job listings. Jobright is a national board;
    # Southeast filtering happens when the README is rendered, not here.
    if "jobright-ai" in monitor.repo.lower():
        from scripts.utils.jobright_monitor import parse_jobright_readme

        current_entries = parse_jobright_readme(content)
    else:
        current_entries = _parse_readme_table(content, monitor.repo)

    # Load previous state
    state_path = PROJECT_ROOT / "data" / "monitor_state.json"
    previous_urls = _load_monitor_state(state_path, monitor.repo)

    # Diff: only new entries (or all entries when state is empty / reseeding)
    current_urls = {entry["url"] for entry in current_entries}
    new_urls = current_urls - previous_urls

    # Freshness window from internship or entry-level filters
    max_age_days = None
    try:
        from scripts.utils.config import get_config

        cfg = get_config()
        max_age_days = cfg.filters.max_posting_age_days
        repo_l = monitor.repo.lower()
        if (
            "New-Grad" in monitor.repo
            or "new-grad" in repo_l
            or "jobright-ai" in repo_l
        ):
            max_age_days = cfg.entry_level_filters.max_posting_age_days
    except Exception:
        max_age_days = 14

    new_listings: list[RawListing] = []
    for entry in current_entries:
        if entry["url"] not in new_urls:
            continue
        if "jobright-ai" in monitor.repo.lower():
            from scripts.utils.jobright_monitor import jobright_raw_meta

            raw_meta = jobright_raw_meta(entry, monitor.repo, monitor.branch)
        else:
            raw_meta = {
                "source_repo": monitor.repo,
                "branch": monitor.branch,
                "age": entry.get("age", ""),
            }
            age_days = parse_simplify_age(entry.get("age", ""))
            if age_days is not None:
                raw_meta["age_days"] = age_days
        if not is_within_max_age(raw_meta, max_age_days, source="github_monitor"):
            continue
        company_slug = re.sub(
            r"[^a-z0-9]+", "-", entry["company"].lower()
        ).strip("-")
        listing = RawListing(
            company=entry["company"],
            company_slug=company_slug,
            title=entry["role"],
            location=entry.get("location", "Unknown"),
            url=entry["url"],
            source="github_monitor",
            is_faang_plus=False,
            listing_type=(
                "entry_level"
                if "jobright-ai" in monitor.repo.lower() or "new-grad" in monitor.repo.lower()
                else "internship"
            ),
            raw_data=raw_meta,
        )
        new_listings.append(listing)

    # Save updated state
    _save_monitor_state(state_path, monitor.repo, current_urls)

    logger.info(
        "GitHub monitor %s: %d total entries, %d new",
        monitor.repo,
        len(current_entries),
        len(new_listings),
    )
    return new_listings


def _parse_readme_table(content: str, repo_name: str) -> list[dict]:
    """Parse job listing tables from a README.

    Supports two formats:
    1. **HTML tables** (``<table>`` tags) — used by SimplifyJobs and others.
       Parses ``<tbody><tr>`` rows via BeautifulSoup.  Column mapping:
       0=Company, 1=Role, 2=Location, 3=Application link.
    2. **Markdown pipe tables** — the traditional ``| col | col |`` format.

    Both paths carry forward the last-seen company name for continuation
    rows that begin with ``↳``.

    Returns a list of dicts with keys: company, role, location, url.
    """
    # Detect HTML tables — if present, prefer the HTML parser
    if "<table" in content.lower():
        entries = _parse_html_table(content)
        if entries:
            return entries

    # Fallback: markdown pipe tables
    return _parse_markdown_pipe_table(content)


def _parse_html_table(content: str) -> list[dict]:
    """Parse HTML ``<table>`` elements for job listing rows.

    Expected column order (Simplify format):
        0 — Company  (``<strong><a>`` or plain text; ``↳`` for continuation)
        1 — Role     (text, possibly with emoji)
        2 — Location (may contain ``<br>`` or ``<details>`` blocks)
        3 — Application link (first ``<a href="...">`` is the apply URL)

    Returns a list of dicts with keys: company, role, location, url.
    """
    soup = BeautifulSoup(content, "lxml")
    tables = soup.find_all("table")
    if not tables:
        return []

    entries: list[dict] = []
    last_company = ""

    for table in tables:
        for tr in table.find_all("tr"):
            cells = tr.find_all("td")
            if len(cells) < 3:
                continue

            # --- Company (column 0) ---
            company_cell = cells[0]
            company_text = _extract_cell_text(company_cell)

            if not company_text or company_text == "↳":
                company = last_company
            else:
                company = company_text
                last_company = company

            if not company:
                continue

            # Skip header-like rows
            if company.lower() in ("company", "symbol", "legend", "---"):
                continue

            # --- Role (column 1) ---
            role = _strip_markup(_extract_cell_text(cells[1])) if len(cells) > 1 else "Unknown Role"

            # --- Location (column 2) ---
            location = _extract_location_cell(cells[2]) if len(cells) > 2 else "Unknown"

            # --- Apply URL (column 3, fallback to any cell) ---
            apply_url = None
            # Prefer column 3 if it exists
            if len(cells) > 3:
                apply_url = _extract_first_href(cells[3])
            # Fallback: scan all cells right-to-left
            if not apply_url:
                for cell in reversed(cells):
                    apply_url = _extract_first_href(cell)
                    if apply_url:
                        break

            if not apply_url:
                continue

            age = ""
            if len(cells) > 4:
                age = _strip_markup(_extract_cell_text(cells[4]))

            entries.append(
                {
                    "company": company,
                    "role": role,
                    "location": location,
                    "url": apply_url,
                    "age": age,
                }
            )

    return entries


def _extract_cell_text(cell) -> str:
    """Get cleaned text from a table cell, stripping HTML/markdown formatting."""
    # Prefer text from <strong><a> or <a> if present
    strong = cell.find("strong")
    if strong:
        anchor = strong.find("a")
        if anchor:
            return _strip_markup(anchor.get_text(strip=True))
        return _strip_markup(strong.get_text(strip=True))
    anchor = cell.find("a")
    if anchor:
        return _strip_markup(anchor.get_text(strip=True))
    return _strip_markup(cell.get_text(strip=True))


def _extract_location_cell(cell) -> str:
    """Extract location text from a cell that may contain <br> or <details>.

    Flattens ``<br>`` into ``, `` separators and expands ``<details>``
    content so hidden locations are included.
    """
    # Expand <details> tags so their content is visible
    for details in cell.find_all("details"):
        summary = details.find("summary")
        # Replace the details block with its inner content (minus summary)
        if summary:
            summary.decompose()
        details.unwrap()

    # Replace <br> with comma separator
    for br in cell.find_all("br"):
        br.replace_with(", ")

    raw = cell.get_text(separator=", ", strip=True)
    # Collapse multiple commas / whitespace
    raw = re.sub(r"[,\s]{2,}", ", ", raw).strip(", ")
    return _strip_markup(raw) if raw else "Unknown"


def _extract_first_href(cell) -> str | None:
    """Return the first ``https?://`` href found in a cell's ``<a>`` tags."""
    for anchor in cell.find_all("a", href=True):
        href = anchor["href"]
        if re.match(r"https?://", href):
            return href
    return None


def _parse_markdown_pipe_table(content: str) -> list[dict]:
    """Parse markdown pipe tables (``| col | col |``) for job listing rows.

    Handles both markdown links ``[text](url)`` and HTML links ``<a href="url">``.
    Carries forward company names for continuation rows (↳ prefix).

    Returns a list of dicts with keys: company, role, location, url.
    """
    entries: list[dict] = []
    last_company = ""

    # Match markdown table rows (lines starting and ending with |)
    table_row_pattern = re.compile(r"^\|(.+)\|$", re.MULTILINE)

    for match in table_row_pattern.finditer(content):
        row = match.group(1)
        cells = [c.strip() for c in row.split("|")]

        # Skip header/separator rows
        if not cells or all(
            c.startswith("-") or c.startswith(":") or not c for c in cells
        ):
            continue

        # Need at least 3 cells (company, role, location or link)
        if len(cells) < 3:
            continue

        # Try to find an apply URL in cells (search right-to-left so the
        # "Application/Apply" column is found before the company-name link).
        # Supports both markdown [text](url) and HTML <a href="url">.
        apply_url = None
        for cell in reversed(cells):
            md_match = re.search(r"\[([^\]]*)\]\((https?://[^)]+)\)", cell)
            if md_match:
                apply_url = md_match.group(2)
                break
            html_match = re.search(r'href="(https?://[^"]+)"', cell)
            if html_match:
                apply_url = html_match.group(1)
                break

        if not apply_url:
            continue

        # Extract company from first cell (strip formatting)
        company = _strip_markup(cells[0])

        # Handle continuation rows (↳ = same company, different role)
        if not company or company == "↳":
            company = last_company
        else:
            last_company = company

        if not company:
            continue

        # Extract role from second cell if available
        role = _strip_markup(cells[1]) if len(cells) > 1 else "Unknown Role"

        # Extract location from third cell if available
        location = _strip_markup(cells[2]) if len(cells) > 2 else "Unknown"

        # Skip obviously non-job rows (like header, legend)
        if company.lower() in ("company", "symbol", "legend", "---"):
            continue

        entries.append(
            {
                "company": company,
                "role": role,
                "location": location,
                "url": apply_url,
            }
        )

    return entries


def _strip_markup(text: str) -> str:
    """Remove markdown and HTML formatting from a string."""
    # Remove HTML tags but keep inner text
    text = re.sub(r"<[^>]+>", "", text)
    # Remove bold/italic markdown
    text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)
    # Remove markdown links, keeping text
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    # Remove emoji
    text = re.sub(
        r"[\U0001f300-\U0001f9ff\u2600-\u26ff\u2700-\u27bf\U0001fa00-\U0001faff]+",
        "",
        text,
    )
    # Remove leading/trailing whitespace and special chars
    text = text.strip().strip("↳").strip()
    return text


def _load_monitor_state(
    state_path: Path, repo: str
) -> set[str]:
    """Load previously seen URLs for a monitored repo.

    Args:
        state_path: Path to monitor_state.json.
        repo: The repo identifier (e.g., "SimplifyJobs/Summer2026-Internships").

    Returns:
        Set of previously seen URLs.
    """
    if not state_path.exists():
        return set()

    try:
        with open(state_path, "r", encoding="utf-8") as f:
            state = json.load(f)
        return set(state.get(repo, {}).get("urls", []))
    except (json.JSONDecodeError, OSError):
        logger.warning("Could not load monitor state from %s", state_path)
        return set()


def _save_monitor_state(
    state_path: Path, repo: str, current_urls: set[str]
) -> None:
    """Save current URLs for a monitored repo to state file.

    Merges with existing state for other repos.

    Args:
        state_path: Path to monitor_state.json.
        repo: The repo identifier.
        current_urls: Set of all URLs currently in the repo's README.
    """
    state: dict = {}
    if state_path.exists():
        try:
            with open(state_path, "r", encoding="utf-8") as f:
                state = json.load(f)
        except (json.JSONDecodeError, OSError):
            logger.warning("Could not read existing monitor state — overwriting")
            state = {}

    state[repo] = {
        "urls": sorted(current_urls),
        "last_checked": datetime.now(timezone.utc).isoformat(),
    }

    state_path.parent.mkdir(parents=True, exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

    logger.debug("Saved monitor state for %s (%d URLs)", repo, len(current_urls))
