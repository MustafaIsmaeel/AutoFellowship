"""Tests for Story Bank matching, Excel/CSV tracker, and .ics calendar export."""

from __future__ import annotations

import csv
import datetime as dt
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from autofellowship.catalog.loader import load_catalog
from autofellowship.cli import SAMPLE_PROFILE
from autofellowship.matching.scorer import match_fellowships
from autofellowship.models import ApplicantProfile
from autofellowship.tracker.store import FellowshipTracker


class MatchingAndTrackerTests(unittest.TestCase):
    def test_match_tracker_xlsx_and_ics_export(self) -> None:
        catalog = load_catalog()
        profile = ApplicantProfile.from_dict(SAMPLE_PROFILE)
        matches = match_fellowships(catalog, profile, today=dt.date(2026, 9, 1))
        self.assertGreaterEqual(len(matches), 10)
        self.assertTrue(all(m.eligibility.status != "ineligible" for m in matches))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            tracker_json = tmp_dir / "fellowship_tracker.json"
            tracker = FellowshipTracker(tracker_json)
            added = tracker.upsert_matches(matches[:5], recommender_lead_days=28)
            self.assertEqual(added, 5)

            top_id = matches[0].fellowship.fellowship_id
            tracker.update_record(top_id, status="shortlisted", letters_received=1, notes="Asked Dr. Vance")
            tracker.save()

            # Verify CSV
            with tracker_json.with_suffix(".csv").open(encoding="utf-8") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(len(rows), 6)

            # Verify valid OOXML .xlsx
            xlsx_path = tracker_json.with_suffix(".xlsx")
            self.assertTrue(xlsx_path.is_file())
            with zipfile.ZipFile(xlsx_path, "r") as zf:
                sheet_xml = zf.read("xl/worksheets/sheet1.xml")
                root = ET.fromstring(sheet_xml)
                self.assertIn(matches[0].fellowship.name, ET.tostring(root, encoding="unicode"))

            # Verify RFC 5545 .ics calendar export
            ics_path, event_count = tracker.export_ics(tmp_dir / "deadlines.ics", recommender_lead_days=28)
            self.assertGreater(event_count, 0)
            ics_text = ics_path.read_text(encoding="utf-8")
            self.assertIn("BEGIN:VCALENDAR", ics_text)
            self.assertIn("BEGIN:VEVENT", ics_text)
            self.assertIn("[DEADLINE]", ics_text)
            self.assertIn("[Final Review]", ics_text)


if __name__ == "__main__":
    unittest.main()
