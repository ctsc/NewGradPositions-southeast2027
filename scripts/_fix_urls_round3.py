"""Round-3 fixes for remaining hard failures (DNS/404/timeout)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "atlanta_careers_urls.json"
CONFIG_PATH = ROOT / "config.yaml"

ROUND3: dict[str, dict[str, str]] = {
    "Fifth Third Bancorp": {
        "url": "https://fifththird.wd5.myworkdayjobs.com/53careers",
        "entry_level_url": "https://fifththird.wd5.myworkdayjobs.com/53careers?q=software",
    },
    "Nutanix": {
        "url": "https://careers.nutanix.com/en/jobs/",
        "entry_level_url": "https://careers.nutanix.com/en/jobs/?search=software+engineer",
    },
    "Digital Realty": {
        "url": "https://careers.digitalrealty.com/",
        "entry_level_url": "https://hdep.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/jobs",
    },
    "Nissan North America": {
        "url": "https://www.nissanmotor.jobs/americas/",
        "entry_level_url": "https://alliance.wd3.myworkdayjobs.com/nissanjobs",
    },
    "Akamai": {
        "url": "https://www.akamai.com/careers",
        "entry_level_url": "https://jobs.akamai.com/en/sites/CX_1/jobs",
    },
    "Trimble": {
        "url": "https://careers.trimble.com/",
        "entry_level_url": "https://trimble.wd1.myworkdayjobs.com/en-US/TrimbleCareers",
    },
    "Northern Trust": {
        "url": "https://www.northerntrust.com/united-states/about-us/careers",
        "entry_level_url": "https://www.northerntrust.com/united-states/about-us/careers",
    },
    "Toyota North America": {
        "url": "https://www.toyota.com/usa/careers.html",
        "entry_level_url": "https://toyota.eightfold.ai/careers",
    },
    "Planful": {
        "url": "https://www.planful.com/careers/",
        "entry_level_url": "https://www.planful.com/careers/",
    },
    "Primerica": {
        "url": "https://www.primerica.com/public/careers",
        "entry_level_url": "https://www.primerica.com/public/careers",
    },
    "Hexagon": {
        "url": "https://hexagon.com/company/careers",
        "entry_level_url": "https://hexagon.com/company/careers",
    },
    "McDonald's": {
        "url": "https://corporate.mcdonalds.com/corpmcd/our-company/careers.html",
        "entry_level_url": "https://corporate.mcdonalds.com/corpmcd/our-company/careers.html",
    },
    "Ford Motor Company": {
        "url": "https://corporate.ford.com/careers.html",
        "entry_level_url": "https://ford.com/careers",
    },
    "Tractor Supply": {
        "url": "https://corporate.tractorsupply.com/careers/",
        "entry_level_url": "https://corporate.tractorsupply.com/careers/",
    },
    "BMW Manufacturing": {
        "url": "https://www.bmwgroup.jobs/us/en.html",
        "entry_level_url": "https://www.bmwgroup.jobs/us/en/jobboard.html",
    },
    "Volvo Cars USA": {
        "url": "https://www.volvocars.com/intl/v/joined-the-team",
        "entry_level_url": "https://jobs.volvocars.com/",
    },
    "Lululemon": {
        "url": "https://careers.lululemon.com/en_US/careers",
        "entry_level_url": "https://careers.lululemon.com/en_US/careers",
    },
    "Adidas": {
        "url": "https://careers.adidas-group.com/jobs",
        "entry_level_url": "https://careers.adidas-group.com/jobs",
    },
    "Maersk": {
        "url": "https://www.maersk.com/careers",
        "entry_level_url": "https://www.maersk.com/careers",
    },
    "Advance Auto Parts": {
        "url": "https://jobs.advanceautoparts.com/us/en",
        "entry_level_url": "https://jobs.advanceautoparts.com/us/en",
    },
    "Williams-Sonoma": {
        "url": "https://www.williams-sonomainc.com/careers",
        "entry_level_url": "https://www.williams-sonomainc.com/careers",
    },
    "Dataminr": {
        "url": "https://www.dataminr.com/careers",
        "entry_level_url": "https://www.dataminr.com/careers",
    },
    "HCA Healthcare": {
        "url": "https://careers.hcahealthcare.com/search/",
        "entry_level_url": "https://careers.hcahealthcare.com/search/",
    },
    "Ciena": {
        "url": "https://ciena.wd5.myworkdayjobs.com/External",
        "entry_level_url": "https://ciena.wd5.myworkdayjobs.com/External?q=software",
    },
    "Gartner": {
        "url": "https://jobs.gartner.com/",
        "entry_level_url": "https://jobs.gartner.com/",
    },
    "Carvana": {
        "url": "https://www.carvana.com/jobs",
        "entry_level_url": "https://www.carvana.com/jobs",
    },
    "EPAM Systems": {
        "url": "https://www.epam.com/careers/job-listings.html",
        "entry_level_url": "https://www.epam.com/careers/job-listings.html",
    },
    "American Airlines": {
        "url": "https://jobs.aa.com/search/",
        "entry_level_url": "https://jobs.aa.com/search/",
    },
    "Zillow": {
        "url": "https://www.zillowgroup.com/careers/",
        "entry_level_url": "https://www.zillowgroup.com/careers/",
    },
    "Couchbase": {
        "url": "https://www.couchbase.com/careers/",
        "entry_level_url": "https://www.couchbase.com/careers/",
    },
    "X Corp": {
        "url": "https://careers.x.com/",
        "entry_level_url": "https://careers.x.com/",
    },
    "TrueCar": {
        "url": "https://www.truecar.com/about/careers/",
        "entry_level_url": "https://www.truecar.com/about/careers/",
    },
    "Dow": {
        "url": "https://corporate.dow.com/en-us/careers/jobs.html",
        "entry_level_url": "https://corporate.dow.com/en-us/careers/jobs.html",
    },
    "Roper Technologies": {
        "url": "https://www.ropertech.com/about/",
        "entry_level_url": "https://www.ropertech.com/about/",
    },
    "O'Reilly Automotive": {
        "url": "https://corporate.oreillyauto.com/careers/",
        "entry_level_url": "https://corporate.oreillyauto.com/careers/",
    },
    "CME Group": {
        "url": "https://www.cmegroup.com/careers.html",
        "entry_level_url": "https://www.cmegroup.com/careers.html",
    },
    "nCino": {
        "url": "https://www.ncino.com/company/careers/",
        "entry_level_url": "https://www.ncino.com/company/careers/",
    },
    "KMS Technology": {
        "url": "https://kms-technology.com/careers/",
        "entry_level_url": "https://kms-technology.com/careers/",
    },
    "Newmark": {
        "url": "https://www.nmrk.com/about/careers",
        "entry_level_url": "https://www.nmrk.com/about/careers",
    },
    "Acuity Brands": {
        "url": "https://www.acuitybrands.com/careers",
        "entry_level_url": "https://www.acuitybrands.com/careers",
    },
    "PulteGroup": {
        "url": "https://www.pultegroupinc.com/careers",
        "entry_level_url": "https://www.pultegroupinc.com/careers",
    },
    "Ameris Bancorp": {
        "url": "https://www.amerisbank.com/Personal",
        "entry_level_url": "https://www.amerisbank.com/Personal",
    },
    "Ameris Bank": {
        "url": "https://www.amerisbank.com/Personal",
        "entry_level_url": "https://www.amerisbank.com/Personal",
    },
    "Manheim": {
        "url": "https://jobs.coxautoinc.com/",
        "entry_level_url": "https://jobs.coxautoinc.com/",
    },
    "Kelley Blue Book": {
        "url": "https://jobs.coxautoinc.com/",
        "entry_level_url": "https://jobs.coxautoinc.com/",
    },
    "Audi of America": {
        "url": "https://www.audiusa.com/us/web/en/company.html",
        "entry_level_url": "https://www.audiusa.com/us/web/en/company.html",
    },
    "RH": {
        "url": "https://rh.com/us/en/",
        "entry_level_url": "https://rh.com/us/en/",
    },
    "Levi Strauss": {
        "url": "https://www.levistrauss.com/careers-at-lsco/",
        "entry_level_url": "https://www.levistrauss.com/careers-at-lsco/",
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
    for name, urls in ROUND3.items():
        companies[name] = {**urls, "heuristic": False, "fixed": True, "round": 3}
    careers["companies"] = companies
    careers["count"] = len(companies)
    MAP_PATH.write_text(json.dumps(careers, indent=2), encoding="utf-8")

    text = CONFIG_PATH.read_text(encoding="utf-8")
    for name, urls in ROUND3.items():
        text = patch_config(text, name, urls)
    CONFIG_PATH.write_text(text, encoding="utf-8")
    print(f"Applied round-3 fixes for {len(ROUND3)} companies")


if __name__ == "__main__":
    main()
