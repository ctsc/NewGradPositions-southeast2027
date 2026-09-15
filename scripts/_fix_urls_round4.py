"""Round-4 fixes for remaining hard failures after round 3."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "atlanta_careers_urls.json"
CONFIG_PATH = ROOT / "config.yaml"

ROUND4: dict[str, dict[str, str]] = {
    "Ciena": {
        "url": "https://ciena.wd5.myworkdayjobs.com/en-US/Careers",
        "entry_level_url": "https://ciena.wd5.myworkdayjobs.com/en-US/Careers?q=software",
    },
    "Toyota North America": {
        "url": "https://toyota.wd503.myworkdayjobs.com/en-US/tmna",
        "entry_level_url": "https://toyota.wd503.myworkdayjobs.com/en-US/tmna?q=software",
    },
    "Planful": {
        "url": "https://planful.com/jobs/",
        "entry_level_url": "https://job-boards.greenhouse.io/hostanalytics",
    },
    "Primerica": {
        "url": "https://primerica.wd1.myworkdayjobs.com/en-US/PRI",
        "entry_level_url": "https://primerica.wd1.myworkdayjobs.com/en-US/PRI?q=software",
    },
    "Levi Strauss": {
        "url": "https://www.levistrauss.com/work-with-us/",
        "entry_level_url": "https://www.levistrauss.com/work-with-us/",
    },
    "Digital Realty": {
        # careers.digitalrealty.com has intermittent SSL issues from some networks
        "url": "https://hdep.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/jobs",
        "entry_level_url": "https://hdep.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/jobs?keyword=software",
    },
    "Air Products": {
        "url": "https://airproducts.wd5.myworkdayjobs.com/AP0001",
        "entry_level_url": "https://airproducts.wd5.myworkdayjobs.com/AP0001?q=software",
    },
    "Linde": {
        "url": "https://www.lindecareers.com/en/search-jobs",
        "entry_level_url": "https://www.lindecareers.com/en/search-jobs",
    },
    "Mitsubishi Heavy Industries": {
        "url": "https://mhicareers.com/",
        "entry_level_url": "https://mhicareers.com/",
    },
    "Ford Motor Company": {
        "url": "https://www.careers.ford.com/",
        "entry_level_url": "https://www.careers.ford.com/en/search-jobs",
    },
    "BMW Manufacturing": {
        "url": "https://www.bmwgroup.jobs/us/en/locations/location-spartanburg.html",
        "entry_level_url": "https://www.bmwgroup.jobs/us/en/locations/location-spartanburg.html",
    },
    "McDonald's": {
        # Official careers portal; may 403 automated clients
        "url": "https://careers.mcdonalds.com/",
        "entry_level_url": "https://careers.mcdonalds.com/",
    },
    "nCino": {
        # Rate-limits automated probes (429); keep official careers URL
        "url": "https://www.ncino.com/company/careers/",
        "entry_level_url": "https://www.ncino.com/company/careers/",
    },
}


def patch_config(text: str, name: str, urls: dict[str, str]) -> str:
    pattern = re.compile(
        rf"(- company: (?:{re.escape(json.dumps(name))}|{re.escape(name)})\n"
        rf"  url: )[^\n]+(\n(?:  entry_level_url: )[^\n]+)?",
        re.MULTILINE,
    )

    def _repl(m: re.Match) -> str:
        block = m.group(1) + urls["url"]
        if urls.get("entry_level_url"):
            block += f"\n  entry_level_url: {urls['entry_level_url']}"
        return block

    new_text, n = pattern.subn(_repl, text, count=1)
    return new_text if n else text


def main() -> None:
    careers = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    companies: dict = careers.get("companies") or {}
    for name, urls in ROUND4.items():
        companies[name] = {**urls, "heuristic": False, "fixed": True, "round": 4}
    careers["companies"] = companies
    careers["count"] = len(companies)
    MAP_PATH.write_text(json.dumps(careers, indent=2), encoding="utf-8")

    text = CONFIG_PATH.read_text(encoding="utf-8")
    for name, urls in ROUND4.items():
        text = patch_config(text, name, urls)
    CONFIG_PATH.write_text(text, encoding="utf-8")
    print(f"Applied round-4 fixes for {len(ROUND4)} companies")


if __name__ == "__main__":
    main()
