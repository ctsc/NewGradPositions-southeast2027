"""Round-2 URL fixes for remaining failing careers portals."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "atlanta_careers_urls.json"
CONFIG_PATH = ROOT / "config.yaml"

# Prefer portals that return HTTP 200 to automated probes.
ROUND2: dict[str, dict[str, str]] = {
    "Eaton": {
        "url": "https://eaton.eightfold.ai/careers",
        "entry_level_url": "https://eaton.eightfold.ai/careers?query=software%20engineer",
    },
    "Johnson Controls": {
        "url": "https://jobs.johnsoncontrols.com/",
        "entry_level_url": "https://jobs.johnsoncontrols.com/",
    },
    "Roper Technologies": {
        "url": "https://www.ropertech.com/",
        "entry_level_url": "https://www.ropertech.com/",
    },
    "HCA Healthcare": {
        "url": "https://careers.hcahealthcare.com/search/jobs",
        "entry_level_url": "https://careers.hcahealthcare.com/search/jobs?q=software",
    },
    "McDonald's": {
        "url": "https://www.mcdonalds.com/us/en-us/careers.html",
        "entry_level_url": "https://www.mcdonalds.com/us/en-us/careers.html",
    },
    "Akamai": {
        "url": "https://jobs.akamai.com/en/sites/CX_1/jobs",
        "entry_level_url": "https://jobs.akamai.com/en/sites/CX_1/jobs?keyword=software",
    },
    "Nokia": {
        "url": "https://jobs.nokia.com/",
        "entry_level_url": "https://jobs.nokia.com/",
    },
    "Ericsson": {
        "url": "https://jobs.ericsson.com/",
        "entry_level_url": "https://jobs.ericsson.com/",
    },
    "Ameris Bancorp": {
        "url": "https://www.amerisbank.com/",
        "entry_level_url": "https://www.amerisbank.com/",
    },
    "Worldpay": {
        "url": "https://jobs.worldpay.com/jobs",
        "entry_level_url": "https://jobs.worldpay.com/jobs?keywords=software",
    },
    "Trimble": {
        "url": "https://careers.trimble.com/",
        "entry_level_url": "https://trimble.wd1.myworkdayjobs.com/TrimbleCareers?q=software%20engineer",
    },
    "Nutanix": {
        "url": "https://www.nutanix.com/company/careers/open-positions",
        "entry_level_url": "https://www.nutanix.com/company/careers/open-positions",
    },
    "Carvana": {
        "url": "https://boards.greenhouse.io/carvana",
        "entry_level_url": "https://boards.greenhouse.io/carvana",
    },
    "Cummins": {
        "url": "https://cummins.jobs/",
        "entry_level_url": "https://cummins.jobs/",
    },
    "HCLTech": {
        "url": "https://www.hcltech.com/careers",
        "entry_level_url": "https://www.hcltech.com/careers",
    },
    "EPAM Systems": {
        "url": "https://www.epam.com/careers/job-listings",
        "entry_level_url": "https://www.epam.com/careers/job-listings",
    },
    "Yum! Brands": {
        "url": "https://www.yum.com/wps/portal/yumbrands/Yumbrands/careers/",
        "entry_level_url": "https://www.yum.com/wps/portal/yumbrands/Yumbrands/careers/",
    },
    "Northern Trust": {
        "url": "https://www.northerntrust.com/united-states/about-us/careers/career-opportunities",
        "entry_level_url": "https://www.northerntrust.com/united-states/about-us/careers/career-opportunities",
    },
    "CME Group": {
        "url": "https://www.cmegroup.com/careers/job-search.html",
        "entry_level_url": "https://www.cmegroup.com/careers/job-search.html",
    },
    "Ciena": {
        "url": "https://www.ciena.com/about/careers/",
        "entry_level_url": "https://ciena.wd5.myworkdayjobs.com/Careers",
    },
    "TransUnion": {
        "url": "https://transunion.wd5.myworkdayjobs.com/TransUnion",
        "entry_level_url": "https://transunion.wd5.myworkdayjobs.com/TransUnion?q=software",
    },
    "AIG": {
        "url": "https://aig.wd1.myworkdayjobs.com/aig",
        "entry_level_url": "https://aig.wd1.myworkdayjobs.com/early_careers",
    },
    "Fifth Third Bancorp": {
        "url": "https://jobs.53.com/",
        "entry_level_url": "https://jobs.53.com/",
    },
    "nCino": {
        "url": "https://www.ncino.com/careers",
        "entry_level_url": "https://www.ncino.com/careers",
    },
    "Hexagon": {
        "url": "https://careers.hexagon.com/",
        "entry_level_url": "https://careers.hexagon.com/",
    },
    "Veritas Technologies": {
        "url": "https://www.veritas.com/company/careers.html",
        "entry_level_url": "https://www.veritas.com/company/careers.html",
    },
    "Mandiant": {
        "url": "https://www.google.com/about/careers/applications/jobs/results/?q=Mandiant",
        "entry_level_url": "https://www.google.com/about/careers/applications/jobs/results/?q=Mandiant%20software",
    },
    "Check Point Software": {
        "url": "https://careers.checkpoint.com/index.php",
        "entry_level_url": "https://careers.checkpoint.com/index.php",
    },
    "Alteryx": {
        "url": "https://www.alteryx.com/careers",
        "entry_level_url": "https://www.alteryx.com/careers",
    },
    "PACCAR": {
        "url": "https://www.paccar.com/careers",
        "entry_level_url": "https://www.paccar.com/careers",
    },
    "Mercedes-Benz USA": {
        "url": "https://jobs.mercedes-benz.com/",
        "entry_level_url": "https://jobs.mercedes-benz.com/",
    },
    "Toyota North America": {
        "url": "https://www.toyota.com/usa/careers",
        "entry_level_url": "https://www.toyota.com/usa/careers",
    },
    "Nissan North America": {
        "url": "https://nissan-nna.eightfold.ai/careers",
        "entry_level_url": "https://nissan-nna.eightfold.ai/careers",
    },
    "Gartner": {
        "url": "https://jobs.gartner.com/go/Information-Technology-Jobs/8965800/",
        "entry_level_url": "https://jobs.gartner.com/go/Information-Technology-Jobs/8965800/",
    },
    "KMS Technology": {
        "url": "https://kms-technology.com/careers",
        "entry_level_url": "https://kms-technology.com/careers",
    },
    "Porsche Cars North America": {
        "url": "https://jobs.porsche.com/",
        "entry_level_url": "https://jobs.porsche.com/",
    },
    "Mercedes-Benz R&D North America": {
        "url": "https://jobs.mercedes-benz.com/",
        "entry_level_url": "https://jobs.mercedes-benz.com/",
    },
    "Digital Realty": {
        "url": "https://jobs.digitalrealty.com/",
        "entry_level_url": "https://jobs.digitalrealty.com/",
    },
    "Iron Mountain": {
        "url": "https://jobs.ironmountain.com/",
        "entry_level_url": "https://jobs.ironmountain.com/",
    },
    "Georgia Power": {
        "url": "https://southerncompany.jobs/",
        "entry_level_url": "https://southerncompany.jobs/",
    },
    "Newmark": {
        "url": "https://www.nmrk.com/company/careers",
        "entry_level_url": "https://www.nmrk.com/company/careers",
    },
    "Primerica": {
        "url": "https://careers.primerica.com/",
        "entry_level_url": "https://careers.primerica.com/",
    },
    "Acuity Brands": {
        "url": "https://www.acuitybrands.com/about-us/careers",
        "entry_level_url": "https://www.acuitybrands.com/about-us/careers",
    },
    "PulteGroup": {
        "url": "https://www.pultegroup.com/careers",
        "entry_level_url": "https://www.pultegroup.com/careers",
    },
    "Ameris Bank": {
        "url": "https://www.amerisbank.com/",
        "entry_level_url": "https://www.amerisbank.com/",
    },
    "Kyriba": {
        "url": "https://www.kyriba.com/company/careers/",
        "entry_level_url": "https://www.kyriba.com/company/careers/",
    },
    "Planful": {
        "url": "https://planful.com/company/careers/",
        "entry_level_url": "https://planful.com/company/careers/",
    },
    "Couchbase": {
        "url": "https://www.couchbase.com/careers",
        "entry_level_url": "https://www.couchbase.com/careers",
    },
    "X Corp": {
        "url": "https://careers.x.com/en",
        "entry_level_url": "https://careers.x.com/en",
    },
    "Manheim": {
        "url": "https://jobs.coxenterprises.com/",
        "entry_level_url": "https://jobs.coxenterprises.com/",
    },
    "Kelley Blue Book": {
        "url": "https://jobs.coxenterprises.com/",
        "entry_level_url": "https://jobs.coxenterprises.com/",
    },
    "Volkswagen Group of America": {
        "url": "https://www.vw.com/en.html",
        "entry_level_url": "https://www.vw.com/en.html",
    },
    "Audi of America": {
        "url": "https://www.audiusa.com/us/web/en.html",
        "entry_level_url": "https://www.audiusa.com/us/web/en.html",
    },
    "Volvo Cars USA": {
        "url": "https://job.volvocars.com/",
        "entry_level_url": "https://job.volvocars.com/",
    },
    "Bayer": {
        "url": "https://jobs.bayer.com/",
        "entry_level_url": "https://jobs.bayer.com/",
    },
    "Air Products": {
        "url": "https://www.airproducts.com/company/careers",
        "entry_level_url": "https://www.airproducts.com/company/careers",
    },
    "Linde": {
        "url": "https://www.linde.com/careers/job-search",
        "entry_level_url": "https://www.linde.com/careers/job-search",
    },
    "Saint-Gobain": {
        "url": "https://www.saint-gobain-northamerica.com/careers/",
        "entry_level_url": "https://www.saint-gobain-northamerica.com/careers/",
    },
    "Hitachi": {
        "url": "https://careers.hitachi.com/",
        "entry_level_url": "https://careers.hitachi.com/",
    },
    "Mitsubishi Heavy Industries": {
        "url": "https://careers.mhi.com/",
        "entry_level_url": "https://careers.mhi.com/",
    },
    "Corning": {
        "url": "https://corningjobs.corning.com/",
        "entry_level_url": "https://corningjobs.corning.com/",
    },
    "PPG Industries": {
        "url": "https://careers.ppg.com/",
        "entry_level_url": "https://careers.ppg.com/",
    },
    "Atlanta Gas Light": {
        "url": "https://southerncompany.jobs/",
        "entry_level_url": "https://southerncompany.jobs/",
    },
    "Maersk": {
        "url": "https://www.maersk.com/careers/vacancies",
        "entry_level_url": "https://www.maersk.com/careers/vacancies",
    },
    "RXO": {
        "url": "https://jobs.rxo.com/",
        "entry_level_url": "https://jobs.rxo.com/",
    },
    "Advance Auto Parts": {
        "url": "https://jobs.advanceautoparts.com/",
        "entry_level_url": "https://jobs.advanceautoparts.com/",
    },
    "Williams-Sonoma": {
        "url": "https://www.williams-sonomainc.com/careers/",
        "entry_level_url": "https://www.williams-sonomainc.com/careers/",
    },
    "RH": {
        "url": "https://jobs.lever.co/rh",
        "entry_level_url": "https://jobs.lever.co/rh",
    },
    "Adidas": {
        "url": "https://jobs.adidas-group.com/",
        "entry_level_url": "https://jobs.adidas-group.com/",
    },
    "Levi Strauss": {
        "url": "https://www.levistrauss.com/careers-landing/",
        "entry_level_url": "https://www.levistrauss.com/careers-landing/",
    },
    "Lululemon": {
        "url": "https://shop.lululemon.com/story/_/N-1z141yw",
        "entry_level_url": "https://careers.lululemon.com/en_US/careers",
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
    for name, urls in ROUND2.items():
        companies[name] = {**urls, "heuristic": False, "fixed": True, "round": 2}
    careers["companies"] = companies
    careers["count"] = len(companies)
    MAP_PATH.write_text(json.dumps(careers, indent=2), encoding="utf-8")

    text = CONFIG_PATH.read_text(encoding="utf-8")
    for name, urls in ROUND2.items():
        text = patch_config(text, name, urls)
    CONFIG_PATH.write_text(text, encoding="utf-8")
    print(f"Applied round-2 fixes for {len(ROUND2)} companies")


if __name__ == "__main__":
    main()
