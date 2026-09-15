import json
import concurrent.futures
import urllib.request
import ssl
from pathlib import Path

candidates = {
    "Akamai": [
        "https://fa-extu-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs",
        "https://www.akamai.com/company/careers",
    ],
    "nCino": [
        "https://jobs.ashbyhq.com/ncino",
        "https://boards.greenhouse.io/embed/job_board?for=ncino",
        "https://www.ncino.com/careers",
    ],
    "Hexagon": [
        "https://hexagon.com/company/careers",
        "https://jobs.smartrecruiters.com/Hexagon",
    ],
    "BMW Manufacturing": [
        "https://www.bmwgroup.jobs/us/en.html",
        "https://www.bmwgroup.jobs/",
    ],
    "American Airlines": [
        "https://jobs.aa.com/",
    ],
    "Gartner": [
        "https://jobs.gartner.com/",
        "https://www.gartner.com/en/about/careers",
        "https://gartner.wd5.myworkdayjobs.com/en-US/Gartner_Careers",
        "https://gartner.wd5.myworkdayjobs.com/en-US/External",
    ],
    "KMS Technology": [
        "https://careers.kms-technology.com/",
        "https://www.kms-technology.com/careers.html",
        "https://jobs.lever.co/kms-technology",
    ],
    "Digital Realty": [
        "https://jobs.smartrecruiters.com/DigitalRealty",
        "https://www.digitalrealty.com/careers",
        "http://careers.digitalrealty.com/",
    ],
    "Newmark": [
        "https://careers.newmark.com/",
        "https://www.nmrk.com/company/careers",
        "https://jobs.lever.co/newmark",
    ],
    "PulteGroup": [
        "https://www.pultegroupinc.com/careers",
        "https://careers.pulte.com/",
        "https://jobs.pulte.com/",
    ],
    "Ameris Bank": [
        "https://www.amerisbank.com/About/Careers.aspx",
        "https://recruiting.adp.com/srccar/public/RTI.home?c=1210401",
    ],
    "Planful": [
        "https://jobs.lever.co/planful",
        "https://jobs.ashbyhq.com/planful",
        "https://www.planful.com/about/careers/",
    ],
    "Couchbase": [
        "https://jobs.ashbyhq.com/couchbase",
        "https://jobs.lever.co/couchbase",
        "https://www.couchbase.com/company/careers/",
    ],
    "X Corp": [
        "https://careers.twitter.com/",
        "https://jobs.lever.co/x",
        "https://boards.greenhouse.io/twitter",
    ],
    "Manheim": [
        "https://jobs.coxenterprises.com/en/",
        "https://jobs.coxenterprises.com/en/jobs/",
    ],
    "Kelley Blue Book": [
        "https://jobs.coxenterprises.com/en/",
    ],
    "AutoTrader": [
        "https://jobs.coxenterprises.com/en/",
    ],
    "Saint-Gobain": [
        "https://jobs.saint-gobain.com/",
        "https://www.saint-gobain-northamerica.com/careers/",
        "https://joinus.saint-gobain.com/en",
    ],
    "RH": [
        "https://jobs.lever.co/rh",
        "https://boards.greenhouse.io/rhinc",
        "https://www.restorationhardware.com/careers",
        "https://jobs.ashbyhq.com/rh",
    ],
    "Puma": [
        "https://puma.wd502.myworkdayjobs.com/jobs_at_puma",
        "https://about.puma.com/en/this-is-puma/careers",
    ],
    "Roper Technologies": [
        "https://www.ropertech.com/careers/",
        "https://www.ropertech.com/about/careers",
    ],
    "CME Group": [
        "https://www.cmegroup.com/company/careers.html",
        "https://cme.wd1.myworkdayjobs.com/External",
        "https://cme.wd5.myworkdayjobs.com/CME_Careers",
    ],
    "Mitsubishi Heavy Industries": [
        "https://www.mhi.com/company/employment/recruit",
        "https://careers.mhiamerica.com/",
        "https://www.mhiae.com/careers",
    ],
    "HCA Healthcare": [
        "https://careers.hcahealthcare.com/search/",
        "https://hcahealthcare.com/careers/",
        "https://hcacareers.com/",
    ],
    "McDonald's": [
        "https://careers.mcdonalds.com/main/",
        "https://corporate.mcdonalds.com/corpmcd/our-company/careers.html",
        "https://mcdonalds.wd5.myworkdayjobs.com/en-US/McDonalds",
    ],
    "Ameris Bancorp": [
        "https://www.amerisbank.com/About/Careers.aspx",
    ],
    "Nutanix": [
        "https://nutanix.wd1.myworkdayjobs.com/NutanixCareers",
        "https://www.nutanix.com/company/careers/open-positions",
        "https://jobs.ashbyhq.com/nutanix",
    ],
    "Carvana": [
        "https://boards.greenhouse.io/carvanallc",
        "https://job-boards.greenhouse.io/carvanallc",
        "https://www.carvana.com/careers/openings",
        "https://jobs.ashbyhq.com/carvana",
    ],
    "Acuity Brands": [
        "https://www.acuitybrands.com/careers",
        "https://acuity.wd1.myworkdayjobs.com/External",
        "https://jobs.lever.co/acuitybrands",
    ],
    "Hitachi": [
        "https://careers.hitachi.com/search/?q=&locationsearch=",
        "https://www.hitachienergy.com/careers",
        "https://www.hitachivantara.com/en-us/company/careers.html",
    ],
    "Zillow": [
        "https://zillow.wd5.myworkdayjobs.com/Zillow_Group_External",
    ],
}

ctx = ssl.create_default_context()
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def check_one(url):
    try:
        req = urllib.request.Request(url, method="GET", headers=UA)
        with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
            return int(r.status), r.geturl()
    except Exception as e:
        code = getattr(e, "code", None)
        return code or type(e).__name__, str(e)[:120]


def find_best(item):
    name, urls = item
    for url in urls:
        status, info = check_one(url)
        print(f"{status}\t{name}\t{url}")
        if isinstance(status, int) and 200 <= status < 400:
            return name, url, status
    return name, urls[0], "FAIL"


results = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
    for name, url, status in ex.map(find_best, candidates.items()):
        results[name] = {"url": url, "status": status}

ok = {k: v for k, v in results.items() if isinstance(v["status"], int) and 200 <= v["status"] < 400}
print("\nOK", len(ok), "/", len(candidates))
for k, v in results.items():
    if k not in ok:
        print("FAIL", k, v)

Path(r"c:\Users\OWNER\Desktop\DevProjects\southeast-tech-internships-2026-2027\data\_careers_retry2.json").write_text(
    json.dumps(results, indent=2), encoding="utf-8"
)
