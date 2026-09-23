"""Tests for Georgia company extraction from board READMEs."""

from scripts.discover_ga_companies import extract_georgia_companies_from_entries


class TestExtractGaCompanies:
    def test_unique_ga_companies(self):
        entries = [
            {"company": "Cargill", "location": "Atlanta, GA"},
            {"company": "Cargill", "location": "Atlanta, GA"},
            {"company": "SpaceX", "location": "Hawthorne, CA"},
            {"company": "DataBank", "location": "Atlanta, Georgia"},
        ]
        names = extract_georgia_companies_from_entries(entries)
        assert names == ["Cargill", "DataBank"]
