"""Tests for shared title seniority / manager filters."""

from scripts.utils.title_filters import (
    is_customer_experience_associate_title,
    is_disallowed_manager_title,
    is_excluded_role_title,
    is_senior_or_staff_title,
    is_technician_title,
    is_vp_title,
    title_matches_exclude,
)


class TestSeniority:
    def test_sr_rejected(self):
        assert is_senior_or_staff_title("Sr Software Engineer")
        assert is_senior_or_staff_title("SR SWE")
        assert is_senior_or_staff_title("Software Engineer, Sr.")

    def test_senior_rejected(self):
        assert is_senior_or_staff_title("Senior Software Engineer")
        assert is_senior_or_staff_title("Staff Engineer")

    def test_new_grad_kept(self):
        assert not is_senior_or_staff_title("Software Engineer")
        assert not is_senior_or_staff_title("New Grad Software Engineer")
        assert not is_senior_or_staff_title("SRE Intern")


class TestManagers:
    def test_disallowed_managers(self):
        assert is_disallowed_manager_title("Software Engineering Manager")
        assert is_disallowed_manager_title("Engineering Manager")
        assert is_disallowed_manager_title("Account Manager")
        assert is_disallowed_manager_title("Office Manager")
        assert is_disallowed_manager_title("Hiring Manager")

    def test_allowed_managers(self):
        assert not is_disallowed_manager_title("Product Manager")
        assert not is_disallowed_manager_title("Program Manager")
        assert not is_disallowed_manager_title("Project Manager")
        assert not is_disallowed_manager_title("Technical Program Manager")
        assert not is_disallowed_manager_title("Associate Product Manager")
        assert not is_disallowed_manager_title("Business Analyst")


class TestOtherExcludes:
    def test_vp(self):
        assert is_vp_title("VP of Engineering")
        assert is_vp_title("Vice President, Product")
        assert not is_vp_title("Software Engineer")

    def test_technician(self):
        assert is_technician_title("Field Service Technician")
        assert not is_technician_title("Software Engineer")

    def test_cx_associate(self):
        assert is_customer_experience_associate_title("Customer Experience Associate")
        assert not is_customer_experience_associate_title("Product Manager")


class TestTitleMatchesExclude:
    def test_combines_keyword_and_rules(self):
        assert title_matches_exclude("Sr Software Engineer", ["sales"])
        assert title_matches_exclude("Sales Intern", ["sales"])
        assert title_matches_exclude("Account Manager", [])
        assert title_matches_exclude("VP Engineering", [])
        assert title_matches_exclude("Field Service Technician", [])
        assert not title_matches_exclude("Product Manager", ["sales"])
        assert not title_matches_exclude("Project Manager", ["sales"])
        assert not title_matches_exclude("Business Analyst", ["sales"])
        assert is_excluded_role_title("Sr. Software Engineer")
