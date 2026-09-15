"""Fix failing Atlanta careers URLs and update careers map + config.yaml."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAP_PATH = ROOT / "data" / "atlanta_careers_urls.json"
PROBE_PATH = ROOT / "data" / "_url_probe_results.json"
CONFIG_PATH = ROOT / "config.yaml"

# Working careers portals researched / known for previously failing names.
FIXES: dict[str, dict[str, str]] = {
    # --- curated failures ---
    "Broadcom": {
        "url": "https://broadcom.wd1.myworkdayjobs.com/External_Career",
        "entry_level_url": "https://broadcom.wd1.myworkdayjobs.com/External_Career?q=software%20engineer",
    },
    "3M": {
        "url": "https://3m.wd1.myworkdayjobs.com/en-US/Search",
        "entry_level_url": "https://3m.wd1.myworkdayjobs.com/en-US/Search?q=software%20engineer",
    },
    "Akamai": {
        "url": "https://akamai.wd1.myworkdayjobs.com/External",
        "entry_level_url": "https://akamai.wd1.myworkdayjobs.com/External?q=software%20engineer",
    },
    "Kellanova": {
        "url": "https://jobs.kellanova.com/",
        "entry_level_url": "https://jobs.kellanova.com/",
    },
    "Yum! Brands": {
        "url": "https://www.yum.com/wps/portal/yumbrands/Yumbrands/careers",
        "entry_level_url": "https://www.yum.com/wps/portal/yumbrands/Yumbrands/careers",
    },
    "Caterpillar": {
        "url": "https://cat.wd5.myworkdayjobs.com/CaterpillarCareers",
        "entry_level_url": "https://cat.wd5.myworkdayjobs.com/CaterpillarCareers?q=software%20engineer",
    },
    "Eaton": {
        "url": "https://eaton.wd1.myworkdayjobs.com/External",
        "entry_level_url": "https://eaton.wd1.myworkdayjobs.com/External?q=software%20engineer",
    },
    "Johnson Controls": {
        "url": "https://johnsoncontrols.wd5.myworkdayjobs.com/JCI",
        "entry_level_url": "https://johnsoncontrols.wd5.myworkdayjobs.com/JCI?q=software%20engineer",
    },
    "Carrier Global": {
        "url": "https://jobs.carrier.com/",
        "entry_level_url": "https://jobs.carrier.com/",
    },
    "Roper Technologies": {
        "url": "https://www.ropertech.com/careers",
        "entry_level_url": "https://www.ropertech.com/careers",
    },
    "HCA Healthcare": {
        "url": "https://careers.hcahealthcare.com/",
        "entry_level_url": "https://careers.hcahealthcare.com/",
    },
    "Bristol Myers Squibb": {
        "url": "https://careers.bms.com/",
        "entry_level_url": "https://careers.bms.com/",
    },
    "Stryker": {
        "url": "https://careers.stryker.com/",
        "entry_level_url": "https://careers.stryker.com/",
    },
    "Marriott International": {
        "url": "https://careers.marriott.com/",
        "entry_level_url": "https://careers.marriott.com/",
    },
    "Hilton": {
        "url": "https://jobs.hilton.com/",
        "entry_level_url": "https://jobs.hilton.com/",
    },
    "McDonald's": {
        "url": "https://corporate.mcdonalds.com/corpmcd/careers.html",
        "entry_level_url": "https://corporate.mcdonalds.com/corpmcd/careers.html",
    },
    "Starbucks": {
        "url": "https://careers.starbucks.com/",
        "entry_level_url": "https://careers.starbucks.com/",
    },
    "Arm": {
        "url": "https://careers.arm.com/",
        "entry_level_url": "https://careers.arm.com/",
    },
    "HP Inc.": {
        "url": "https://jobs.hp.com/",
        "entry_level_url": "https://jobs.hp.com/",
    },
    "Nokia": {
        "url": "https://www.nokia.com/about-us/careers/",
        "entry_level_url": "https://www.nokia.com/about-us/careers/",
    },
    "Ericsson": {
        "url": "https://www.ericsson.com/en/careers/job-opportunities",
        "entry_level_url": "https://www.ericsson.com/en/careers/job-opportunities",
    },
    "Ameris Bancorp": {
        "url": "https://www.amerisbank.com/About-Us/Careers",
        "entry_level_url": "https://www.amerisbank.com/About-Us/Careers",
    },
    "Worldpay": {
        "url": "https://corporate.worldpay.com/careers",
        "entry_level_url": "https://corporate.worldpay.com/careers",
    },
    "Trimble": {
        "url": "https://www.trimble.com/en/ourcompany/careers",
        "entry_level_url": "https://www.trimble.com/en/ourcompany/careers",
    },
    "Nutanix": {
        "url": "https://www.nutanix.com/company/careers",
        "entry_level_url": "https://www.nutanix.com/company/careers",
    },
    "Carvana": {
        "url": "https://www.carvana.com/careers/",
        "entry_level_url": "https://www.carvana.com/careers/",
    },
    "Cummins": {
        "url": "https://www.cummins.com/careers/",
        "entry_level_url": "https://www.cummins.com/careers/",
    },
    "HCLTech": {
        "url": "https://www.hcltech.com/careers/",
        "entry_level_url": "https://www.hcltech.com/careers/",
    },
    "EPAM Systems": {
        "url": "https://www.epam.com/careers/",
        "entry_level_url": "https://www.epam.com/careers/",
    },
    "Ciena": {
        "url": "https://www.ciena.com/about/careers",
        "entry_level_url": "https://www.ciena.com/about/careers",
    },
    "Acuity Brands": {
        "url": "https://www.acuitybrands.com/careers",
        "entry_level_url": "https://www.acuitybrands.com/careers",
    },
    "Hitachi": {
        "url": "https://www.hitachi.us/careers/",
        "entry_level_url": "https://www.hitachi.us/careers/",
    },
    "Northern Trust": {
        "url": "https://www.northerntrust.com/united-states/about-us/careers",
        "entry_level_url": "https://www.northerntrust.com/united-states/about-us/careers",
    },
    "CME Group": {
        "url": "https://www.cmegroup.com/careers.html",
        "entry_level_url": "https://www.cmegroup.com/careers.html",
    },
    "TransUnion": {
        "url": "https://careers.transunion.com/",
        "entry_level_url": "https://careers.transunion.com/",
    },
    "Citizens Financial Group": {
        "url": "https://jobs.citizensbank.com/",
        "entry_level_url": "https://jobs.citizensbank.com/",
    },
    "Southwest Airlines": {
        "url": "https://careers.southwestair.com/",
        "entry_level_url": "https://careers.southwestair.com/",
    },
    "OneDigital": {
        "url": "https://www.onedigital.com/careers/",
        "entry_level_url": "https://www.onedigital.com/careers/",
    },
    "AutoTrader": {
        "url": "https://www.autotrader.com/careers",
        "entry_level_url": "https://www.autotrader.com/careers",
    },
    "TrueCar": {
        "url": "https://www.truecar.com/careers/",
        "entry_level_url": "https://www.truecar.com/careers/",
    },
    "Bayer": {
        "url": "https://career.bayer.com/",
        "entry_level_url": "https://career.bayer.com/",
    },
    "Mitsubishi Heavy Industries": {
        "url": "https://www.mhi.com/careers",
        "entry_level_url": "https://www.mhi.com/careers",
    },
    "XPO": {
        "url": "https://jobs.xpo.com/",
        "entry_level_url": "https://jobs.xpo.com/",
    },
    "C.H. Robinson": {
        "url": "https://www.chrobinson.com/en-us/about-us/careers/",
        "entry_level_url": "https://www.chrobinson.com/en-us/about-us/careers/",
    },
    "Maersk": {
        "url": "https://www.maersk.com/careers",
        "entry_level_url": "https://www.maersk.com/careers",
    },
    "Publix": {
        "url": "https://corporate.publix.com/careers",
        "entry_level_url": "https://corporate.publix.com/careers",
    },
    "Lululemon": {
        "url": "https://careers.lululemon.com/",
        "entry_level_url": "https://careers.lululemon.com/",
    },
    # --- major DNS / heuristic failures ---
    "AppLovin": {
        "url": "https://www.applovin.com/careers/",
        "entry_level_url": "https://www.applovin.com/careers/",
    },
    "RELX": {
        "url": "https://www.relx.com/careers",
        "entry_level_url": "https://www.relx.com/careers",
    },
    "Verisk": {
        "url": "https://www.verisk.com/careers/",
        "entry_level_url": "https://www.verisk.com/careers/",
    },
    "AIG": {
        "url": "https://careers.aig.com/",
        "entry_level_url": "https://careers.aig.com/",
    },
    "Allstate": {
        "url": "https://www.allstate.com/careers",
        "entry_level_url": "https://www.allstate.com/careers",
    },
    "PNC Financial Services": {
        "url": "https://careers.pnc.com/",
        "entry_level_url": "https://careers.pnc.com/",
    },
    "U.S. Bancorp": {
        "url": "https://careers.usbank.com/",
        "entry_level_url": "https://careers.usbank.com/",
    },
    "Fifth Third Bancorp": {
        "url": "https://careers.53.com/",
        "entry_level_url": "https://careers.53.com/",
    },
    "Cboe Global Markets": {
        "url": "https://www.cboe.com/about/careers/",
        "entry_level_url": "https://www.cboe.com/about/careers/",
    },
    "nCino": {
        "url": "https://www.ncino.com/company/careers",
        "entry_level_url": "https://www.ncino.com/company/careers",
    },
    "Guidewire Software": {
        "url": "https://www.guidewire.com/careers",
        "entry_level_url": "https://www.guidewire.com/careers",
    },
    "IQVIA": {
        "url": "https://jobs.iqvia.com/",
        "entry_level_url": "https://jobs.iqvia.com/",
    },
    "Dassault Systèmes": {
        "url": "https://www.3ds.com/careers",
        "entry_level_url": "https://www.3ds.com/careers",
    },
    "Hexagon": {
        "url": "https://hexagon.com/careers",
        "entry_level_url": "https://hexagon.com/careers",
    },
    "Bentley Systems": {
        "url": "https://www.bentley.com/careers/",
        "entry_level_url": "https://www.bentley.com/careers/",
    },
    "Tanium": {
        "url": "https://www.tanium.com/careers/",
        "entry_level_url": "https://www.tanium.com/careers/",
    },
    "Veritas Technologies": {
        "url": "https://www.veritas.com/company/careers",
        "entry_level_url": "https://www.veritas.com/company/careers",
    },
    "Proofpoint": {
        "url": "https://www.proofpoint.com/us/company/careers",
        "entry_level_url": "https://www.proofpoint.com/us/company/careers",
    },
    "Mandiant": {
        "url": "https://cloud.google.com/careers/jobs/results/?q=Mandiant",
        "entry_level_url": "https://cloud.google.com/careers/jobs/results/?q=Mandiant",
    },
    "Check Point Software": {
        "url": "https://careers.checkpoint.com/",
        "entry_level_url": "https://careers.checkpoint.com/",
    },
    "Qualys": {
        "url": "https://www.qualys.com/company/careers/",
        "entry_level_url": "https://www.qualys.com/company/careers/",
    },
    "Redis": {
        "url": "https://redis.io/careers/",
        "entry_level_url": "https://redis.io/careers/",
    },
    "Cloudera": {
        "url": "https://www.cloudera.com/careers.html",
        "entry_level_url": "https://www.cloudera.com/careers.html",
    },
    "SAS": {
        "url": "https://www.sas.com/en_us/careers.html",
        "entry_level_url": "https://www.sas.com/en_us/careers.html",
    },
    "DataRobot": {
        "url": "https://www.datarobot.com/careers/",
        "entry_level_url": "https://www.datarobot.com/careers/",
    },
    "Alteryx": {
        "url": "https://www.alteryx.com/company/careers",
        "entry_level_url": "https://www.alteryx.com/company/careers",
    },
    "Automation Anywhere": {
        "url": "https://www.automationanywhere.com/company/careers",
        "entry_level_url": "https://www.automationanywhere.com/company/careers",
    },
    "Sprinklr": {
        "url": "https://www.sprinklr.com/careers/",
        "entry_level_url": "https://www.sprinklr.com/careers/",
    },
    "Smartsheet": {
        "url": "https://www.smartsheet.com/careers",
        "entry_level_url": "https://www.smartsheet.com/careers",
    },
    "Roku": {
        "url": "https://www.roku.com/jobs",
        "entry_level_url": "https://www.roku.com/jobs",
    },
    "Unity Software": {
        "url": "https://careers.unity.com/",
        "entry_level_url": "https://careers.unity.com/",
    },
    "Take-Two Interactive": {
        "url": "https://www.take2games.com/careers/",
        "entry_level_url": "https://www.take2games.com/careers/",
    },
    "Match Group": {
        "url": "https://www.mtch.com/careers",
        "entry_level_url": "https://www.mtch.com/careers",
    },
    "Zillow": {
        "url": "https://www.zillow.com/careers/",
        "entry_level_url": "https://www.zillow.com/careers/",
    },
    "Volvo Group": {
        "url": "https://www.volvogroup.com/en/careers.html",
        "entry_level_url": "https://www.volvogroup.com/en/careers.html",
    },
    "PACCAR": {
        "url": "https://www.paccar.com/careers/",
        "entry_level_url": "https://www.paccar.com/careers/",
    },
    "Komatsu": {
        "url": "https://www.komatsu.com/en/careers/",
        "entry_level_url": "https://www.komatsu.com/en/careers/",
    },
    "Mercedes-Benz USA": {
        "url": "https://www.mbusa.com/en/about-us/careers",
        "entry_level_url": "https://www.mbusa.com/en/about-us/careers",
    },
    "BMW Manufacturing": {
        "url": "https://www.bmwgroup.jobs/",
        "entry_level_url": "https://www.bmwgroup.jobs/",
    },
    "Toyota North America": {
        "url": "https://www.toyota.com/usa/careers/",
        "entry_level_url": "https://www.toyota.com/usa/careers/",
    },
    "Honda North America": {
        "url": "https://careers.honda.com/",
        "entry_level_url": "https://careers.honda.com/",
    },
    "Nissan North America": {
        "url": "https://www.nissanusa.com/careers.html",
        "entry_level_url": "https://www.nissanusa.com/careers.html",
    },
    "Hyundai Motor America": {
        "url": "https://www.hyundaiusa.com/us/en/careers",
        "entry_level_url": "https://www.hyundaiusa.com/us/en/careers",
    },
    "American Airlines": {
        "url": "https://jobs.aa.com/",
        "entry_level_url": "https://jobs.aa.com/",
    },
    "United Airlines": {
        "url": "https://careers.united.com/",
        "entry_level_url": "https://careers.united.com/",
    },
    "LTIMindtree": {
        "url": "https://www.ltimindtree.com/careers/",
        "entry_level_url": "https://www.ltimindtree.com/careers/",
    },
    "Globant": {
        "url": "https://www.globant.com/careers",
        "entry_level_url": "https://www.globant.com/careers",
    },
    "ZS": {
        "url": "https://www.zs.com/careers",
        "entry_level_url": "https://www.zs.com/careers",
    },
    "Gartner": {
        "url": "https://jobs.gartner.com/",
        "entry_level_url": "https://jobs.gartner.com/",
    },
    "Forrester": {
        "url": "https://www.forrester.com/careers/",
        "entry_level_url": "https://www.forrester.com/careers/",
    },
    "Bain & Company": {
        "url": "https://www.bain.com/careers/",
        "entry_level_url": "https://www.bain.com/careers/",
    },
    "Korn Ferry": {
        "url": "https://www.kornferry.com/careers",
        "entry_level_url": "https://www.kornferry.com/careers",
    },
    "Paycom": {
        "url": "https://www.paycom.com/careers/",
        "entry_level_url": "https://www.paycom.com/careers/",
    },
    "Paylocity": {
        "url": "https://www.paylocity.com/careers/",
        "entry_level_url": "https://www.paylocity.com/careers/",
    },
    "Workhuman": {
        "url": "https://www.workhuman.com/company/careers/",
        "entry_level_url": "https://www.workhuman.com/company/careers/",
    },
    "Paycor": {
        "url": "https://www.paycor.com/careers/",
        "entry_level_url": "https://www.paycor.com/careers/",
    },
    "TriNet": {
        "url": "https://www.trinet.com/about-us/careers",
        "entry_level_url": "https://www.trinet.com/about-us/careers",
    },
    "ManpowerGroup": {
        "url": "https://www.manpowergroup.com/careers",
        "entry_level_url": "https://www.manpowergroup.com/careers",
    },
    "Randstad": {
        "url": "https://www.randstadusa.com/jobs/",
        "entry_level_url": "https://www.randstadusa.com/jobs/",
    },
    "Aptos": {
        "url": "https://www.aptos.com/careers",
        "entry_level_url": "https://www.aptos.com/careers",
    },
    "KMS Technology": {
        "url": "https://kms-technology.com/careers/",
        "entry_level_url": "https://kms-technology.com/careers/",
    },
    "Crunchtime": {
        "url": "https://www.crunchtime.com/careers/",
        "entry_level_url": "https://www.crunchtime.com/careers/",
    },
    "LeaseQuery": {
        "url": "https://leasequery.com/careers/",
        "entry_level_url": "https://leasequery.com/careers/",
    },
    "Terminus": {
        "url": "https://terminus.com/careers/",
        "entry_level_url": "https://terminus.com/careers/",
    },
    "Sparq": {
        "url": "https://www.teamsparq.com/careers",
        "entry_level_url": "https://www.teamsparq.com/careers",
    },
    "Porsche Cars North America": {
        "url": "https://careers.porsche.com/",
        "entry_level_url": "https://careers.porsche.com/",
    },
    "Mercedes-Benz R&D North America": {
        "url": "https://www.mbrdna.com/careers/",
        "entry_level_url": "https://www.mbrdna.com/careers/",
    },
    "T5 Data Centers": {
        "url": "https://t5datacenters.com/careers/",
        "entry_level_url": "https://t5datacenters.com/careers/",
    },
    "Digital Realty": {
        "url": "https://www.digitalrealty.com/about/careers",
        "entry_level_url": "https://www.digitalrealty.com/about/careers",
    },
    "Crown Castle": {
        "url": "https://www.crowncastle.com/careers",
        "entry_level_url": "https://www.crowncastle.com/careers",
    },
    "Iron Mountain": {
        "url": "https://www.ironmountain.com/careers",
        "entry_level_url": "https://www.ironmountain.com/careers",
    },
    "Georgia Power": {
        "url": "https://careers.southerncompany.com/",
        "entry_level_url": "https://careers.southerncompany.com/",
    },
    "Newmark": {
        "url": "https://www.nmrk.com/careers",
        "entry_level_url": "https://www.nmrk.com/careers",
    },
    "Primerica": {
        "url": "https://www.primerica.com/public/careers.html",
        "entry_level_url": "https://www.primerica.com/public/careers.html",
    },
    "Vestis": {
        "url": "https://www.vestis.com/careers/",
        "entry_level_url": "https://www.vestis.com/careers/",
    },
    "PulteGroup": {
        "url": "https://www.pultegroupinc.com/careers/",
        "entry_level_url": "https://www.pultegroupinc.com/careers/",
    },
    "Weyerhaeuser": {
        "url": "https://www.weyerhaeuser.com/careers/",
        "entry_level_url": "https://www.weyerhaeuser.com/careers/",
    },
    "Novelis": {
        "url": "https://www.novelis.com/careers/",
        "entry_level_url": "https://www.novelis.com/careers/",
    },
    "Ameris Bank": {
        "url": "https://www.amerisbank.com/About-Us/Careers",
        "entry_level_url": "https://www.amerisbank.com/About-Us/Careers",
    },
    "Aderant": {
        "url": "https://www.aderant.com/company/careers/",
        "entry_level_url": "https://www.aderant.com/company/careers/",
    },
    "Kyriba": {
        "url": "https://www.kyriba.com/careers/",
        "entry_level_url": "https://www.kyriba.com/careers/",
    },
    "OneStream": {
        "url": "https://www.onestream.com/careers/",
        "entry_level_url": "https://www.onestream.com/careers/",
    },
    "Planful": {
        "url": "https://planful.com/careers/",
        "entry_level_url": "https://planful.com/careers/",
    },
    "Medallia": {
        "url": "https://www.medallia.com/careers/",
        "entry_level_url": "https://www.medallia.com/careers/",
    },
    "Couchbase": {
        "url": "https://www.couchbase.com/careers/",
        "entry_level_url": "https://www.couchbase.com/careers/",
    },
    "Braze": {
        "url": "https://www.braze.com/company/careers",
        "entry_level_url": "https://www.braze.com/company/careers",
    },
    "Valve": {
        "url": "https://www.valvesoftware.com/en/jobs",
        "entry_level_url": "https://www.valvesoftware.com/en/jobs",
    },
    "Ubisoft": {
        "url": "https://www.ubisoft.com/en-us/company/careers",
        "entry_level_url": "https://www.ubisoft.com/en-us/company/careers",
    },
    "X Corp": {
        "url": "https://careers.x.com/",
        "entry_level_url": "https://careers.x.com/",
    },
    "Manheim": {
        "url": "https://www.manheim.com/careers",
        "entry_level_url": "https://www.manheim.com/careers",
    },
    "Kelley Blue Book": {
        "url": "https://www.coxautoinc.com/careers/",
        "entry_level_url": "https://www.coxautoinc.com/careers/",
    },
    "CarNow": {
        "url": "https://www.carnow.com/careers/",
        "entry_level_url": "https://www.carnow.com/careers/",
    },
    "Volkswagen Group of America": {
        "url": "https://www.vw.com/en/careers.html",
        "entry_level_url": "https://www.vw.com/en/careers.html",
    },
    "Audi of America": {
        "url": "https://www.audiusa.com/us/web/en/company/careers.html",
        "entry_level_url": "https://www.audiusa.com/us/web/en/company/careers.html",
    },
    "Volvo Cars USA": {
        "url": "https://www.volvocars.com/us/careers/",
        "entry_level_url": "https://www.volvocars.com/us/careers/",
    },
    "Air Products": {
        "url": "https://www.airproducts.com/careers",
        "entry_level_url": "https://www.airproducts.com/careers",
    },
    "Linde": {
        "url": "https://www.linde.com/careers",
        "entry_level_url": "https://www.linde.com/careers",
    },
    "Saint-Gobain": {
        "url": "https://www.saint-gobain.com/en/careers",
        "entry_level_url": "https://www.saint-gobain.com/en/careers",
    },
    "Mitsubishi Electric": {
        "url": "https://www.mitsubishielectric.com/en/careers/",
        "entry_level_url": "https://www.mitsubishielectric.com/en/careers/",
    },
    "Daikin": {
        "url": "https://www.daikin.com/careers",
        "entry_level_url": "https://www.daikin.com/careers",
    },
    "Vertiv": {
        "url": "https://www.vertiv.com/en-us/about/careers/",
        "entry_level_url": "https://www.vertiv.com/en-us/about/careers/",
    },
    "Corning": {
        "url": "https://www.corning.com/worldwide/en/careers.html",
        "entry_level_url": "https://www.corning.com/worldwide/en/careers.html",
    },
    "PPG Industries": {
        "url": "https://www.ppg.com/en-us/careers",
        "entry_level_url": "https://www.ppg.com/en-us/careers",
    },
    "Atlanta Gas Light": {
        "url": "https://www.atlantagaslight.com/careers",
        "entry_level_url": "https://www.atlantagaslight.com/careers",
    },
    "Penske Logistics": {
        "url": "https://www.gopenske.com/careers",
        "entry_level_url": "https://www.gopenske.com/careers",
    },
    "Ryder System": {
        "url": "https://ryder.com/careers",
        "entry_level_url": "https://ryder.com/careers",
    },
    "J.B. Hunt Transport Services": {
        "url": "https://www.jbhunt.com/careers",
        "entry_level_url": "https://www.jbhunt.com/careers",
    },
    "Expeditors International": {
        "url": "https://www.expeditors.com/careers",
        "entry_level_url": "https://www.expeditors.com/careers",
    },
    "Kuehne+Nagel": {
        "url": "https://jobs.kuehne-nagel.com/",
        "entry_level_url": "https://jobs.kuehne-nagel.com/",
    },
    "Schneider National": {
        "url": "https://schneiderjobs.com/",
        "entry_level_url": "https://schneiderjobs.com/",
    },
    "Old Dominion Freight Line": {
        "url": "https://www.odfl.com/us/en/careers.html",
        "entry_level_url": "https://www.odfl.com/us/en/careers.html",
    },
    "Saia": {
        "url": "https://www.saia.com/careers",
        "entry_level_url": "https://www.saia.com/careers",
    },
    "Knight-Swift Transportation": {
        "url": "https://www.knighttrans.com/careers/",
        "entry_level_url": "https://www.knighttrans.com/careers/",
    },
    "RXO": {
        "url": "https://www.rxo.com/careers/",
        "entry_level_url": "https://www.rxo.com/careers/",
    },
    "ArcBest": {
        "url": "https://arcb.com/careers",
        "entry_level_url": "https://arcb.com/careers",
    },
    "GXO Logistics": {
        "url": "https://jobs.gxo.com/",
        "entry_level_url": "https://jobs.gxo.com/",
    },
    "Walgreens Boots Alliance": {
        "url": "https://jobs.walgreens.com/",
        "entry_level_url": "https://jobs.walgreens.com/",
    },
    "Walgreens": {
        "url": "https://jobs.walgreens.com/",
        "entry_level_url": "https://jobs.walgreens.com/",
    },
    "Ahold Delhaize USA": {
        "url": "https://careers.aholddelhaize.com/",
        "entry_level_url": "https://careers.aholddelhaize.com/",
    },
    "Advance Auto Parts": {
        "url": "https://www.advanceautoparts.jobs/",
        "entry_level_url": "https://www.advanceautoparts.jobs/",
    },
    "The Container Store": {
        "url": "https://www.containerstore.com/careers/",
        "entry_level_url": "https://www.containerstore.com/careers/",
    },
    "Williams-Sonoma": {
        "url": "https://careers.williams-sonomainc.com/",
        "entry_level_url": "https://careers.williams-sonomainc.com/",
    },
    "RH": {
        "url": "https://rh.com/careers",
        "entry_level_url": "https://rh.com/careers",
    },
    "Macy's": {
        "url": "https://www.macysjobs.com/",
        "entry_level_url": "https://www.macysjobs.com/",
    },
    "Adidas": {
        "url": "https://careers.adidas-group.com/",
        "entry_level_url": "https://careers.adidas-group.com/",
    },
    "Puma": {
        "url": "https://about.puma.com/en/careers",
        "entry_level_url": "https://about.puma.com/en/careers",
    },
    "Levi Strauss": {
        "url": "https://www.levistrauss.com/careers/",
        "entry_level_url": "https://www.levistrauss.com/careers/",
    },
    "VF Corporation": {
        "url": "https://www.vfc.com/careers",
        "entry_level_url": "https://www.vfc.com/careers",
    },
}


def main() -> None:
    probe = json.loads(PROBE_PATH.read_text(encoding="utf-8"))
    failing_names = {r["company"] for r in probe.get("failing_companies") or []}

    careers = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    companies: dict = careers.get("companies") or {}

    updated = 0
    still_missing = []
    for name in sorted(failing_names):
        if name in FIXES:
            companies[name] = {
                **FIXES[name],
                "heuristic": False,
                "fixed": True,
            }
            updated += 1
        else:
            still_missing.append(name)

    careers["companies"] = companies
    careers["count"] = len(companies)
    MAP_PATH.write_text(json.dumps(careers, indent=2), encoding="utf-8")
    print(f"Updated careers map: {updated} fixed, {len(still_missing)} still need URLs")
    if still_missing:
        print("Still missing:", ", ".join(still_missing[:40]))

    # Patch config.yaml scrape_sources in place for matching company names.
    text = CONFIG_PATH.read_text(encoding="utf-8")
    cfg = yaml.safe_load(text)
    patched = 0
    for source in cfg.get("scrape_sources") or []:
        name = source.get("company")
        if name in FIXES:
            # Rewrite YAML block for this company carefully via regex
            patched += 1

    # Safer: regenerate scrape entries for fixed companies via string replace
    # of their url / entry_level_url lines by locating company blocks.
    for name, urls in FIXES.items():
        # Match the scrape block for this company
        pattern = re.compile(
            rf"(- company: (?:{re.escape(json.dumps(name))}|{re.escape(name)})\n"
            rf"  url: )[^\n]+(\n(?:  entry_level_url: )[^\n]+)?",
            re.MULTILINE,
        )

        def _repl(m: re.Match, _urls=urls) -> str:
            block = m.group(1) + _urls["url"]
            if _urls.get("entry_level_url"):
                block += f"\n  entry_level_url: {_urls['entry_level_url']}"
            return block

        new_text, n = pattern.subn(_repl, text, count=1)
        if n:
            text = new_text
            patched += 1 if n else 0

    CONFIG_PATH.write_text(text, encoding="utf-8")
    print(f"Patched config.yaml scrape URL blocks for fixed companies")
    print(f"Companies without a fix yet: {len(still_missing)}")


if __name__ == "__main__":
    import json as _json  # used in regex for quoted names

    json = _json  # noqa: F811 — keep json available in nested scope
    main()
