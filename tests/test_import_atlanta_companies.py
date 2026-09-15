"""Tests for Atlanta Top 500 additive company import."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from scripts.import_atlanta_companies import (
    SEED_PATH,
    append_scrape_sources,
    build_append_sources,
    classify_seed_companies,
    gap_report,
    load_careers_map,
    load_config_dict,
    load_seed,
    normalize_company_name,
    tracked_company_names,
)


def test_seed_has_500_and_top_100():
    seed = load_seed()
    assert seed["count"] == 500
    assert len(seed["companies"]) == 500
    assert sum(1 for c in seed["companies"] if c.get("top_100")) == 100
    assert SEED_PATH.exists()


def test_normalize_aliases():
    assert normalize_company_name("Alphabet") == "google"
    assert normalize_company_name("Meta Platforms") == "meta"
    assert normalize_company_name("The Home Depot") == "home depot"
    assert normalize_company_name("Tata Consultancy Services") == "tcs"


def test_classify_skips_exclude_and_tracked():
    seed = {
        "companies": [
            {"company": "Google", "rank": 1},
            {"company": "Infosys", "rank": 2},
            {"company": "BrandNewAtlantaCoXYZ", "rank": 3},
        ]
    }
    config = {
        "greenhouse_boards": [{"company": "Google", "token": "google"}],
        "lever_boards": [],
        "ashby_boards": [],
        "workday_boards": [],
        "smartrecruiters_boards": [],
        "scrape_sources": [],
        "filters": {"exclude_companies": ["Infosys", "Wipro", "TCS", "Cognizant"]},
    }
    result = classify_seed_companies(seed, config)
    assert [c["company"] for c in result["already_tracked"]] == ["Google"]
    assert [c["company"] for c in result["excluded"]] == ["Infosys"]
    assert [c["company"] for c in result["missing"]] == ["BrandNewAtlantaCoXYZ"]


def test_append_is_additive(tmp_path: Path):
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        "scrape_sources:\n"
        "- company: ExistingCo\n"
        "  url: https://example.com/careers\n"
        "  is_faang_plus: false\n"
        "github_monitors:\n"
        "- repo: SimplifyJobs/Summer2027-Internships\n"
        "  branch: dev\n"
        "  file: README.md\n",
        encoding="utf-8",
    )
    before = config_path.read_text(encoding="utf-8")
    added = append_scrape_sources(
        config_path,
        [
            {
                "company": "ExistingCo",
                "url": "https://example.com/dup",
                "is_faang_plus": False,
            },
            {
                "company": "NewAtlantaCo",
                "url": "https://new.example.com/careers",
                "entry_level_url": "https://new.example.com/new-grad",
                "is_faang_plus": False,
            },
        ],
    )
    after = config_path.read_text(encoding="utf-8")
    assert added == 1
    assert "ExistingCo" in after
    assert before.split("github_monitors:")[0] in after or "ExistingCo" in after
    assert "NewAtlantaCo" in after
    assert after.count("company: ExistingCo") == 1
    cfg = yaml.safe_load(after)
    assert len(cfg["scrape_sources"]) == 2


def test_gap_report_after_merge_has_no_missing():
    """Live config should already include Atlanta Top 500 appends."""
    report = gap_report()
    assert report["seed_count"] == 500
    assert report["missing"] == 0
    assert report["excluded"] >= 3
    assert len(tracked_company_names(load_config_dict())) >= 700


def test_careers_map_covers_former_gaps():
    careers = load_careers_map()
    assert "Broadcom" in careers
    assert careers["Broadcom"].get("url")
    assert Path("data/atlanta_careers_urls.json").exists()


def test_build_append_sources_tiers():
    missing = [
        {"company": "A", "top_100": True, "evidence_level": "High", "rank": 1},
        {"company": "B", "top_100": False, "evidence_level": "High", "rank": 2},
        {"company": "C", "top_100": False, "evidence_level": "Medium", "rank": 3},
    ]
    careers = {
        "A": {"url": "https://a.example/"},
        "B": {"url": "https://b.example/"},
        "C": {"url": "https://c.example/"},
    }
    a, _ = build_append_sources(missing, careers, tiers="a")
    c, _ = build_append_sources(missing, careers, tiers="c")
    assert {s["company"] for s in a} == {"A", "B"}
    assert {s["company"] for s in c} == {"C"}
