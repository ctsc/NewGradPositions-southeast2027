"""Tests for deterministic listing metadata heuristics."""

from scripts.utils.listing_heuristics import (
    build_listing_metadata,
    infer_seniority_from_title,
)
from scripts.utils.models import RawListing


def _raw(**overrides) -> RawListing:
    defaults = {
        "company": "Acme",
        "company_slug": "acme",
        "title": "Software Engineer",
        "location": "Atlanta, GA",
        "url": "https://example.com/jobs/1",
        "source": "greenhouse_api",
    }
    defaults.update(overrides)
    return RawListing(**defaults)


class TestInferSeniority:
    def test_new_grad(self):
        assert infer_seniority_from_title("New Grad Software Engineer") == "new_grad"
        assert infer_seniority_from_title("University Grad SWE") == "new_grad"

    def test_swe2(self):
        assert infer_seniority_from_title("Software Engineer II") == "swe2"
        assert infer_seniority_from_title("SWE 2") == "swe2"

    def test_swe1(self):
        assert infer_seniority_from_title("Software Engineer I") == "swe1"
        assert infer_seniority_from_title("Junior Developer") == "swe1"

    def test_plain_defaults_new_grad(self):
        assert infer_seniority_from_title("Software Engineer") == "new_grad"
        assert infer_seniority_from_title("Product Manager") == "new_grad"


class TestBuildListingMetadata:
    def test_entry_level_swe(self, full_config_dict):
        from scripts.utils.config import AppConfig

        config = AppConfig.model_validate(full_config_dict)
        meta = build_listing_metadata(_raw(title="Software Engineer"), config=config)
        assert meta["is_entry_level"] is True
        assert meta["is_internship"] is False
        assert meta["category"] == "swe"
        assert meta["confidence"] == 1.0
        assert meta["seniority"] == "new_grad"

    def test_internship_flag(self, full_config_dict):
        from scripts.utils.config import AppConfig

        config = AppConfig.model_validate(full_config_dict)
        meta = build_listing_metadata(
            _raw(title="Software Engineering Intern"), config=config
        )
        assert meta["is_internship"] is True
        assert meta["is_entry_level"] is False

    def test_yoe_rejects_entry_level(self, full_config_dict):
        from scripts.utils.config import AppConfig

        config = AppConfig.model_validate(full_config_dict)
        raw = _raw(
            title="Software Engineer",
            description="Requires 5+ years of experience with Python and AWS.",
        )
        meta = build_listing_metadata(raw, config=config)
        assert meta["is_entry_level"] is False
        assert meta["max_years_required"] == 5
        assert meta["seniority"] == "senior"

    def test_description_keywords(self, full_config_dict):
        from scripts.utils.config import AppConfig

        config = AppConfig.model_validate(full_config_dict)
        raw = _raw(
            title="Software Engineer",
            description="Hybrid remote role. We offer visa sponsorship. Stack: Python, React.",
        )
        meta = build_listing_metadata(raw, config=config)
        assert meta["remote_friendly"] is True
        assert meta["sponsorship"] == "sponsors"
        assert "Python" in meta["tech_stack"]
        assert "React" in meta["tech_stack"]

    def test_industry_from_config(self, full_config_dict):
        from scripts.utils.config import AppConfig

        config = AppConfig.model_validate(full_config_dict)
        config.company_industries = {"Acme": "fintech"}
        meta = build_listing_metadata(_raw(company="Acme"), config=config)
        assert meta["industry"] == "fintech"
