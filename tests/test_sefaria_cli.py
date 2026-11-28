"""Offline unit tests for Linguae Universale and Sefaria text normalization."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from linguae_universale import resolve_language  # noqa: E402
from sefaria_quote import extract_v3_english, flatten_text, strip_html  # noqa: E402


class TestLinguaeUniversale(unittest.TestCase):
    def test_exact_code_english_native_and_alias(self) -> None:
        for query, expected_code in (
            ("es", "es"),
            ("castellano", "es"),
            ("English", "en"),
            ("Español", "es"),
            ("mandarin", "zh-CN"),
            ("farsi", "fa"),
            ("ivrit", "he"),
            ("日本語", "ja"),
        ):
            with self.subTest(query=query):
                exact, candidates = resolve_language(query)
                self.assertIsNotNone(exact)
                self.assertEqual(exact.code, expected_code)
                self.assertEqual(candidates[0].code, expected_code)

    def test_typo_fuzzy_resolution(self) -> None:
        exact, candidates = resolve_language("japnese")
        self.assertIsNotNone(exact)
        self.assertEqual(exact.code, "ja")
        self.assertEqual(candidates[0].english, "Japanese")

    def test_ambiguous_prefix_returns_candidates(self) -> None:
        exact, candidates = resolve_language("chin")
        self.assertIsNone(exact)
        codes = {c.code for c in candidates}
        self.assertIn("zh-CN", codes)
        self.assertIn("zh-TW", codes)


class TestSefariaTextHelpers(unittest.TestCase):
    def test_strip_html_and_flatten(self) -> None:
        raw = "In the <i>beginning</i> &amp; more"
        self.assertEqual(strip_html(raw), "In the beginning & more")
        self.assertEqual(flatten_text(["One <b>two</b>", ["three"]]), "One two three")

    def test_extract_v3_english(self) -> None:
        payload = {
            "versions": [
                {"language": "he", "text": ["בראשית"]},
                {"language": "en", "text": ["In the <i>beginning</i>"]},
            ]
        }
        self.assertEqual(extract_v3_english(payload), "In the beginning")


if __name__ == "__main__":
    unittest.main()
