"""End-to-end CLI integration tests for AutoFellowship."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from autofellowship.cli import main


class CliIntegrationTests(unittest.TestCase):
    def test_end_to_end_cli_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "workspace"

            # 1. init
            self.assertEqual(main(["init", "--dir", str(ws)]), 0)
            profile = ws / "applicant_profile.json"
            self.assertTrue(profile.is_file())

            # 2. search
            self.assertEqual(main(["search", "--international-only", "--category", "travel_grant"]), 0)

            # 3. match + tracker + .ics
            matched = ws / "matched_fellowships.json"
            tracker = ws / "fellowship_tracker.json"
            ics = ws / "deadlines.ics"
            rc = main(
                [
                    "match",
                    "--profile",
                    str(profile),
                    "--out",
                    str(matched),
                    "--tracker",
                    str(tracker),
                    "--ics",
                    str(ics),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(matched.is_file())
            self.assertTrue(tracker.with_suffix(".xlsx").is_file())
            self.assertTrue(ics.is_file())

            # 4. draft packet for NSF GRFP
            drafts_dir = ws / "drafts"
            rc = main(
                [
                    "draft",
                    "--matched",
                    str(matched),
                    "--profile",
                    str(profile),
                    "--fellowship-id",
                    "nsf-grfp",
                    "--provider",
                    "offline",
                    "--out-dir",
                    str(drafts_dir),
                    "--tracker",
                    str(tracker),
                ]
            )
            self.assertEqual(rc, 0)
            packet_dir = drafts_dir / "nsf-grfp"
            self.assertTrue((packet_dir / "recommender_packet.md").is_file())
            essays = list(packet_dir.glob("essay_*.md"))
            self.assertEqual(len(essays), 2)

            # 5. verify a clean edited essay
            clean_essay = packet_dir / "clean_essay.md"
            clean_essay.write_text(
                "### Intellectual Merit\n"
                + ("Our research experience in calibrated uncertainty models advances rigorous future goals. " * 25)
                + "\n\n### Broader Impacts\n"
                + ("Our open-source bootcamp expanded broader impacts to 140 first-generation students. " * 25),
                encoding="utf-8",
            )
            rc = main(["verify", "--essay", str(clean_essay), "--fellowship-id", "nsf-grfp", "--prompt-index", "1"])
            self.assertEqual(rc, 0)

            # 6. tracker mark + doctor
            rc = main(["tracker", "--file", str(tracker), "--mark", "nsf-grfp", "recommenders_requested", "--letters", "2"])
            self.assertEqual(rc, 0)
            self.assertEqual(main(["doctor"]), 0)


if __name__ == "__main__":
    unittest.main()
