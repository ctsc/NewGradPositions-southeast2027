"""Regenerate COMPANIES.md from config.yaml (additive source of truth)."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config.yaml"
OUT = ROOT / "COMPANIES.md"


def main() -> None:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    channels: dict[str, set[str]] = defaultdict(set)
    mapping = {
        "greenhouse_boards": "Greenhouse",
        "lever_boards": "Lever",
        "ashby_boards": "Ashby",
        "workday_boards": "Workday",
        "smartrecruiters_boards": "SmartRecruiters",
        "scrape_sources": "Scrape",
    }
    for key, label in mapping.items():
        for item in config.get(key) or []:
            name = (item or {}).get("company")
            if name:
                channels[name].add(label)

    api_labels = {"Greenhouse", "Lever", "Ashby", "Workday", "SmartRecruiters"}
    api_only = []
    scrape_only = []
    dual = []
    for name, srcs in sorted(channels.items(), key=lambda x: x[0].lower()):
        has_api = bool(srcs & api_labels)
        has_scrape = "Scrape" in srcs
        if has_api and has_scrape:
            dual.append((name, srcs))
        elif has_api:
            api_only.append((name, srcs))
        else:
            scrape_only.append((name, srcs))

    total = len(channels)
    api_count = len(api_only) + len(dual)
    scrape_count = len(scrape_only)

    lines = [
        "# Tracked Companies",
        "",
        "> Full list of companies monitored by this repo for entry-level and internship postings.",
        ">",
        "> [Back to main listings](README.md)",
        "",
        f"We track **{total}** companies across multiple sources.",
        "",
        "| Source Type | Companies |",
        "|-----------|-----------|",
        f"| API-tracked (Greenhouse, Lever, Ashby, Workday, SmartRecruiters) | {api_count} |",
        f"| Web scraping (scrape-only) | {scrape_count} |",
        f"| Dual-tracked (API + scrape) | {len(dual)} |",
        f"| **Total unique** | **{total}** |",
        "",
        "Company coverage is **additive**. The Atlanta Top 500 seed",
        "(`data/atlanta_top_500.json`) only appends employers we did not already track.",
        "",
        "---",
        "",
        "## API-Tracked Companies",
        "",
        "These companies are monitored via direct ATS API integrations for reliable, real-time data.",
        "",
        "| Company | Source | Big Tech |",
        "|---------|--------|----------|",
    ]
    big_list = config.get("big_tech_companies") or []
    big_lower = {x.lower() for x in big_list}

    def is_big(name: str) -> str:
        return "Yes" if name.lower() in big_lower else ""

    for name, srcs in api_only:
        src = ", ".join(sorted(srcs - {"Scrape"}))
        lines.append(f"| {name} | {src} | {is_big(name)} |")

    lines += [
        "",
        "---",
        "",
        "## Web-Scraped Companies",
        "",
        "These companies are monitored via web scraping (no clean public JSON ATS API, or dual-tracked).",
        "",
        "| Company | Big Tech |",
        "|---------|----------|",
    ]
    for name, _srcs in scrape_only:
        lines.append(f"| {name} | {is_big(name)} |")

    lines += [
        "",
        "### Also scraped (dual-tracked with ATS API)",
        "",
        "| Company | ATS + Scrape |",
        "|---------|--------------|",
    ]
    for name, srcs in dual:
        api = ", ".join(sorted(srcs - {"Scrape"}))
        lines.append(f"| {name} | {api} + Scrape |")

    lines += [
        "",
        "---",
        "",
        f"*Auto-generated from `config.yaml` — {total} unique companies.*",
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT} ({total} companies)")


if __name__ == "__main__":
    main()
