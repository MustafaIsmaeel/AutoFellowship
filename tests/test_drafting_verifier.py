"""Tests for essay rubric verifier, provider-agnostic LLM adapters, and packet generation."""

from __future__ import annotations

import datetime as dt
import tempfile
import unittest
from pathlib import Path
from typing import Any

from autofellowship.catalog.loader import load_catalog
from autofellowship.cli import SAMPLE_PROFILE
from autofellowship.config import AppConfig
from autofellowship.drafting.generator import generate_application_packet
from autofellowship.drafting.llm import LLMClient
from autofellowship.drafting.verifier import verify_essay
from autofellowship.matching.scorer import score_fellowship
from autofellowship.models import ApplicantProfile, EssayPrompt


class DraftingAndVerifierTests(unittest.TestCase):
    def test_verify_essay_catches_cliches_todos_and_word_limit(self) -> None:
        prompt = EssayPrompt(
            name="Personal Statement",
            prompt="Address intellectual merit and broader impacts.",
            word_limit=60,
            rubric_criteria=["intellectual merit", "broader impacts"],
        )
        bad_text = (
            "Ever since I was a child I wanted to delve into a tapestry of science. "
            "[TODO: add project]. " + ("word " * 70)
        )
        report = verify_essay(bad_text, prompt)
        self.assertFalse(report.passed)
        self.assertGreater(report.word_count, 60)
        self.assertIn("ever since i was a child", report.cliches_found)
        self.assertIn("delve into", report.cliches_found)
        self.assertEqual(report.todos_remaining, 1)

    def test_verify_essay_passes_grounded_clean_draft(self) -> None:
        prompt = EssayPrompt(
            name="Statement",
            prompt="Discuss intellectual merit and broader impacts.",
            word_limit=200,
            rubric_criteria=["intellectual merit", "broader impacts"],
        )
        good_text = (
            "### Intellectual Merit\n"
            "Over the past two years I developed uncertainty-calibrated neural classifiers for low-resource clinical "
            "triage, reducing high-confidence out-of-distribution errors by 34 percent across shifted hospital scans "
            "and releasing reproducible PyTorch benchmarks.\n\n"
            "### Broader Impacts\n"
            "To expand access to research training, I founded a free weekend Python and machine learning bootcamp "
            "serving 140 first-generation undergraduates, 19 of whom secured paid summer research positions."
        )
        report = verify_essay(good_text, prompt)
        self.assertTrue(report.passed, msg=str(report.to_dict()))
        self.assertEqual(report.todos_remaining, 0)
        self.assertEqual(report.cliches_found, [])

    def test_generate_application_packet_offline_creates_essays_and_recommender_emls(self) -> None:
        catalog = {f.fellowship_id: f for f in load_catalog()}
        profile = ApplicantProfile.from_dict(SAMPLE_PROFILE)
        match = score_fellowship(catalog["nsf-grfp"], profile, today=dt.date(2026, 9, 1))

        with tempfile.TemporaryDirectory() as tmp:
            packet = generate_application_packet(
                match,
                profile,
                Path(tmp),
                config=AppConfig(llm_provider="offline"),
            )
            self.assertEqual(len(packet["essays"]), 2)
            self.assertEqual(len(packet["recommender_emls"]), 3)
            self.assertTrue(Path(packet["recommender_packet"]).is_file())
            eml_content = Path(packet["recommender_emls"][0]).read_text(encoding="utf-8")
            self.assertIn("X-Unsent: 1", eml_content)
            self.assertIn("NSF Graduate Research Fellowship", eml_content)

    def test_llm_client_adapters(self) -> None:
        cases: list[tuple[AppConfig, dict[str, Any], str]] = [
            (
                AppConfig(llm_provider="gemini", gemini_api_key="k1"),
                {"candidates": [{"content": {"parts": [{"text": "Draft essay text."}]}}]},
                "generativelanguage.googleapis.com",
            ),
            (
                AppConfig(llm_provider="openai", openai_api_key="k2"),
                {"choices": [{"message": {"content": "Draft essay text."}}]},
                "api.openai.com",
            ),
            (
                AppConfig(llm_provider="anthropic", anthropic_api_key="k3"),
                {"content": [{"type": "text", "text": "Draft essay text."}]},
                "api.anthropic.com",
            ),
            (
                AppConfig(llm_provider="ollama", ollama_base_url="http://localhost:11434"),
                {"message": {"content": "Draft essay text."}},
                "localhost:11434/api/chat",
            ),
        ]
        for cfg, mock_resp, expected_host in cases:
            seen: dict[str, str] = {}

            def _fake_post(url: str, payload: dict[str, Any], headers: dict[str, str] | None = None) -> dict[str, Any]:
                seen["url"] = url
                return mock_resp

            client = LLMClient(cfg, post_fn=_fake_post)
            out = client.generate("sys", "usr")
            self.assertEqual(out, "Draft essay text.")
            self.assertIn(expected_host, seen["url"])


if __name__ == "__main__":
    unittest.main()
