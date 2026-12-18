# Contributing to Southeast Tech New Grad Roles

Thanks for helping make this resource better for everyone! Listings are refreshed by running the pipeline on a local machine. We rely on the community to catch listings we miss.

## Submitting a New Listing

The easiest way to contribute is through our structured issue form:

1. Go to [Submit a New Grad Position](https://github.com/ctsc/southeast-tech-internships-2026-2027/issues/new?template=new-grad-position.yml)
2. Fill out the required fields:
   - **Company Name** — The company offering the role
   - **Role Title** — The exact title of the position
   - **Application URL** — A direct link to the application page
   - **Location(s)** — Where the role is located (e.g., "Atlanta, GA / Remote")
   - **Role Category** — Software Engineering, Product Management, Program Management, or Business Analyst
3. Optionally check any applicable flags (sponsorship, citizenship, remote, advanced degree)
4. Submit the issue

## What Happens After You Submit

Your submission is applied the next time the pipeline runs on a machine that has `GITHUB_TOKEN` set:

1. **Parsing** — The pipeline reads the structured fields from your issue
2. **Validation** — Heuristic title/description rules verify the listing matches role filters
3. **Link Check** — The application URL is verified to be live and accessible
4. **Deduplication** — The system checks whether the listing already exists in our database

If everything checks out, the listing is added and your issue is closed with a confirmation comment. If there's a problem (dead link, duplicate, not a valid role), the pipeline explains why and closes the issue.

## Update Cycle

The board is refreshed regularly by running the pipeline locally and pushing the regenerated README.

## Company coverage

Discovery sources in the local config are **additive**. We never replace the tracked company set with an external ranking.

The Atlanta Top 500 seed is used only to **append** employers we did not already track. See [COMPANIES.md](COMPANIES.md) for the live union of all sources.

## What We're Looking For

**Geography:** Atlanta, Georgia, Southeast US, and Texas. Fully remote roles only count when a Georgia / Southeast / Texas location is also listed. Nationwide-only roles belong on SimplifyJobs, not here.

**Freshness:** We keep roles posted within the current posting window (shown in the README header). Roles with no detectable post date are kept and flagged `no post state detected`.

**Entry-level (new grads / early career, ~0–2 years):**
- Software Engineering (SWE, frontend, backend, fullstack, mobile, platform, DevOps, cloud, SRE, ML/AI, data engineering)
- Product Management (preferred among PM-family roles)
- Program / Project Management (including TPM)
- Business Analyst
- SDET / QA automation, solutions / forward-deployed, application / product security

We do not track internships or co-ops.

## What We Don't Track

- Internships / co-ops
- Senior / Sr / staff / principal / VP roles
- Any manager title except Product Manager, Program Manager, and Project Manager
- Technicians (including field service technician)
- Customer experience associate
- Hardware, electrical, mechanical, manufacturing, robotics
- IT support / help desk / SOC / systems administration
- Cybersecurity ops (application/product security engineering is OK)
- Quant trading roles
- Finance, marketing, HR, and other non-tech roles
- Mid-level roles (3+ years)
- Listings from known body shops (Revature, Infosys, Wipro, TCS, Cognizant)

## Questions?

Open a regular issue (not the submission template) if you have questions, suggestions, or bug reports.

Thank you for contributing!
