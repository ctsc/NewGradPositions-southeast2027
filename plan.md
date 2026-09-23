# Board Quality and Pipeline Overhaul

## 1. Repository Review

### Existing Architecture Observations

This repo is a Python 3.12 autonomous job board for Atlanta / Southeast tech internships and entry-level roles. Discovery runs against ATS APIs (Greenhouse, Lever, Ashby, Workday, SmartRecruiters), HTML career-page scrapes, and GitHub README monitors. Raw listings are AI-validated (Gemini), deduplicated, link-checked, archived when stale, then rendered into a single `README.md`.

Orchestration is GitHub Actions, not an in-repo “router.” The main cron is `.github/workflows/update.yml` (every 6 hours). Entry-level has a separate workflow that is currently **manual-only**. Data stores are JSON: `data/jobs.json`, `data/entry_level_jobs.json`, plus archive and monitor-state files. Configuration and company lists live in a large `config.yaml`.

### Relevant Files and Directories

| Area | Path | Why it matters |
|------|------|----------------|
| Config / filters | `config.yaml` | Keywords, role categories, max posting age, GitHub monitors, scrape sources |
| Models | `scripts/utils/models.py` | `RoleCategory`, `JobListing`, content hashing |
| Age filtering | `scripts/utils/posting_age.py` | Employer post-date extraction; currently keeps undated jobs |
| ATS + title gates | `scripts/utils/ats_clients.py` | Include/exclude and category gates at discovery |
| Scraping + GitHub monitors | `scripts/utils/scraper.py` | Career pages + Simplify-style README monitoring |
| Validate | `scripts/validate.py`, `scripts/el_validate.py` | AI enrichment, category assignment, dropped domains |
| Dedup | `scripts/deduplicate.py` | Hash → URL → fuzzy; archived-hash protection |
| README | `scripts/utils/readme_renderer.py`, `scripts/generate_readme.py` | Table schema and category sections |
| Company import | `scripts/import_atlanta_companies.py` | Pattern for appending `scrape_sources` |
| Workflows | `.github/workflows/update.yml`, `entry_level_update.yml` | Bot commit path; EL schedule gap |
| Docs / forms | `CONTRIBUTING.md`, `.github/ISSUE_TEMPLATE/` | Human-facing category lists |

### Existing Coding Conventions

- Pydantic v2 models for listings and DB containers
- Config loaded via `scripts/utils/config.py` from `config.yaml` + secrets from env
- Scripts runnable as `python -m scripts.<module>`
- Logging via stdlib `logging`
- Async httpx for scrapes; tenacity retries
- Tests under `tests/` (pytest) where present
- Bot commits as `internship-bot` touching only `data/` and `README.md`

### Existing Patterns To Follow

- Extend `posting_age.py` rather than inventing a parallel age system
- Extend `monitor_github_repo` / table parsers for new boards; isolate jobright format quirks
- Reuse `append_scrape_sources` / Atlanta import resolution for GA company onboarding
- Keep one README generator path (`generate_readme` → `readme_renderer`)
- Prefer config-driven keywords over hardcoding title rules in many places (except where regex word-boundary is required for `Sr`)

### Potential Reuse Opportunities

- `extract_posted_at` / `is_within_max_age`
- `_is_georgia_listing` / SE geo helpers in `readme_renderer`
- `monitor_state.json` URL-diff for incremental GitHub board updates
- Three-stage `deduplicate_all`
- `import_atlanta_companies.append_scrape_sources`

### Potential Conflicts

- Existing listings use old categories (`ml_ai`, `data_science`, `product_engineer`, combined `pm`)
- README “Posted” today is `date_added` (board add date), not employer post date — renaming will change the public table contract
- Entry-level `max_posting_age_days` is 45; internships already 14 — Home Depot-style 30+ day roles can pass EL today
- Combined EL + internship scrape in one 90-minute job likely caused the bot silence since ~2026-09-15
- Auto-adding companies increases scrape load unless workflows are split

### Missing Context

- Exact GitHub Actions failure mode (timeout vs disabled schedules) needs a human check of the Actions tab after changes
- How many existing listings have extractable employer post dates vs undated scrapes
- Jobright apply links are `jobright.ai` redirects; long-term employer-URL canonicalization may need a follow-up

---

## 2. Overall Summary

Tighten board quality end-to-end: condense role categories into Software Engineering plus Product Management / Program Management / Business Analyst (one README, with entry-level visually split into Engineering vs Product & Business), reject senior/`Sr` and software-engineering-manager titles while keeping PM/program/BA, and enforce a hard **14-day** employer posting-age gate when the post date is known. Persist `date_posted`, rename the current Posted column to **Added**, add a real **Posted** column (`Nd ago` or `not found`), harden URL dedup, restore reliable bot commits by scheduling a split EL workflow, add a dedicated Georgia-only jobright-ai new-grad monitor, and each run discover new Georgia companies from tracked board READMEs.

---

## 3. Estimated Total LOC

Estimated Total LOC: approximately **900–1300** lines

- Added: ~600–850
- Modified: ~250–400
- Deleted: ~50–80

---

## 4. Assumptions

- One README remains (internships and entry-level in the same file).
- Locked category set:
  - **Software Engineering** — folds current SWE, product engineer, ML/AI, data engineering
  - **Product Management**
  - **Program Management**
  - **Business Analyst**
  - **Other** — minimal fold for leftovers
- Max employer posting age is **14 days** for both internship and entry-level tracks.
- Undated jobs are **kept** but show Posted = `not found`; reject only when age is known and greater than 14 days.
- “Manager” exclusions target engineering management (`engineering manager`, `software engineering manager`, `manager, software`, etc.), not Product Manager or Program Manager.
- Jobright monitor is entry-level-focused; Georgia filter applies at ingest for that source.
- The AI coding agent never performs git write operations; the human owns commits, pushes, and PR merges.

---

## 5. Existing Code To Reuse

- `scripts/utils/posting_age.py` — extend date parsers (jobright `Sep 23`) and keep the 14-day gate API
- `scripts/utils/scraper.py` — `monitor_github_repo`, `_parse_readme_table`, monitor state I/O
- `scripts/import_atlanta_companies.py` — company resolution + `append_scrape_sources`
- `scripts/deduplicate.py` — hash / URL / fuzzy stages
- `scripts/utils/readme_renderer.py` — table builder, GA/SE filters, category sections
- `scripts/validate.py` / `el_validate.py` — listing construction from raw + AI category path
- `.github/workflows/update.yml` commit block — reuse author/identity pattern for EL workflow

---

## 6. Files Likely Touched

```
config.yaml
scripts/utils/models.py
scripts/utils/posting_age.py
scripts/utils/ats_clients.py
scripts/utils/scraper.py
scripts/utils/readme_renderer.py
scripts/utils/config.py
scripts/validate.py
scripts/el_validate.py
scripts/deduplicate.py
scripts/generate_readme.py
scripts/discover.py
scripts/el_discover.py
scripts/import_atlanta_companies.py   # reuse helpers; maybe extract shared util
.github/workflows/update.yml
.github/workflows/entry_level_update.yml
CONTRIBUTING.md
.github/ISSUE_TEMPLATE/new-internship.yml
tests/                                 # new + updated unit tests
data/jobs.json                         # one-time remap/purge via script
data/entry_level_jobs.json
data/monitor_state.json                # jobright key after first run
```

Likely new files:

```
scripts/utils/jobright_monitor.py      # or dedicated parse helpers colocated with scraper
scripts/discover_ga_companies.py       # or module functions called from discover/el_discover
scripts/migrate_listings.py            # one-shot category remap + stale purge (optional)
tests/test_posting_age.py
tests/test_title_filters.py
tests/test_jobright_monitor.py
tests/test_readme_columns.py
```

---

## 7. AI Execution Order

1. Models + config category/filter/age changes  
2. Seniority + engineering-manager excludes; BA include across ATS/scrape/validate  
3. Persist `date_posted`; harden age gate; README Added/Posted columns  
4. Dedup URL normalization + skip-existing against open/archive  
5. One README layout with EL Engineering vs Product & Business groupings  
6. Dedicated jobright-ai monitor (GA only) + seed path  
7. Georgia company discovery from tracked READMEs each run  
8. Actions bot reliability (schedule EL; slim/stabilize update)  
9. Docs + tests; one-shot data migration script/run  

The AI must not require git actions between phases. The human commits after review.

---

## 8. Sequential Implementation Phases

### Phase 1: Category Taxonomy and Filter Config

#### Goal

Condense role categories and align `config.yaml` / enums / drop-lists with the locked taxonomy and 14-day age setting.

#### High Level Summary

Shrink `RoleCategory` to `swe`, `pm`, `program_manager`, `business_analyst`, `other`. Update `filters.role_categories` keyword maps: fold ML/AI/data/product-engineer keywords into `swe`; split program/TPM keywords into `program_manager`; add BA keywords; remove BA/analyst from internship and EL exclude and from `DROPPED_DOMAIN_KEYWORDS`. Set both `filters.max_posting_age_days` and `entry_level_filters.max_posting_age_days` to **14**. Add a validate-time remap for legacy category strings still present in JSON.

#### Implementation Areas

- Models (`RoleCategory`)
- Config YAML role categories and ages
- Validate / el_validate category inference and AI prompt category lists
- CONTRIBUTING / issue template category labels (light touch; full docs in Phase 9)

#### Estimated LOC

Approximately 120–180 lines.

#### Files Expected To Change

- `scripts/utils/models.py`
- `config.yaml`
- `scripts/validate.py`
- `scripts/el_validate.py`
- `scripts/utils/config.py` (if category typing needs updates)

#### Dependencies

None.

#### Can AI Complete Independently?

Yes.

#### Risk

Medium — category migration affects every listing and README section.

#### Complexity

3/5

#### AI Completion Criteria

- Enum and config only expose the condensed categories
- Title inference returns only new category keys
- BA is no longer dropped by domain keyword lists
- Both max age settings are 14
- Typecheck/lint clean for touched modules

---

### Phase 2: Title Gate Hardening (Sr and Engineering Manager)

#### Goal

Stop senior/`Sr` and software-engineering-manager roles at discovery and validation without rejecting Product/Program Manager or BA.

#### High Level Summary

Keyword exclude lists alone are insufficient (`Sr Software Engineer` does not contain `senior`). Add a dedicated seniority/manager matcher (word-boundary `sr` / `sr.` / `sr-`, plus eng-manager phrase patterns) used by ATS clients, GenericScraper, and validate prompts. Keep Product Manager, Program Manager, TPM, and Business Analyst.

#### Implementation Areas

- Shared title filter utility (prefer one function used by ATS + scraper)
- Config keyword lists updated for eng-manager phrases
- AI prompt text in validate / el_validate

#### Estimated LOC

Approximately 80–120 lines.

#### Files Expected To Change

- `scripts/utils/ats_clients.py`
- `scripts/utils/scraper.py`
- `config.yaml` (`keywords_exclude` for both tracks)
- `scripts/validate.py`
- `scripts/el_validate.py`
- `tests/test_title_filters.py` (new)

#### Dependencies

Phase 1.

#### Can AI Complete Independently?

Yes.

#### Risk

Medium — over-aggressive `manager` matching could false-positive; mitigated by phrase-specific patterns.

#### Complexity

3/5

#### AI Completion Criteria

Unit tests prove:

- `Sr Software Engineer` / `SR SWE` rejected
- `Software Engineering Manager` / `Manager, Software Engineering` rejected
- `Product Manager` / `Program Manager` / `Business Analyst` kept
- `senior` / `staff` / `principal` still rejected

---

### Phase 3: Employer Post Date and Added / Posted Columns

#### Goal

Track the real job opening date, display Added vs Posted correctly, and reject known-stale postings older than 14 days.

#### High Level Summary

Add optional `date_posted: Optional[date]` on `JobListing`. Thread `extract_posted_at` through validate/el_validate into that field. Extend `posting_age` for jobright-style month-day strings (assume current year; handle year boundary). Undated discoveries remain allowed with `date_posted=None`. README: rename the current relative `date_added` column to **Added**; add **Posted** as relative age from `date_posted` or the literal `not found`. Discovery continues to call `is_within_max_age` with max 14; undated still pass the gate by design.

#### Implementation Areas

- Models
- posting_age parsers
- validate / el_validate listing construction
- readme_renderer table headers and cell formatters
- Optional one-shot migration to backfill/purge (see Migration Notes)

#### Estimated LOC

Approximately 200–280 lines.

#### Files Expected To Change

- `scripts/utils/models.py`
- `scripts/utils/posting_age.py`
- `scripts/validate.py`
- `scripts/el_validate.py`
- `scripts/utils/readme_renderer.py`
- `scripts/process_issues.py` (set `date_posted=None` for community)
- `tests/test_posting_age.py`, `tests/test_readme_columns.py`

#### Dependencies

Phase 1 (age config). Phase 2 optional but preferred before data cleanup.

#### Can AI Complete Independently?

Yes.

#### Risk

Medium — many scrapes lack dates; board will show many `not found` values.

#### Complexity

4/5

#### AI Completion Criteria

- Greenhouse/Lever/Simplify ages populate `date_posted` in unit/integration tests
- Undated → Posted `not found`
- Known age >14 days never enters DB
- README headers are `… | Apply | Added | Posted`

---

### Phase 4: Dedup Hardening

#### Goal

Stop re-adding jobs already present (including UTM variants and archived reposts).

#### High Level Summary

Normalize apply URLs before URL-stage dedup and validate skip-existing: strip `utm_*` and other tracking params, normalize trailing slashes/host casing where safe. Ensure skip-existing checks content hash **and** normalized URL against open listings and archived hashes/URLs. Keep fuzzy company/title stage.

#### Implementation Areas

- Shared URL canonicalization helper
- `deduplicate.py` URL stage
- validate / el_validate existing-listing skip logic

#### Estimated LOC

Approximately 80–120 lines.

#### Files Expected To Change

- `scripts/deduplicate.py`
- `scripts/validate.py`
- `scripts/el_validate.py`
- Small util module or local helper
- Tests for UTM collision

#### Dependencies

Phase 3 (stable listing shape).

#### Can AI Complete Independently?

Yes.

#### Risk

Low.

#### Complexity

2/5

#### AI Completion Criteria

Same employer job with different UTM query strings collapses to one listing; archived reposts stay suppressed.

---

### Phase 5: One README Layout (Engineering vs Product and Business)

#### Goal

Keep a single README while making entry-level Engineering vs Product & Business obvious, with condensed internship sections.

#### High Level Summary

Update `CATEGORY_INFO` to SWE, Product Management, Program Management, Business Analyst, Other. For entry-level, render two group headings — **Engineering** (SWE) and **Product & Business** (PM, Program Management, BA) — still inside the same README. Update TOC/anchors. Do not create a second board markdown file.

#### Implementation Areas

- readme_renderer section grouping
- generate_readme if it passes section options
- CONTRIBUTING / issue template category names

#### Estimated LOC

Approximately 120–180 lines.

#### Files Expected To Change

- `scripts/utils/readme_renderer.py`
- `scripts/generate_readme.py`
- `CONTRIBUTING.md`
- `.github/ISSUE_TEMPLATE/new-internship.yml`

#### Dependencies

Phases 1–3.

#### Can AI Complete Independently?

Yes.

#### Risk

Low.

#### Complexity

2/5

#### AI Completion Criteria

Regenerated README has condensed sections, EL group headings, Added+Posted columns, and remains a single file.

---

### Phase 6: Dedicated jobright-ai Monitor and Georgia Seed

#### Goal

Ingest Georgia rows from `jobright-ai/2026-Software-Engineer-New-Grad` now and on every entry-level discovery run.

#### High Level Summary

Add an `entry_level_github_monitors` entry (`jobright-ai/2026-Software-Engineer-New-Grad`, branch `master`, file `README.md`). Implement a **jobright-specific** parser for columns Company | Job Title | Location | Work Model | Date Posted, including `↳` continuation rows. Parse Date Posted into age days; **filter to Georgia only** at ingest. Reuse `monitor_state.json` URL diffs for incremental updates. Provide a one-run seed path so current GA rows (e.g. Cargill Atlanta, DataBank Atlanta, Lockheed Marietta) enter the EL pipeline through validate.

#### Implementation Areas

- New jobright parse module or scraper helpers
- Config monitor entry
- el_discover integration
- posting_age month-day parsing (shared with Phase 3)
- Fixture-based unit tests

#### Estimated LOC

Approximately 180–250 lines.

#### Files Expected To Change

- `config.yaml`
- `scripts/utils/scraper.py` and/or `scripts/utils/jobright_monitor.py`
- `scripts/el_discover.py`
- `scripts/utils/posting_age.py`
- `tests/test_jobright_monitor.py`
- `data/monitor_state.json` (after first run; human commits)

#### Dependencies

Phases 3–4.

#### Can AI Complete Independently?

Yes for code + fixture tests. Human reviews seeded listings before push.

#### Risk

Medium — upstream README format may drift; dedicated parser isolates impact.

#### Complexity

4/5

#### AI Completion Criteria

- Parser unit test passes on sample jobright markdown
- Non-GA rows skipped; GA rows emitted as `RawListing`
- Age >14d from Date Posted rejected
- Monitor state only adds new apply URLs on subsequent runs

---

### Phase 7: Georgia Company Discovery from Tracked Boards

#### Goal

Each update run, detect new Georgia companies appearing on tracked GitHub board READMEs and onboard them when resolvable.

#### High Level Summary

After fetching monitored READMEs (Simplify + jobright), scan **all** table rows (not only new job URLs) for Georgia locations, extract unique company names, and diff against existing `ats_boards` + `scrape_sources`. Append resolvable companies using the Atlanta import resolution pattern. Persist `data/ga_company_discovery_state.json` so unresolved names are not re-logged forever without progress. Prefer additive config updates with clear logging.

#### Implementation Areas

- Discovery helper module
- Hooks from `discover.py` / `el_discover.py`
- Shared name/slug matching against config
- State JSON

#### Estimated LOC

Approximately 150–220 lines.

#### Files Expected To Change

- `scripts/discover_ga_companies.py` (new) or utils module
- `scripts/discover.py`
- `scripts/el_discover.py`
- Possibly extract shared append helpers from `import_atlanta_companies.py`
- `data/ga_company_discovery_state.json` (runtime)

#### Dependencies

Phase 6 (jobright on the monitor list). Can start after Phase 5 if Simplify-only first.

#### Can AI Complete Independently?

Mostly yes. Unresolvable companies remain a manual follow-up list.

#### Risk

Medium — aggressive onboarding increases scrape volume; workflow split in Phase 8 mitigates.

#### Complexity

4/5

#### AI Completion Criteria

Dry-run against fixtures logs new GA companies; resolvable ones append without duplicate scrape_sources entries; state file prevents identical unresolved spam.

---

### Phase 8: Restore Bot Commits (Actions)

#### Goal

Make `internship-bot` commit reliably again on a schedule.

#### High Level Summary

Likely root cause: after Top-500 expand, combined EL + internship discovery exceeds the 90-minute `update.yml` window, so the job dies before Commit. Fix by (1) giving `entry_level_update.yml` a real cron (e.g. every 6 hours offset by 3 hours) with its own discover → validate → dedup → links → archive → generate_readme → commit/push, and (2) slimming `update.yml` to internship-primary (README regen still includes EL JSON if present), optionally raising timeout to 120 minutes, and ensuring soft-failed discovers do not block the final commit when JSON/README still change.

#### Implementation Areas

- GitHub Actions YAML only (plus maybe a tiny shared commit script if duplication hurts)

#### Estimated LOC

Approximately 60–100 lines (YAML).

#### Files Expected To Change

- `.github/workflows/update.yml`
- `.github/workflows/entry_level_update.yml`

#### Dependencies

Prefer after Phases 1–5 so README schema is stable; can land earlier if needed for ops.

#### Can AI Complete Independently?

Partial — AI edits YAML; human must enable/verify schedules in the Actions UI and run `workflow_dispatch` once.

#### Risk

High (operational) — wrong split could miss EL updates or double-commit races; mitigate with offset crons and careful path staging.

#### Complexity

3/5

#### AI Completion Criteria

- EL workflow has schedule + commit step
- Internship workflow no longer depends on full EL scrape succeeding in the same job
- Documented manual verification steps for the human

---

### Phase 9: Documentation, Tests, and Data Migration Pass

#### Goal

Finish docs/tests and run the one-shot listing migration.

#### High Level Summary

Complete CONTRIBUTING and README intro notes (Added vs Posted, 14-day rule, categories). Add/finish unit tests listed in the Testing Checklist. Run a migration script or one-off command: remap categories, backfill `date_posted` where possible, archive/remove listings with known age >14 days. Regenerate README locally for human review (human commits).

#### Implementation Areas

- Docs
- Tests
- Migration script
- Local README regen (no git write)

#### Estimated LOC

Approximately 100–150 lines.

#### Files Expected To Change

- `CONTRIBUTING.md`
- README intro via renderer static blurb if any
- `tests/**`
- `scripts/migrate_listings.py` (if introduced)
- `data/*.json` after migration (human commits)

#### Dependencies

Phases 1–8.

#### Can AI Complete Independently?

Code yes; committing migrated data is human-owned.

#### Risk

Low–Medium (data deletion of stale listings is intentional).

#### Complexity

2/5

#### AI Completion Criteria

- All new unit tests pass
- Migration is idempotent
- Docs match behavior
- No temporary debug code left

---

## 9. Human Commit Plan

Suggested commits for the human developer (AI must not create these):

1. `Tighten role categories and seniority/manager filters`
2. `Add date_posted, 14-day gate, and Added/Posted README columns`
3. `Harden URL dedup and remap existing listings`
4. `Add jobright-ai Georgia monitor and GA company discovery`
5. `Split/schedule Actions workflows so the bot commits reliably`
6. `Docs and tests for board quality rules`

---

## 10. Manual Developer Tasks

- After merge: open GitHub → Actions; confirm schedules are enabled for both workflows
- Run `workflow_dispatch` on internship and entry-level workflows; confirm an `internship-bot` commit appears
- Review the first auto-appended GA companies in `config.yaml` before leaving unattended
- Spot-check that known-stale employers (e.g. old Home Depot postings) are gone when dates were known
- Confirm `GEMINI_API_KEY` (and digest secrets if used) remain configured
- Review seeded jobright Georgia listings for quality before public push

---

## 11. Testing Checklist

### Existing Tests

- Update any tests that assert old `RoleCategory` values or README “Posted” = `date_added`
- Update config-loading tests if category maps are asserted

### New Tests

- Unit: Sr/SR/senior exclude; eng-manager exclude; PM/program/BA keep
- Unit: category inference → condensed set; legacy remap
- Unit: `is_within_max_age` at 14-day boundary; undated kept; jobright `Sep 23` parse / year boundary
- Unit: URL normalization dedup (utm strip)
- Unit: jobright table parse + Georgia filter + `↳` rows
- Unit: README columns Added vs Posted (`not found`)

### Edge Cases

- Product Manager vs Engineering Manager
- Remote-only vs Remote + Georgia
- Jobright dates near New Year
- Duplicate apply URLs with different tracking params
- Community issue submissions without post dates

### Regression Testing

- Full `generate_readme` after migration on both JSON files
- EL discover dry-run with jobright fixture
- Dedup does not drop distinct roles at the same company

### Performance Testing

- Not required beyond ensuring Actions split avoids 90-minute timeouts; optionally log discover duration in CI

### Security Testing

- No new secrets; ensure jobright/Simplify fetches remain read-only public raw.githubusercontent.com
- Do not log API keys

---

## 12. Documentation Checklist

- Update `CONTRIBUTING.md` category list and “what we track / don’t track”
- Update issue template categories
- README intro blurb: Added vs Posted meaning; 14-day freshness rule
- Workflow comments documenting split schedules and offsets
- Remove/update stale comments that say Posted means discovery date
- No separate ADR required unless category fold is later reversed

---

## 13. Migration Notes

Migration Required: **Yes**

- Remap `category` in `data/jobs.json` and `data/entry_level_jobs.json`:
  - `ml_ai`, `data_science`, `product_engineer` → `swe`
  - `pm` titles that are program/TPM → `program_manager` when inferable; else keep `pm`
  - unknown/hardware/quant → `other` or drop if already policy-dropped
- Add `date_posted` field (null if unknown)
- Archive or remove listings with known employer post age >14 days
- README column rename is an intentional breaking display change
- Rollout: merge code → run migration → regenerate README → human commit → enable/verify Actions
- Rollback: revert git commits and restore prior JSON from history

---

## 14. Major Caveats

- Many HTML career scrapes lack post dates → Posted will often be `not found`; those roles can still be older than 14 days until a date source exists
- Auto-adding companies can grow scrape load; Phase 8 workflow split is required to keep the bot healthy
- Jobright README structure may change without notice; dedicated parser contains blast radius
- Folding ML/Data/Product Engineer into Software Engineering removes separate specialty sections by design
- Actions schedule enablement and billing/org policy are outside the repo
- Jobright links may dedupe poorly against employer ATS URLs until redirect canonicalization exists (follow-up)

---

## 15. Confidence and Unknowns

Confidence: **78%**

Unknowns:

- Exact Actions failure mode since 2026-09-15 (timeout vs schedules disabled vs hard-fail step)
- Fraction of current listings with recoverable employer post dates
- Whether jobright.ai apply URLs should be stored as-is or resolved to employer ATS URLs for dedup
- How aggressively GA company auto-append should write `config.yaml` in CI (recommend: append in CI only when resolution confidence is high; otherwise log)

---

## Coding Standards (Binding for Implementation)

- Prefer extending existing modules over new frameworks
- No AI-slop abstractions; keep helpers small and named for intent
- Comments ≤3 lines; explain why, not what
- No em dashes in comments
- Follow existing naming, logging, and `python -m scripts.*` entry patterns
- AI must never run git write commands (`add`, `commit`, `push`, branch changes, PRs)

## Anti-Pattern Check

This plan deliberately avoids:

- A second README / second public board
- Keeping undated rejection that would empty HTML-scrape coverage
- Bare `manager` exclude that would drop Product/Program Manager
- Combining more scrape work into the already-failing single workflow without splitting schedules
