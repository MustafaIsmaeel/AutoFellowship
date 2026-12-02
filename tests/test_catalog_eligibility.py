"""Tests for curated fellowship catalog loading, filtering, and strict eligibility auditing."""

from __future__ import annotations

import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from autofellowship.catalog.eligibility import audit_eligibility, estimate_next_deadline
from autofellowship.catalog.loader import filter_catalog, load_catalog
from autofellowship.models import ApplicantProfile


class CatalogAndEligibilityTests(unittest.TestCase):
    def test_bundled_catalog_loads_and_filters(self) -> None:
        catalog = load_catalog()
        self.assertGreaterEqual(len(catalog), 24)
        ids = {f.fellowship_id for f in catalog}
        self.assertIn("nsf-grfp", ids)
        self.assertIn("knight-hennessy", ids)
        self.assertIn("neurips-scholar-award", ids)

        travel = filter_catalog(catalog, category="travel_grant")
        self.assertGreaterEqual(len(travel), 4)

        intl = filter_catalog(catalog, international_friendly=True)
        self.assertTrue(all("nsf-grfp" != f.fellowship_id for f in intl))
        self.assertTrue(any(f.fellowship_id == "knight-hennessy" for f in intl))

    def test_extra_custom_catalog_merges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            custom = Path(tmp) / "custom.json"
            custom.write_text(
                json.dumps(
                    [
                        {
                            "fellowship_id": "local-univ-grant",
                            "name": "Department Student Travel Grant",
                            "sponsor": "CS Department",
                            "category": "travel_grant",
                            "degree_levels": ["undergrad", "phd"],
                            "citizenship": ["any"],
                            "fields": ["cs_ai"],
                            "funding_summary": "$1,000 conference travel",
                            "award_value_usd_est": 1000,
                            "typical_deadline_month": 0,
                        }
                    ]
                ),
                encoding="utf-8",
            )
            merged = load_catalog([custom])
            self.assertTrue(any(f.fellowship_id == "local-univ-grant" for f in merged))

    def test_international_student_eligibility_audit(self) -> None:
        catalog = {f.fellowship_id: f for f in load_catalog()}
        intl_student = ApplicantProfile(
            name="Omar Hassan",
            degree_level="undergrad",
            target_degree="phd",
            citizenship=["IQ"],
            is_international_in_us=True,
            field="cs_ai",
            gpa=3.85,
        )

        nsf_audit = audit_eligibility(catalog["nsf-grfp"], intl_student)
        self.assertEqual(nsf_audit.status, "ineligible")
        self.assertTrue(any("Citizenship" in b for b in nsf_audit.blockers))

        kh_audit = audit_eligibility(catalog["knight-hennessy"], intl_student)
        self.assertEqual(kh_audit.status, "eligible")

        eth_audit = audit_eligibility(catalog["eth-esop"], intl_student)
        self.assertEqual(eth_audit.status, "eligible")

        # Low GPA blocks ETH ESOP (min 3.7)
        low_gpa_student = ApplicantProfile(
            name="Low GPA",
            degree_level="undergrad",
            citizenship=["IQ"],
            field="cs_ai",
            gpa=3.2,
        )
        self.assertEqual(audit_eligibility(catalog["eth-esop"], low_gpa_student).status, "ineligible")

    def test_deadline_estimation(self) -> None:
        catalog = {f.fellowship_id: f for f in load_catalog()}
        deadline, days = estimate_next_deadline(catalog["nsf-grfp"], today=dt.date(2026, 9, 18))
        self.assertEqual(deadline, "2026-10-18")
        self.assertEqual(days, 30)

        # Past date rolls over to next year
        deadline2, days2 = estimate_next_deadline(catalog["nsf-grfp"], today=dt.date(2026, 11, 1))
        self.assertEqual(deadline2, "2027-10-18")
        self.assertGreater(days2 or 0, 300)

        rolling, rolling_days = estimate_next_deadline(catalog["msca-doctoral"], today=dt.date(2026, 9, 1))
        self.assertEqual(rolling, "Rolling")
        self.assertIsNone(rolling_days)


if __name__ == "__main__":
    unittest.main()
