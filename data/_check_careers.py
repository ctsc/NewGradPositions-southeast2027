import json
import concurrent.futures
import urllib.request
import ssl
from pathlib import Path

candidates = {
    "Broadcom": "https://broadcom.wd1.myworkdayjobs.com/External_Career",
    "3M": "https://3m.wd1.myworkdayjobs.com/Search",
    "Akamai": "https://jobs.akamai.com/en/sites/CX_1/jobs",
    "Kellanova": "https://jobs.kellanova.com/",
    "Yum! Brands": "https://careers.yum.com/",
    "AppLovin": "https://boards.greenhouse.io/applovin",
    "RELX": "https://www.relx.com/careers",
    "Verisk": "https://www.verisk.com/company/careers/",
    "AIG": "https://www.aig.com/about-us/careers",
    "Allstate": "https://www.allstate.com/careers",
    "PNC Financial Services": "https://careers.pnc.com/global/en",
    "U.S. Bancorp": "https://careers.usbank.com/global/en/",
    "Fifth Third Bancorp": "https://fifththird.wd5.myworkdayjobs.com/53careers",
    "Cboe Global Markets": "https://www.cboe.com/about/careers/",
    "nCino": "https://www.ncino.com/company/careers",
    "Guidewire Software": "https://www.guidewire.com/careers",
    "IQVIA": "https://jobs.iqvia.com/",
    "Dassault Systèmes": "https://careers.3ds.com/",
    "Hexagon": "https://careers.hexagon.com/",
    "Bentley Systems": "https://www.bentley.com/careers/",
    "Tanium": "https://job-boards.greenhouse.io/tanium",
    "Veritas Technologies": "https://www.veritas.com/company/careers",
    "Proofpoint": "https://www.proofpoint.com/us/company/careers",
    "Mandiant": "https://www.mandiant.com/company/careers",
    "Check Point Software": "https://careers.checkpoint.com/",
    "Qualys": "https://www.qualys.com/company/careers/",
    "Redis": "https://redis.io/careers/",
    "Cloudera": "https://www.cloudera.com/careers.html",
    "SAS": "https://www.sas.com/en_us/careers.html",
    "DataRobot": "https://www.datarobot.com/careers/",
    "Alteryx": "https://www.alteryx.com/company/careers",
    "Automation Anywhere": "https://www.automationanywhere.com/company/careers",
    "Sprinklr": "https://www.sprinklr.com/careers/",
    "Smartsheet": "https://www.smartsheet.com/careers",
    "Roku": "https://www.weareroku.com/",
    "Unity Software": "https://careers.unity.com/",
    "Take-Two Interactive": "https://www.take2games.com/careers/",
    "Match Group": "https://www.mtch.com/careers",
    "Zillow": "https://www.zillow.com/careers/",
    "Volvo Group": "https://www.volvogroup.com/en/careers.html",
    "PACCAR": "https://www.paccar.com/careers/",
    "Komatsu": "https://www.komatsu.com/en/careers/",
    "Mercedes-Benz USA": "https://www.mbusa.com/en/careers",
    "BMW Manufacturing": "https://www.bmwusfactory.com/careers/",
    "Toyota North America": "https://www.toyota.com/usa/careers/",
    "Honda North America": "https://careers.honda.com/",
    "Nissan North America": "https://www.nissanusa.com/careers.html",
    "Hyundai Motor America": "https://www.hyundaiusa.com/us/en/careers",
    "American Airlines": "https://jobs.aa.com/",
    "United Airlines": "https://careers.united.com/",
    "LTIMindtree": "https://www.ltimindtree.com/careers/",
    "Globant": "https://www.globant.com/careers",
    "ZS": "https://www.zs.com/careers",
    "Gartner": "https://jobs.gartner.com/",
    "Forrester": "https://www.forrester.com/careers/",
    "Bain & Company": "https://www.bain.com/careers/",
    "Korn Ferry": "https://www.kornferry.com/careers",
    "Paycom": "https://www.paycom.com/careers/",
    "Paylocity": "https://www.paylocity.com/company/careers/",
    "Workhuman": "https://www.workhuman.com/company/careers/",
    "Paycor": "https://www.paycor.com/company/careers/",
    "TriNet": "https://www.trinet.com/about-us/careers",
    "ManpowerGroup": "https://www.manpowergroup.com/careers",
    "Randstad": "https://www.randstad.com/jobs/",
    "Aptos": "https://www.aptos.com/careers",
    "KMS Technology": "https://www.kms-technology.com/careers/",
    "Crunchtime": "https://www.crunchtime.com/careers",
    "LeaseQuery": "https://leasequery.com/careers/",
    "Terminus": "https://terminus.com/careers/",
    "Sparq": "https://www.teamsparq.com/careers",
    "Porsche Cars North America": "https://jobs.porsche.com/",
    "Mercedes-Benz R&D North America": "https://www.mbrdna.com/careers/",
    "T5 Data Centers": "https://t5datacenters.com/careers/",
    "Digital Realty": "https://www.digitalrealty.com/about/careers",
    "Crown Castle": "https://www.crowncastle.com/careers",
    "Iron Mountain": "https://www.ironmountain.com/careers",
    "Georgia Power": "https://careers.southerncompany.com/",
    "Newmark": "https://www.nmrk.com/careers",
    "Primerica": "https://www.primerica.com/public/careers.html",
    "Vestis": "https://www.vestis.com/careers/",
    "PulteGroup": "https://www.pultegroup.com/careers",
    "Weyerhaeuser": "https://www.weyerhaeuser.com/careers/",
    "Novelis": "https://www.novelis.com/careers/",
    "Ameris Bank": "https://www.amerisbank.com/About/Careers",
    "Aderant": "https://www.aderant.com/company/careers/",
    "Kyriba": "https://www.kyriba.com/careers/",
    "OneStream": "https://www.onestream.com/careers/",
    "Planful": "https://planful.com/careers/",
    "Medallia": "https://www.medallia.com/careers/",
    "Couchbase": "https://www.couchbase.com/careers/",
    "Braze": "https://www.braze.com/company/careers",
    "Valve": "https://www.valvesoftware.com/en/jobs",
    "Ubisoft": "https://www.ubisoft.com/en-us/company/careers",
    "X Corp": "https://careers.x.com/",
    "Manheim": "https://careers.coxautoinc.com/",
    "Kelley Blue Book": "https://careers.coxautoinc.com/",
    "CarNow": "https://www.carnow.com/careers",
    "Volkswagen Group of America": "https://www.vw.com/en/careers.html",
    "Audi of America": "https://www.audiusa.com/us/web/en/career.html",
    "Volvo Cars USA": "https://www.volvocars.com/us/careers/",
    "Air Products": "https://www.airproducts.com/careers",
    "Linde": "https://www.linde.com/careers",
    "Saint-Gobain": "https://www.saint-gobain.com/en/careers",
    "Mitsubishi Electric": "https://www.mitsubishielectric.com/en/careers/",
    "Daikin": "https://careers.daikin.com/",
    "Vertiv": "https://www.vertiv.com/en-us/about/careers/",
    "Corning": "https://www.corning.com/careers",
    "PPG Industries": "https://www.ppg.com/en-US/careers",
    "Atlanta Gas Light": "https://www.atlantagaslight.com/company/careers",
    "Penske Logistics": "https://jobs.penske.com/",
    "Ryder System": "https://ryder.com/careers",
    "J.B. Hunt Transport Services": "https://www.jbhunt.com/careers",
    "Expeditors International": "https://www.expeditors.com/careers",
    "Kuehne+Nagel": "https://jobs.kuehne-nagel.com/",
    "Schneider National": "https://schneiderjobs.com/",
    "Old Dominion Freight Line": "https://www.odfl.com/us/en/careers.html",
    "Saia": "https://www.saia.com/careers",
    "Knight-Swift Transportation": "https://www.knight-swift.com/careers/",
    "RXO": "https://www.rxo.com/careers/",
    "ArcBest": "https://arcb.com/careers",
    "GXO Logistics": "https://jobs.gxo.com/",
    "Walgreens Boots Alliance": "https://jobs.walgreens.com/",
    "Walgreens": "https://jobs.walgreens.com/",
    "Ahold Delhaize USA": "https://careers.aholddelhaize.com/",
    "Advance Auto Parts": "https://jobs.advanceautoparts.com/",
    "The Container Store": "https://www.containerstore.com/careers",
    "Williams-Sonoma": "https://www.williams-sonomainc.com/careers/",
    "RH": "https://rh.com/us/en/careers",
    "Macy's": "https://www.macysjobs.com/",
    "Adidas": "https://careers.adidas-group.com/",
    "Puma": "https://about.puma.com/en/careers",
    "Levi Strauss": "https://www.levistrauss.com/careers/",
    "VF Corporation": "https://www.vfc.com/careers",
    "Johnson Controls": "https://jobs.johnsoncontrols.com/",
    "Carrier Global": "https://jobs.carrier.com/",
    "Roper Technologies": "https://www.ropertech.com/careers/",
    "Bristol Myers Squibb": "https://careers.bms.com/",
    "Stryker": "https://careers.stryker.com/",
    "Marriott International": "https://careers.marriott.com/",
    "Hilton": "https://jobs.hilton.com/",
    "Arm": "https://careers.arm.com/",
    "HP Inc.": "https://jobs.hp.com/",
    "Worldpay": "https://www.worldpay.com/en/careers",
    "Trimble": "https://www.trimble.com/en/our-company/careers",
    "Eaton": "https://www.eaton.com/us/en-us/company/careers.html",
    "Starbucks": "https://www.starbucks.com/careers/",
    "HCLTech": "https://www.hcltech.com/careers",
    "Northern Trust": "https://www.northerntrust.com/united-states/about-us/careers",
    "CME Group": "https://www.cmegroup.com/careers.html",
    "TransUnion": "https://careers.transunion.com/",
    "Citizens Financial Group": "https://jobs.citizensbank.com/",
    "Southwest Airlines": "https://careers.southwestair.com/",
    "OneDigital": "https://www.onedigital.com/careers/",
    "AutoTrader": "https://careers.coxautoinc.com/",
    "TrueCar": "https://www.truecar.com/careers/",
    "Bayer": "https://career.bayer.com/",
    "Mitsubishi Heavy Industries": "https://www.mhi.com/company/employment",
    "XPO": "https://jobs.xpo.com/",
    "C.H. Robinson": "https://jobs.chrobinson.com/",
    "Maersk": "https://www.maersk.com/careers",
    "Publix": "https://corporate.publix.com/careers",
    "Lululemon": "https://careers.lululemon.com/",
    "Caterpillar": "https://careers.caterpillar.com/",
    "HCA Healthcare": "https://careers.hcahealthcare.com/",
    "McDonald's": "https://careers.mcdonalds.com/",
    "Nokia": "https://www.nokia.com/careers/",
    "Ericsson": "https://www.ericsson.com/en/careers",
    "Ameris Bancorp": "https://www.amerisbank.com/About/Careers",
    "Nutanix": "https://www.nutanix.com/careers",
    "Carvana": "https://www.carvana.com/careers",
    "Cummins": "https://www.cummins.com/careers",
    "EPAM Systems": "https://www.epam.com/careers",
    "Ciena": "https://www.ciena.com/careers",
    "Acuity Brands": "https://www.acuitybrands.com/careers",
    "Hitachi": "https://careers.hitachi.com/",
}

ctx = ssl.create_default_context()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def check(item):
    name, url = item
    try:
        req = urllib.request.Request(url, method="GET", headers=UA)
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            return name, url, int(r.status), r.geturl()
    except Exception as e:
        code = getattr(e, "code", None)
        return name, url, code or type(e).__name__, str(e)[:160]


results = {}
with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
    for name, url, status, info in ex.map(check, candidates.items()):
        results[name] = {"url": url, "status": status, "info": info}
        print(f"{status}\t{name}\t{url}")

ok = {
    k: v
    for k, v in results.items()
    if isinstance(v["status"], int) and 200 <= v["status"] < 400
}
print("\nOK", len(ok), "/", len(candidates))
fail = {k: v for k, v in results.items() if k not in ok}
print("FAIL", len(fail))
for k, v in fail.items():
    print("FAIL", k, v["status"], v["url"])

out = Path(__file__).with_name("_careers_check.json")
out.write_text(json.dumps(results, indent=2), encoding="utf-8")
print("wrote", out)
