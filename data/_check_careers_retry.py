import json
import concurrent.futures
import urllib.request
import ssl
from pathlib import Path

# Retries / fixes for previously failed or 403 bot-blocked URLs
candidates = {
    "Akamai": [
        "https://www.akamai.com/careers",
        "https://jobs.akamai.com/en/sites/CX_1/jobs",
    ],
    "Yum! Brands": ["https://jobs.yum.com/", "https://www.yum.com/careers/"],
    "AIG": [
        "https://aig.wd1.myworkdayjobs.com/aig",
        "https://www.aig.com/home/careers",
        "https://www.aig.com/careers",
    ],
    "nCino": [
        "https://boards.greenhouse.io/ncino",
        "https://job-boards.greenhouse.io/ncino",
        "https://www.ncino.com/company/careers",
    ],
    "Hexagon": [
        "https://hexagon.com/about/careers",
        "https://hexagon.com/company/careers",
        "https://careers.hexagon.com/?locale=en_US",
        "https://careers.hexagon.com/search/?q=&",
    ],
    "Alteryx": [
        "https://www.alteryx.com/about-us/careers",
        "https://boards.greenhouse.io/alteryx",
        "https://job-boards.greenhouse.io/alteryx",
    ],
    "Zillow": [
        "https://zillow.wd1.myworkdayjobs.com/Zillow_Group_External",
        "https://www.zillowgroup.com/careers/",
        "https://boards.greenhouse.io/zillow",
    ],
    "BMW Manufacturing": [
        "https://www.bmwgroup.jobs/us/en/locations/location-spartanburg.html",
        "https://www.bmwgroup.jobs/us/en.html",
    ],
    "Toyota North America": [
        "https://toyota.wd503.myworkdayjobs.com/TMNA",
        "https://www.toyotacareers.com/",
    ],
    "Nissan North America": [
        "https://www.nissanmotor.jobs/americas/",
        "https://nissan.wd1.myworkdayjobs.com/NNA_External",
    ],
    "American Airlines": [
        "https://jobs.aa.com/search/",
        "https://aa.wd1.myworkdayjobs.com/AA_External",
        "https://www.aa.com/i18n/customer-service/about-us/careers.jsp",
    ],
    "Gartner": [
        "https://gartner.wd5.myworkdayjobs.com/Gartner_Careers",
        "https://www.gartner.com/en/careers",
        "https://jobs.gartner.com/search/",
    ],
    "KMS Technology": [
        "https://www.kms-technology.com/careers",
        "https://kms-technology.com/careers/",
        "https://boards.greenhouse.io/kmstechnology",
    ],
    "Mercedes-Benz R&D North America": [
        "https://jobs.lever.co/MBRDNA",
        "https://www.mbrdna.com/",
    ],
    "Digital Realty": [
        "https://careers.digitalrealty.com/",
        "https://www.digitalrealty.com/about/careers",
    ],
    "Iron Mountain": [
        "https://jobs.ironmountain.com/",
        "https://ironmountain.wd5.myworkdayjobs.com/IronMountainCareers",
        "https://www.ironmountain.com/about-us/careers",
    ],
    "Georgia Power": [
        "https://southerncompany.wd1.myworkdayjobs.com/SouthernCoCareers",
        "https://www.georgiapower.com/company/careers.html",
        "https://careers.southerncompany.com/search/",
    ],
    "Newmark": [
        "https://www.nmrk.com/careers",
        "https://careers.nmrk.com/",
        "https://www.newmark.com/careers",
    ],
    "Primerica": [
        "https://primerica.wd1.myworkdayjobs.com/PRI",
        "https://www.primerica.com/public/careers.html",
    ],
    "PulteGroup": [
        "https://www.pultegroupinc.com/careers/default.aspx",
        "https://jobs.pultegroup.com/",
        "https://pulte.wd1.myworkdayjobs.com/PulteGroup",
    ],
    "Ameris Bank": [
        "https://www.amerisbank.com/About-Us/Careers",
        "https://amerisbank.wd1.myworkdayjobs.com/AmerisBank",
        "https://www.amerisbank.com/careers",
    ],
    "Kyriba": [
        "https://www.kyriba.com/company/careers/",
        "https://boards.greenhouse.io/kyriba",
        "https://job-boards.greenhouse.io/kyriba",
    ],
    "Planful": [
        "https://www.planful.com/company/careers/",
        "https://boards.greenhouse.io/planful",
        "https://job-boards.greenhouse.io/planful",
        "https://planful.com/company/careers/",
    ],
    "Couchbase": [
        "https://www.couchbase.com/careers",
        "https://boards.greenhouse.io/couchbase",
        "https://job-boards.greenhouse.io/couchbase",
    ],
    "X Corp": [
        "https://careers.x.com/",
        "https://boards.greenhouse.io/x",
        "https://job-boards.greenhouse.io/x",
        "https://x.com/careers",
    ],
    "Manheim": [
        "https://jobs.coxenterprises.com/",
        "https://jobs.coxenterprises.com/en/jobs/?search=Manheim",
        "https://www.manheim.com/about/careers",
    ],
    "Kelley Blue Book": [
        "https://jobs.coxenterprises.com/",
        "https://jobs.coxenterprises.com/en/jobs/?search=Kelley%20Blue%20Book",
    ],
    "AutoTrader": [
        "https://jobs.coxenterprises.com/",
        "https://jobs.coxenterprises.com/en/jobs/?search=Autotrader",
    ],
    "Volkswagen Group of America": [
        "https://www.vw.com/en/careers.html",
        "https://www.vwgroupcareers.com/",
        "https://jobs.vw.com/",
        "https://www.volkswagengroupofamerica.com/careers",
    ],
    "Audi of America": [
        "https://www.audiusa.com/us/web/en/career.html",
        "https://www.audi.com/en/careers.html",
        "https://audi.wd1.myworkdayjobs.com/en-US/external",
    ],
    "Volvo Cars USA": [
        "https://www.volvocars.com/us/careers/",
        "https://jobs.volvocars.com/",
        "https://careers.volvocars.com/",
    ],
    "Linde": [
        "https://www.linde.com/careers",
        "https://lindecareers.com/",
        "https://www.lindeplc.com/careers",
    ],
    "Saint-Gobain": [
        "https://www.saint-gobain-northamerica.com/careers",
        "https://joinus.saint-gobain.com/",
        "https://www.saint-gobain.com/en/careers",
    ],
    "Daikin": [
        "https://careers.daikinapplied.com/",
        "https://daikinapplied.wd1.myworkdayjobs.com/DaikinApplied",
        "https://www.daikin.com/careers",
        "https://www.daikincomfort.com/careers",
    ],
    "Corning": [
        "https://corningjobs.corning.com/",
        "https://www.corning.com/worldwide/en/careers.html",
    ],
    "PPG Industries": [
        "https://careers.ppg.com/us/en/",
        "https://careers.ppg.com/us/en/home",
    ],
    "Penske Logistics": [
        "https://jobs.penske.com/",
        "https://www.gopenske.com/careers/",
        "https://penske.wd1.myworkdayjobs.com/Penske",
    ],
    "Knight-Swift Transportation": [
        "https://www.knighttrans.com/careers/",
        "https://jobs.knight-swift.com/",
        "https://www.knight-swift.com/careers",
    ],
    "RXO": [
        "https://rxo.wd501.myworkdayjobs.com/rxojobs",
        "https://jobs.rxo.com/",
    ],
    "RH": [
        "https://rh.com/careers",
        "https://boards.greenhouse.io/rh",
        "https://job-boards.greenhouse.io/restorationhardware",
        "https://www.rh.com/us/en/careers",
    ],
    "Puma": [
        "https://about.puma.com/en/careers",
        "https://careers.puma.com/",
        "https://jobs.puma.com/",
    ],
    "Levi Strauss": [
        "https://levistraussandco.wd5.myworkdayjobs.com/External",
        "https://www.levistrauss.com/careers-landing/",
        "https://www.levistrauss.com/life-at-lsco/",
    ],
    "Roper Technologies": [
        "https://www.ropertech.com/careers",
        "https://www.ropertechnologies.com/careers/",
    ],
    "Worldpay": [
        "https://jobs.globalpayments.com/",
        "https://www.worldpay.com/en-us/careers",
        "https://www.fisglobal.com/en/careers",
    ],
    "Trimble": ["https://careers.trimble.com/"],
    "Eaton": [
        "https://eaton.wd1.myworkdayjobs.com/External",
        "https://www.eaton.com/us/en-us/company/careers.html",
        "https://jobs.eaton.com/",
    ],
    "CME Group": [
        "https://www.cmegroup.com/careers.html",
        "https://cme.wd1.myworkdayjobs.com/CME",
        "https://jobs.cmegroup.com/",
    ],
    "TransUnion": [
        "https://transunion.wd5.myworkdayjobs.com/TransUnion",
        "https://www.transunion.com/about-us/careers",
        "https://careers.transunion.com/",
    ],
    "Bayer": [
        "https://jobs.bayer.com/",
        "https://career.bayer.us/",
        "https://www.bayer.com/en/careers",
    ],
    "Mitsubishi Heavy Industries": [
        "https://www.mhi.com/company/employment",
        "https://careers.mhi.com/",
        "https://www.mhi.com/careers",
        "https://mhia.wd1.myworkdayjobs.com/MHI",
    ],
    "Caterpillar": [
        "https://cat.wd5.myworkdayjobs.com/CaterpillarCareers",
        "https://www.caterpillar.com/en/careers.html",
    ],
    "HCA Healthcare": [
        "https://careers.hcahealthcare.com/",
        "https://hca.wd1.myworkdayjobs.com/HCA_Careers",
    ],
    "McDonald's": [
        "https://mcdonalds.wd5.myworkdayjobs.com/McDonalds",
        "https://corporate.mcdonalds.com/corpmcd/careers.html",
        "https://careers.mcdonalds.com/",
    ],
    "Ericsson": [
        "https://jobs.ericsson.com/",
        "https://www.ericsson.com/en/careers",
    ],
    "Ameris Bancorp": [
        "https://www.amerisbank.com/About-Us/Careers",
        "https://www.amerisbank.com/About/Careers",
    ],
    "Nutanix": [
        "https://www.nutanix.com/company/careers",
        "https://jobs.lever.co/nutanix",
        "https://boards.greenhouse.io/nutanix",
    ],
    "Carvana": [
        "https://www.carvana.com/jobs",
        "https://boards.greenhouse.io/carvana",
        "https://job-boards.greenhouse.io/carvana",
    ],
    "Cummins": [
        "https://cummins.jobs/",
        "https://www.cummins.com/careers",
        "https://cummins.wd5.myworkdayjobs.com/Cummins",
    ],
    "EPAM Systems": [
        "https://www.epam.com/careers",
        "https://anywhere.epam.com/jobs",
        "https://www.epam.com/careers/job-listings",
    ],
    "Ciena": [
        "https://ciena.wd5.myworkdayjobs.com/Careers",
        "https://www.ciena.com/about/careers",
    ],
    "Acuity Brands": [
        "https://acuitybrands.wd1.myworkdayjobs.com/AcuityBrands",
        "https://www.acuitybrands.com/about-us/careers",
    ],
    "Hitachi": [
        "https://www.hitachi.com/en/careers/",
        "https://careers.hitachi.com/",
        "https://www.hitachi.us/careers/",
    ],
}

ctx = ssl.create_default_context()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"}


def check_one(url):
    try:
        req = urllib.request.Request(url, method="GET", headers=UA)
        with urllib.request.urlopen(req, timeout=18, context=ctx) as r:
            return int(r.status), r.geturl()
    except Exception as e:
        code = getattr(e, "code", None)
        return code or type(e).__name__, str(e)[:120]


def find_best(name_urls):
    name, urls = name_urls
    for url in urls:
        status, info = check_one(url)
        ok = isinstance(status, int) and 200 <= status < 400
        print(f"{status}\t{name}\t{url}")
        if ok:
            return name, url, status, info
    return name, urls[0], "FAIL", "none ok"


results = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    for name, url, status, info in ex.map(find_best, candidates.items()):
        results[name] = {"url": url, "status": status, "info": info}

ok = {k: v for k, v in results.items() if isinstance(v["status"], int) and 200 <= v["status"] < 400}
print("\nFIXED OK", len(ok), "/", len(candidates))
for k, v in results.items():
    if k not in ok:
        print("STILL FAIL", k, v)

Path(r"c:\Users\OWNER\Desktop\DevProjects\southeast-tech-internships-2026-2027\data\_careers_retry.json").write_text(
    json.dumps(results, indent=2), encoding="utf-8"
)
