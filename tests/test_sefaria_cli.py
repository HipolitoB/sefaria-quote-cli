"""Offline unit tests for Linguae Universale and Sefaria text normalization."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from linguae_universale import resolve_language  # noqa: E402
from sefaria_quote import (  # noqa: E402
    export_daily_bundle,
    extract_v3_english,
    fetch_daily_calendars,
    flatten_text,
    parse_args,
    strip_html,
    strip_nikkud,
)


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

    def test_strip_nikkud(self) -> None:
        self.assertEqual(strip_nikkud("בְּרֵאשִׁית בָּרָא"), "בראשית ברא")


class TestSefariaDailyCalendars(unittest.TestCase):
    def test_parse_args_daily_and_quote_compat(self) -> None:
        quote_args = parse_args(["--ref", "Pirkei Avot 1:14"])
        self.assertEqual(quote_args.command, "quote")
        self.assertEqual(quote_args.ref, "Pirkei Avot 1:14")

        daily_args = parse_args(["daily", "--israel", "--strip-nikkud", "--out-dir", "daily_out"])
        self.assertEqual(daily_args.command, "daily")
        self.assertFalse(daily_args.diaspora)
        self.assertTrue(daily_args.strip_nikkud)
        self.assertEqual(daily_args.out_dir, "daily_out")

    def test_fetch_daily_calendars_and_export(self) -> None:
        fake_calendar = {
            "date": "2026-12-15",
            "calendar_items": [
                {
                    "title": {"en": "Parashat Hashavua"},
                    "displayValue": {"en": "Vayigash", "he": "ויגש"},
                    "ref": "Genesis 44:18-47:27",
                    "url": "Genesis.44.18-47.27",
                },
                {
                    "title": {"en": "Daf Yomi"},
                    "displayValue": {"en": "Zevachim 50", "he": "זבחים נ׳"},
                    "ref": "Zevachim 50a",
                    "url": "Zevachim.50a",
                },
                {
                    "title": {"en": "Daily Mishnah"},
                    "displayValue": {"en": "Avot 1:1", "he": "אבות א׳:א׳"},
                    "ref": "Pirkei Avot 1:1",
                    "url": "Pirkei_Avot.1.1",
                },
                {
                    "title": {"en": "Daily Rambam"},
                    "displayValue": {"en": "Hilchot Deot 1", "he": "הלכות דעות א׳"},
                    "ref": "Mishneh Torah, Human Dispositions 1",
                    "url": "Mishneh_Torah,_Human_Dispositions.1",
                },
                {
                    "title": {"en": "Haftarah"},
                    "displayValue": {"en": "Ezekiel 37:15-28"},
                    "ref": "Ezekiel 37:15-28",
                    "url": "Ezekiel.37.15-28",
                },
            ],
        }

        def fake_quote(ref: str | None = None, include_english: bool = True) -> dict:
            return {
                "ref": ref or "Unknown",
                "he": "בְּרֵאשִׁית",
                "en": f"English for {ref}" if include_english else "",
                "url": f"https://www.sefaria.org/{(ref or '').replace(' ', '_')}",
            }

        with (
            patch("sefaria_quote.fetch_json", return_value=fake_calendar) as mock_fetch,
            patch("sefaria_quote.fetch_quote", side_effect=fake_quote),
        ):
            bundle = fetch_daily_calendars(diaspora=False)

        mock_fetch.assert_called_once_with("https://www.sefaria.org/api/calendars?diaspora=0")
        self.assertEqual(bundle["date"], "2026-12-15")
        self.assertFalse(bundle["diaspora"])
        titles = [entry["title"] for entry in bundle["entries"]]
        self.assertEqual(titles, ["Parashat Hashavua", "Daf Yomi", "Daily Mishnah", "Daily Rambam"])

        with tempfile.TemporaryDirectory() as tmpdir:
            written = export_daily_bundle(bundle, tmpdir, strip_nikkud_flag=True)
            self.assertEqual(len(written), 5)
            txt_content = (Path(tmpdir) / "2026-12-15-daf-yomi.txt").read_text(encoding="utf-8")
            self.assertIn("בראשית", txt_content)
            self.assertNotIn("\u05b0", txt_content)
            md_content = (Path(tmpdir) / "2026-12-15-daily-study.md").read_text(encoding="utf-8")
            self.assertIn("# Sefaria Daily Learning (2026-12-15 · Israel)", md_content)
            self.assertIn("## Daf Yomi — Zevachim 50a", md_content)
            self.assertIn("English for Zevachim 50a", md_content)


if __name__ == "__main__":
    unittest.main()
