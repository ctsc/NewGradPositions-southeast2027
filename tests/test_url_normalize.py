"""Tests for apply URL canonicalization."""

from scripts.utils.url_normalize import normalize_apply_url


class TestNormalizeApplyUrl:
    def test_strips_utm(self):
        a = normalize_apply_url(
            "https://jobs.example.com/role?utm_source=board&utm_campaign=x&id=1"
        )
        b = normalize_apply_url("https://jobs.example.com/role?id=1")
        assert a == b

    def test_trailing_slash(self):
        assert normalize_apply_url("https://Example.com/jobs/") == normalize_apply_url(
            "https://example.com/jobs"
        )

    def test_empty(self):
        assert normalize_apply_url("") == ""
