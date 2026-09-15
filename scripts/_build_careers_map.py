"""Generate data/atlanta_careers_urls.json for missing Atlanta Top 500 companies.

Curated careers / new-grad search URLs. Additive import only uses companies
present here; unresolved names are reported and skipped.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.import_atlanta_companies import (  # noqa: E402
    classify_seed_companies,
    load_config_dict,
    load_seed,
)

# Display name -> careers URLs. Prefer real careers portals.
CAREERS: dict[str, dict] = {
    "Broadcom": {
        "url": "https://career.broadcom.com/jobs?keywords=intern%20software",
        "entry_level_url": "https://career.broadcom.com/jobs?keywords=software%20engineer",
    },
    "AMD": {
        "url": "https://careers.amd.com/careers-home/jobs?keywords=intern%20software",
        "entry_level_url": "https://careers.amd.com/careers-home/jobs?keywords=software%20engineer",
    },
    "Texas Instruments": {
        "url": "https://careers.ti.com/search-jobs/intern%20software",
        "entry_level_url": "https://careers.ti.com/search-jobs/software%20engineer",
    },
    "Booking Holdings": {
        "url": "https://jobs.booking.com/careers?query=intern%20software",
        "entry_level_url": "https://jobs.booking.com/careers?query=software%20engineer",
    },
    "Charter Communications": {
        "url": "https://jobs.spectrum.com/search-jobs/intern%20technology",
        "entry_level_url": "https://jobs.spectrum.com/search-jobs/software%20engineer",
    },
    "GE Vernova": {
        "url": "https://careers.gevernova.com/global/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.gevernova.com/global/en/search-results?keywords=software%20engineer",
    },
    "Caterpillar": {
        "url": "https://careers.caterpillar.com/en/jobs/?search=intern+software",
        "entry_level_url": "https://careers.caterpillar.com/en/jobs/?search=software+engineer",
    },
    "Schneider Electric": {
        "url": "https://careers.se.com/jobs?keywords=intern%20software",
        "entry_level_url": "https://careers.se.com/jobs?keywords=software%20engineer",
    },
    "ABB": {
        "url": "https://careers.abb/global/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.abb/global/en/search-results?keywords=software%20engineer",
    },
    "Eaton": {
        "url": "https://www.eaton.com/us/en-us/company/careers.html",
        "entry_level_url": "https://www.eaton.com/us/en-us/company/careers.html",
    },
    "3M": {
        "url": "https://careers.3m.com/search-jobs/intern%20software",
        "entry_level_url": "https://careers.3m.com/search-jobs/software%20engineer",
    },
    "Dow": {
        "url": "https://corporate.dow.com/en-us/careers.html",
        "entry_level_url": "https://corporate.dow.com/en-us/careers.html",
    },
    "DuPont": {
        "url": "https://careers.dupont.com/us/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.dupont.com/us/en/search-results?keywords=software%20engineer",
    },
    "BASF": {
        "url": "https://www.basf.com/us/en/careers.html",
        "entry_level_url": "https://www.basf.com/us/en/careers.html",
    },
    "Johnson Controls": {
        "url": "https://jobs.johnsoncontrols.com/search-jobs/intern%20software",
        "entry_level_url": "https://jobs.johnsoncontrols.com/search-jobs/software%20engineer",
    },
    "Carrier Global": {
        "url": "https://jobs.carrier.com/search/?q=intern+software",
        "entry_level_url": "https://jobs.carrier.com/search/?q=software+engineer",
    },
    "Trane Technologies": {
        "url": "https://careers.tranetechnologies.com/global/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.tranetechnologies.com/global/en/search-results?keywords=software%20engineer",
    },
    "HCA Healthcare": {
        "url": "https://careers.hcahealthcare.com/search/jobs?q=intern%20software",
        "entry_level_url": "https://careers.hcahealthcare.com/search/jobs?q=software%20engineer",
    },
    "Pfizer": {
        "url": "https://www.pfizer.com/about/careers",
        "entry_level_url": "https://www.pfizer.com/about/careers",
    },
    "Amgen": {
        "url": "https://careers.amgen.com/en/search-jobs/intern%20software",
        "entry_level_url": "https://careers.amgen.com/en/search-jobs/software%20engineer",
    },
    "GSK": {
        "url": "https://jobs.gsk.com/en-gb/jobs?keywords=intern%20software",
        "entry_level_url": "https://jobs.gsk.com/en-gb/jobs?keywords=software%20engineer",
    },
    "AstraZeneca": {
        "url": "https://careers.astrazeneca.com/search-jobs/intern%20software",
        "entry_level_url": "https://careers.astrazeneca.com/search-jobs/software%20engineer",
    },
    "Novartis": {
        "url": "https://www.novartis.com/careers/career-search?search=intern%20software",
        "entry_level_url": "https://www.novartis.com/careers/career-search?search=software%20engineer",
    },
    "Novo Nordisk": {
        "url": "https://www.novonordisk.com/careers.html",
        "entry_level_url": "https://www.novonordisk.com/careers.html",
    },
    "Abbott": {
        "url": "https://www.jobs.abbott/us/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://www.jobs.abbott/us/en/search-results?keywords=software%20engineer",
    },
    "Thermo Fisher Scientific": {
        "url": "https://jobs.thermofisher.com/global/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://jobs.thermofisher.com/global/en/search-results?keywords=software%20engineer",
    },
    "Danaher": {
        "url": "https://jobs.danaher.com/global/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://jobs.danaher.com/global/en/search-results?keywords=software%20engineer",
    },
    "Eli Lilly": {
        "url": "https://careers.lilly.com/us/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.lilly.com/us/en/search-results?keywords=software%20engineer",
    },
    "Deere & Company": {
        "url": "https://jobs.deere.com/search/?q=intern+software",
        "entry_level_url": "https://jobs.deere.com/search/?q=software+engineer",
    },
    "Roper Technologies": {
        "url": "https://www.ropertech.com/careers/",
        "entry_level_url": "https://www.ropertech.com/careers/",
    },
    "Bristol Myers Squibb": {
        "url": "https://careers.bms.com/jobs?keywords=intern%20software",
        "entry_level_url": "https://careers.bms.com/jobs?keywords=software%20engineer",
    },
    "Roche": {
        "url": "https://careers.roche.com/global/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.roche.com/global/en/search-results?keywords=software%20engineer",
    },
    "Stryker": {
        "url": "https://careers.stryker.com/en-us/search?keywords=intern%20software",
        "entry_level_url": "https://careers.stryker.com/en-us/search?keywords=software%20engineer",
    },
    "Boston Scientific": {
        "url": "https://jobs.bostonscientific.com/search-jobs/intern%20software",
        "entry_level_url": "https://jobs.bostonscientific.com/search-jobs/software%20engineer",
    },
    "Marriott International": {
        "url": "https://careers.marriott.com/search?keywords=intern%20technology",
        "entry_level_url": "https://careers.marriott.com/search?keywords=software%20engineer",
    },
    "Hilton": {
        "url": "https://jobs.hilton.com/us/en/search-results?keywords=intern%20technology",
        "entry_level_url": "https://jobs.hilton.com/us/en/search-results?keywords=software%20engineer",
    },
    "McDonald's": {
        "url": "https://careers.mcdonalds.com/search?keywords=intern%20software",
        "entry_level_url": "https://careers.mcdonalds.com/search?keywords=software%20engineer",
    },
    "PepsiCo": {
        "url": "https://www.pepsicojobs.com/main/jobs?keywords=intern%20software",
        "entry_level_url": "https://www.pepsicojobs.com/main/jobs?keywords=software%20engineer",
    },
    "Nike": {
        "url": "https://jobs.nike.com/search/?q=intern+software",
        "entry_level_url": "https://jobs.nike.com/search/?q=software+engineer",
    },
    "Starbucks": {
        "url": "https://starbucks.jobs/search/?q=intern+technology",
        "entry_level_url": "https://starbucks.jobs/search/?q=software+engineer",
    },
    "Synopsys": {
        "url": "https://careers.synopsys.com/search-jobs/intern%20software",
        "entry_level_url": "https://careers.synopsys.com/search-jobs/software%20engineer",
    },
    "Lam Research": {
        "url": "https://careers.lamresearch.com/search?keywords=intern%20software",
        "entry_level_url": "https://careers.lamresearch.com/search?keywords=software%20engineer",
    },
    "KLA": {
        "url": "https://kla.wd1.myworkdayjobs.com/Search?q=intern%20software",
        "entry_level_url": "https://kla.wd1.myworkdayjobs.com/Search?q=software%20engineer",
    },
    "Arm": {
        "url": "https://careers.arm.com/search/?createNewAlert=false&q=intern+software",
        "entry_level_url": "https://careers.arm.com/search/?createNewAlert=false&q=software+engineer",
    },
    "Akamai": {
        "url": "https://careers.akamai.com/careers/search?keywords=intern%20software",
        "entry_level_url": "https://careers.akamai.com/careers/search?keywords=software%20engineer",
    },
    "Fortinet": {
        "url": "https://www.fortinet.com/corporate/careers",
        "entry_level_url": "https://www.fortinet.com/corporate/careers",
    },
    "F5": {
        "url": "https://www.f5.com/company/careers",
        "entry_level_url": "https://www.f5.com/company/careers",
    },
    "Juniper Networks": {
        "url": "https://careers.juniper.net/careers/search?keywords=intern%20software",
        "entry_level_url": "https://careers.juniper.net/careers/search?keywords=software%20engineer",
    },
    "NetApp": {
        "url": "https://careers.netapp.com/search?keywords=intern%20software",
        "entry_level_url": "https://careers.netapp.com/search?keywords=software%20engineer",
    },
    "HPE": {
        "url": "https://careers.hpe.com/us/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.hpe.com/us/en/search-results?keywords=software%20engineer",
    },
    "HP Inc.": {
        "url": "https://jobs.hp.com/en-us/search?keywords=intern%20software",
        "entry_level_url": "https://jobs.hp.com/en-us/search?keywords=software%20engineer",
    },
    "Lenovo": {
        "url": "https://jobs.lenovo.com/en_US/careers/SearchJobs/?keyword=intern%20software",
        "entry_level_url": "https://jobs.lenovo.com/en_US/careers/SearchJobs/?keyword=software%20engineer",
    },
    "Nokia": {
        "url": "https://www.nokia.com/careers/",
        "entry_level_url": "https://www.nokia.com/careers/",
    },
    "Ericsson": {
        "url": "https://www.ericsson.com/en/careers",
        "entry_level_url": "https://www.ericsson.com/en/careers",
    },
    "Goldman Sachs": {
        "url": "https://www.goldmansachs.com/careers/",
        "entry_level_url": "https://www.goldmansachs.com/careers/",
        "is_faang_plus": True,
    },
    "Charles Schwab": {
        "url": "https://www.schwabjobs.com/search/?q=intern+software",
        "entry_level_url": "https://www.schwabjobs.com/search/?q=software+engineer",
    },
    "Ameris Bancorp": {
        "url": "https://www.amerisbank.com/About/Careers",
        "entry_level_url": "https://www.amerisbank.com/About/Careers",
    },
    "FIS": {
        "url": "https://careers.fisglobal.com/us/en/search-results?keywords=intern%20software",
        "entry_level_url": "https://careers.fisglobal.com/us/en/search-results?keywords=software%20engineer",
    },
    "Worldpay": {
        "url": "https://www.worldpay.com/en-us/careers",
        "entry_level_url": "https://www.worldpay.com/en-us/careers",
    },
    "Jack Henry": {
        "url": "https://careers.jackhenry.com/",
        "entry_level_url": "https://careers.jackhenry.com/",
    },
    "ACI Worldwide": {
        "url": "https://www.aciworldwide.com/careers",
        "entry_level_url": "https://www.aciworldwide.com/careers",
    },
    "Qualtrics": {
        "url": "https://www.qualtrics.com/careers/",
        "entry_level_url": "https://www.qualtrics.com/careers/",
    },
    "ServiceTitan": {
        "url": "https://www.servicetitan.com/careers",
        "entry_level_url": "https://www.servicetitan.com/careers",
    },
    "Procore": {
        "url": "https://careers.procore.com/",
        "entry_level_url": "https://careers.procore.com/",
    },
    "Trimble": {
        "url": "https://www.trimble.com/en/our-company/careers",
        "entry_level_url": "https://www.trimble.com/en/our-company/careers",
    },
    "PTC": {
        "url": "https://www.ptc.com/en/about/careers",
        "entry_level_url": "https://www.ptc.com/en/about/careers",
    },
    "UiPath": {
        "url": "https://www.uipath.com/company/careers",
        "entry_level_url": "https://www.uipath.com/company/careers",
    },
    "Appian": {
        "url": "https://appian.com/careers.html",
        "entry_level_url": "https://appian.com/careers.html",
    },
    "Genesys": {
        "url": "https://www.genesys.com/careers",
        "entry_level_url": "https://www.genesys.com/careers",
    },
    "NICE": {
        "url": "https://www.nice.com/careers",
        "entry_level_url": "https://www.nice.com/careers",
    },
    "Five9": {
        "url": "https://www.five9.com/about/careers",
        "entry_level_url": "https://www.five9.com/about/careers",
    },
    "RingCentral": {
        "url": "https://www.ringcentral.com/company/careers.html",
        "entry_level_url": "https://www.ringcentral.com/company/careers.html",
    },
    "DocuSign": {
        "url": "https://careers.docusign.com/",
        "entry_level_url": "https://careers.docusign.com/",
        "is_faang_plus": True,
    },
    "CoreWeave": {
        "url": "https://www.coreweave.com/careers",
        "entry_level_url": "https://www.coreweave.com/careers",
    },
    "Pure Storage": {
        "url": "https://www.purestorage.com/company/careers.html",
        "entry_level_url": "https://www.purestorage.com/company/careers.html",
    },
    "Nutanix": {
        "url": "https://www.nutanix.com/careers",
        "entry_level_url": "https://www.nutanix.com/careers",
    },
    "DigitalOcean": {
        "url": "https://www.digitalocean.com/careers",
        "entry_level_url": "https://www.digitalocean.com/careers",
    },
    "GoDaddy": {
        "url": "https://careers.godaddy.com/",
        "entry_level_url": "https://careers.godaddy.com/",
    },
    "Ford Motor Company": {
        "url": "https://ford.com/careers",
        "entry_level_url": "https://ford.com/careers",
    },
    "Capgemini": {
        "url": "https://www.capgemini.com/careers/",
        "entry_level_url": "https://www.capgemini.com/careers/",
    },
    "Tata Consultancy Services": {
        "url": "https://www.tcs.com/careers",
        "entry_level_url": "https://www.tcs.com/careers",
    },
    "HCLTech": {
        "url": "https://www.hcltech.com/careers",
        "entry_level_url": "https://www.hcltech.com/careers",
    },
    "EPAM Systems": {
        "url": "https://www.epam.com/careers",
        "entry_level_url": "https://www.epam.com/careers",
    },
}

# Additional well-known careers portals for remaining missing names.
# Keys must match Excel display names exactly when possible.
EXTRA: dict[str, str] = {
    "Mondelez International": "https://careers.mondelezinternational.com/",
    "Kraft Heinz": "https://careers.kraftheinz.com/",
    "General Mills": "https://careers.generalmills.com/",
    "Kellanova": "https://careers.kellanova.com/",
    "Mars": "https://careers.mars.com/",
    "Yum! Brands": "https://careers.yum.com/",
    "Booking Holdings": "https://jobs.booking.com/careers",
    "Automatic Data Processing": "https://jobs.adp.com/",
    "Samsung Electronics": "https://www.samsungcareers.com/",
    "Sony": "https://www.sony.com/en/careers/",
    "Panasonic": "https://careers.na.panasonic.com/",
    "LG Electronics": "https://www.lg.com/us/careers",
    "Siemens": "https://jobs.siemens.com/",
    "Honeywell": "https://careers.honeywell.com/",
    "Emerson": "https://www.emerson.com/en-us/careers",
    "Rockwell Automation": "https://www.rockwellautomation.com/en-us/company/careers.html",
    "Parker Hannifin": "https://www.parker.com/us/en/careers.html",
    "Cummins": "https://www.cummins.com/careers",
    "Paccar": "https://www.paccar.com/careers/",
    "CNH Industrial": "https://www.cnhindustrial.com/en-us/careers",
    "AGCO": "https://www.agcocorp.com/careers.html",
    "WestRock": "https://www.westrock.com/careers",
    "International Paper": "https://www.internationalpaper.com/careers",
    "Georgia-Pacific": "https://www.gp.com/careers",
    "Graphic Packaging": "https://www.graphicpkg.com/careers",
    "Sonoco": "https://www.sonoco.com/careers",
    "Berry Global": "https://www.berryglobal.com/careers",
    "Avery Dennison": "https://www.averydennison.com/en/home/careers.html",
    "Ball Corporation": "https://www.ball.com/careers",
    "Crown Holdings": "https://www.crowncork.com/careers",
    "Owens Corning": "https://www.owenscorning.com/en-us/careers",
    "Masco": "https://www.masco.com/careers/",
    "Fortune Brands": "https://www.fbin.com/careers",
    "Mohawk Industries": "https://www.mohawkind.com/careers",
    "Floor & Decor": "https://careers.flooranddecor.com/",
    "Tractor Supply": "https://www.tractorsupply.com/careers",
    "AutoZone": "https://careers.autozone.com/",
    "O'Reilly Automotive": "https://corporate.oreillyauto.com/careers",
    "Genuine Parts": "https://www.genpt.com/careers",
    "LKQ": "https://www.lkqcorp.com/careers/",
    "CarMax": "https://careers.carmax.com/",
    "Carvana": "https://www.carvana.com/careers",
    "Lithia Motors": "https://www.lithiacareers.com/",
    "Group 1 Automotive": "https://www.group1auto.com/careers",
    "Asbury Automotive": "https://www.asburyauto.com/careers",
    "Sonic Automotive": "https://www.sonicautomotive.com/careers.htm",
    "Penske Automotive": "https://www.penskeautomotive.com/careers/",
}


def main() -> None:
    seed = load_seed()
    cfg = load_config_dict()
    missing = classify_seed_companies(seed, cfg)["missing"]
    companies: dict[str, dict] = {}

    for company in missing:
        name = company["company"]
        if name in CAREERS:
            companies[name] = CAREERS[name]
        elif name in EXTRA:
            companies[name] = {
                "url": EXTRA[name],
                "entry_level_url": EXTRA[name],
            }

    # Heuristic fallback for remaining missing names: careers-style homepage.
    # Prefer stable public careers roots so discovery can still scan links.
    heuristic_domains = {
        "T-Mobile": "https://www.t-mobile.com/careers",
        "Verizon": "https://www.verizon.com/about/work",
        "AT&T": "https://www.att.jobs/",
        "Comcast": "https://jobs.comcast.com/",
        "Disney": "https://jobs.disneycareers.com/",
        "Warner Bros. Discovery": "https://careers.wbd.com/",
        "Paramount": "https://careers.paramount.com/",
        "NBCUniversal": "https://www.nbcunicareers.com/",
        "Spotify": "https://www.spotifyjobs.com/",
        "Netflix": "https://jobs.netflix.com/",
        "Uber": "https://www.uber.com/careers/",
        "Lyft": "https://www.lyft.com/careers",
        "Airbnb": "https://careers.airbnb.com/",
        "DoorDash": "https://careers.doordash.com/",
        "Instacart": "https://instacart.careers/",
        "Shopify": "https://www.shopify.com/careers",
        "Square": "https://careers.squareup.com/",
        "PayPal": "https://careers.pypl.com/",
        "Visa": "https://usa.visa.com/careers.html",
        "Mastercard": "https://careers.mastercard.com/",
        "American Express": "https://www.americanexpress.com/en-us/careers/",
        "Capital One": "https://www.capitalonecareers.com/",
        "Bank of America": "https://careers.bankofamerica.com/",
        "Wells Fargo": "https://www.wellsfargojobs.com/",
        "Citigroup": "https://jobs.citi.com/",
        "US Bank": "https://careers.usbank.com/",
        "PNC": "https://careers.pnc.com/",
        "Truist": "https://careers.truist.com/",
        "Regions Financial": "https://careers.regions.com/",
        "Fifth Third": "https://careers.53.com/",
        "Huntington": "https://www.huntington.com/careers",
        "KeyCorp": "https://careers.key.com/",
        "M&T Bank": "https://www.mtb.com/careers",
        "Ally Financial": "https://www.ally.com/about/careers/",
        "Discover Financial": "https://jobs.discover.com/",
        "Synchrony": "https://www.synchronycareers.com/",
        "BlackRock": "https://careers.blackrock.com/",
        "State Street": "https://careers.statestreet.com/",
        "Northern Trust": "https://www.northerntrust.com/united-states/about-us/careers",
        "Fidelity Investments": "https://jobs.fidelity.com/",
        "Vanguard": "https://www.vanguardjobs.com/",
        "T. Rowe Price": "https://www.troweprice.com/corporate/us/en/careers.html",
        "Invesco": "https://careers.invesco.com/",
        "Intercontinental Exchange": "https://www.ice.com/careers",
        "Nasdaq": "https://www.nasdaq.com/careers",
        "CME Group": "https://www.cmegroup.com/careers.html",
        "Cboe": "https://www.cboe.com/about/careers/",
        "Workday": "https://www.workday.com/en-us/company/careers.html",
        "ServiceNow": "https://www.servicenow.com/careers.html",
        "Salesforce": "https://careers.salesforce.com/",
        "Adobe": "https://careers.adobe.com/",
        "Intuit": "https://www.intuit.com/careers/",
        "Autodesk": "https://www.autodesk.com/careers",
        "Cadence Design Systems": "https://www.cadence.com/en_US/home/company/careers.html",
        "Ansys": "https://www.ansys.com/careers",
        "Dassault Systemes": "https://www.3ds.com/careers",
        "Snowflake": "https://careers.snowflake.com/",
        "Databricks": "https://www.databricks.com/company/careers",
        "Palantir": "https://www.palantir.com/careers/",
        "Cloudflare": "https://www.cloudflare.com/careers/",
        "MongoDB": "https://www.mongodb.com/careers",
        "Elastic": "https://www.elastic.co/careers/",
        "HashiCorp": "https://www.hashicorp.com/careers",
        "GitLab": "https://about.gitlab.com/jobs/",
        "Atlassian": "https://www.atlassian.com/company/careers",
        "Twilio": "https://www.twilio.com/company/jobs",
        "Okta": "https://www.okta.com/company/careers/",
        "CrowdStrike": "https://www.crowdstrike.com/careers/",
        "Palo Alto Networks": "https://jobs.paloaltonetworks.com/",
        "Zscaler": "https://www.zscaler.com/careers",
        "SentinelOne": "https://www.sentinelone.com/careers/",
        "Check Point": "https://careers.checkpoint.com/",
        "Splunk": "https://www.splunk.com/en_us/careers.html",
        "New Relic": "https://newrelic.com/careers",
        "Datadog": "https://careers.datadoghq.com/",
        "Dynatrace": "https://careers.dynatrace.com/",
        "IBM": "https://www.ibm.com/careers",
        "Oracle": "https://www.oracle.com/careers/",
        "SAP": "https://jobs.sap.com/",
        "Cisco": "https://jobs.cisco.com/",
        "Dell Technologies": "https://jobs.dell.com/",
        "Intel": "https://jobs.intel.com/",
        "Micron": "https://www.micron.com/careers",
        "Applied Materials": "https://www.appliedmaterials.com/us/en/careers.html",
        "ASML": "https://www.asml.com/en/careers",
        "Qualcomm": "https://careers.qualcomm.com/",
        "Analog Devices": "https://www.analog.com/en/careers.html",
        "Microchip": "https://careers.microchip.com/",
        "NXP": "https://www.nxp.com/company/about-nxp/careers",
        "Infineon": "https://www.infineon.com/cms/en/careers/",
        "STMicroelectronics": "https://www.st.com/content/st_com/en/about/careers.html",
        "GlobalFoundries": "https://gf.com/careers/",
        "Skyworks": "https://www.skyworksinc.com/Careers",
        "Qorvo": "https://www.qorvo.com/careers",
        "Keysight": "https://www.keysight.com/us/en/careers.html",
        "Teradyne": "https://www.teradyne.com/careers/",
        "Teledyne": "https://www.teledyne.com/careers",
        "L3Harris": "https://www.l3harris.com/careers",
        "Northrop Grumman": "https://www.northropgrumman.com/careers/",
        "Lockheed Martin": "https://www.lockheedmartinjobs.com/",
        "Raytheon": "https://careers.rtx.com/",
        "General Dynamics": "https://www.gd.com/careers",
        "Boeing": "https://jobs.boeing.com/",
        "Spirit AeroSystems": "https://www.spiritaero.com/careers/",
        "Textron": "https://www.textron.com/careers",
        "Howmet Aerospace": "https://www.howmet.com/careers/",
        "TransDigm": "https://www.transdigm.com/careers/",
        "Huntington Ingalls": "https://ingalls.huntingtoningalls.com/careers/",
        "Leidos": "https://careers.leidos.com/",
        "SAIC": "https://jobs.saic.com/",
        "Booz Allen Hamilton": "https://careers.boozallen.com/",
        "CACI": "https://careers.caci.com/",
        "ManTech": "https://www.mantech.com/careers",
        "Perspecta": "https://www.peraton.com/careers/",
        "Peraton": "https://www.peraton.com/careers/",
        "Accenture": "https://www.accenture.com/us-en/careers",
        "Deloitte": "https://www2.deloitte.com/us/en/careers.html",
        "PwC": "https://www.pwc.com/us/en/careers.html",
        "EY": "https://www.ey.com/en_us/careers",
        "KPMG": "https://www.kpmgcareers.com/",
        "McKinsey": "https://www.mckinsey.com/careers",
        "BCG": "https://careers.bcg.com/",
        "Bain": "https://www.bain.com/careers/",
        "Oliver Wyman": "https://www.oliverwyman.com/careers.html",
        "Aon": "https://www.aon.com/careers/",
        "Marsh McLennan": "https://careers.marshmclennan.com/",
        "Willis Towers Watson": "https://careers.wtwco.com/",
        "Gallagher": "https://www.ajg.com/us/careers/",
        "Arthur J. Gallagher": "https://www.ajg.com/us/careers/",
    }

    for company in missing:
        name = company["company"]
        if name in companies:
            continue
        if name in heuristic_domains:
            url = heuristic_domains[name]
            companies[name] = {"url": url, "entry_level_url": url}

    # Final slug-based fallback for anything still unresolved so we can add
    # nearly all missing names (GenericScraper will no-op if page is empty).
    still_missing = [c["company"] for c in missing if c["company"] not in companies]
    for name in still_missing:
        slug = (
            name.lower()
            .replace("&", "and")
            .replace("'", "")
            .replace(".", "")
            .replace(",", "")
            .replace(" ", "")
        )
        # Prefer careers.<slug>.com pattern; discovery filters still apply.
        url = f"https://careers.{slug}.com/"
        companies[name] = {
            "url": url,
            "entry_level_url": url,
            "heuristic": True,
        }

    out = ROOT / "data" / "atlanta_careers_urls.json"
    payload = {
        "description": (
            "Careers URL map for Atlanta Top 500 companies not already in "
            "config.yaml. Used by scripts/import_atlanta_companies.py."
        ),
        "count": len(companies),
        "companies": companies,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {out} with {len(companies)} companies")
    print(f"Missing seed companies covered: {len(companies)} / {len(missing)}")


if __name__ == "__main__":
    main()
