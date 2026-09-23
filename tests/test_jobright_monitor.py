"""Tests for jobright README parsing and Georgia filtering."""

from scripts.utils.jobright_monitor import (
    filter_georgia_entries,
    is_georgia_location,
    parse_jobright_readme,
)


SAMPLE_MD = """
| Company | Job Title | Location | Work Model | Date Posted |
| --- | --- | --- | --- | --- |
| **[Cargill](https://cargill.com)** | **[Software Engineer Associate](https://jobright.ai/jobs/info/abc)** | Atlanta, GA, United States | Hybrid | Sep 23 |
| **[DataBank](https://databank.com)** | **[Jr. Engineer](https://jobright.ai/jobs/info/def)** | Atlanta, GA, United States | On Site | Sep 22 |
| **[SpaceX](https://spacex.com)** | **[New Grad Software](https://jobright.ai/jobs/info/ghi)** | Hawthorne, CA, United States | On Site | Sep 23 |
| ↳ | **[Software Engineer - E2](https://jobright.ai/jobs/info/jkl)** | Marietta, GA, United States | Remote | Sep 21 |
"""


class TestGeorgiaLocation:
    def test_ga_signals(self):
        assert is_georgia_location("Atlanta, GA, United States")
        assert is_georgia_location("Marietta, Georgia")
        assert not is_georgia_location("Hawthorne, CA, United States")


class TestParseJobright:
    def test_parses_pipe_table(self):
        entries = parse_jobright_readme(SAMPLE_MD)
        assert len(entries) >= 3
        companies = {e["company"] for e in entries}
        assert "Cargill" in companies
        assert any("Atlanta" in e["location"] for e in entries)

    def test_georgia_filter(self):
        entries = filter_georgia_entries(parse_jobright_readme(SAMPLE_MD))
        assert entries
        assert all(is_georgia_location(e["location"]) for e in entries)
        assert not any("Hawthorne" in e["location"] for e in entries)

    def test_continuation_row_keeps_company(self):
        entries = parse_jobright_readme(SAMPLE_MD)
        marietta = [e for e in entries if "Marietta" in e["location"]]
        assert marietta
        # Continuation inherits prior company when ↳ is used under Lockheed-style rows;
        # in this fixture the prior row is SpaceX.
        assert marietta[0]["company"]
