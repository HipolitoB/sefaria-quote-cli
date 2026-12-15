"""Fetch Jewish text quotes (Hebrew + English) from Sefaria and translate via Linguae Universale."""

from __future__ import annotations

import argparse
from datetime import date
import html
import json
from pathlib import Path
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

from linguae_universale import interactive_select_language, resolve_language

SEFARIA_RANDOM_URL = "https://www.sefaria.org/api/texts/random"
SEFARIA_V3_TEXT_URL = "https://www.sefaria.org/api/v3/texts/{ref}?version=english"
SEFARIA_V1_TEXT_URL = "https://www.sefaria.org/api/texts/{ref}"
SEFARIA_CALENDARS_URL = "https://www.sefaria.org/api/calendars?diaspora={diaspora}"
DEFAULT_DAILY_ITEMS = ("Daf Yomi", "Parashat Hashavua", "Daily Mishnah", "Daily Rambam")
NIKKUD_RE = re.compile(r"[\u0591-\u05C7]")
GOOGLE_TRANSLATE_URL = (
    "https://translate.googleapis.com/translate_a/single"
    "?client=gtx&sl=en&tl={tl}&dt=t&q={q}"
)


def fetch_json(url: str) -> dict | list:
    """Fetch JSON with TLS verification, falling back to curl.exe if OpenSSL lacks a CA bundle."""
    req = urllib.request.Request(url, headers={"User-Agent": "sefaria-quote-cli/2.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            out = subprocess.check_output(["curl.exe", "-fsSL", url], timeout=15)
            return json.loads(out.decode("utf-8"))
        raise


def strip_html(text: str) -> str:
    """Remove HTML tags and unescape entities from Sefaria text snippets."""
    cleaned = re.sub(r"<[^>]+>", "", text)
    return html.unescape(cleaned).strip()


def strip_nikkud(text: str) -> str:
    """Remove Hebrew cantillation and vowel marks (nikkud) for clean LingQ study."""
    return NIKKUD_RE.sub("", text)


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "daily-item"


def flatten_text(value: object) -> str:
    """Flatten nested Sefaria string/list segment arrays into clean plain text."""
    if not value:
        return ""
    if isinstance(value, str):
        return strip_html(value)
    if isinstance(value, list):
        parts = [flatten_text(item) for item in value]
        return " ".join(p for p in parts if p)
    return strip_html(str(value))


def extract_v3_english(payload: dict) -> str:
    """Extract English text from a Sefaria /api/v3/texts payload."""
    for ver in payload.get("versions", []):
        if str(ver.get("language", "")).lower().startswith("en"):
            text = flatten_text(ver.get("text"))
            if text:
                return text
    return flatten_text(payload.get("text"))


def fetch_english_v3(ref: str) -> str:
    """Fetch English translation for a Sefaria ref using v3 API with v1 fallback."""
    encoded_ref = urllib.parse.quote(ref.replace(" ", "_"), safe="")
    try:
        v3_data = fetch_json(SEFARIA_V3_TEXT_URL.format(ref=encoded_ref))
        if isinstance(v3_data, dict):
            en = extract_v3_english(v3_data)
            if en:
                return en
    except (urllib.error.URLError, subprocess.CalledProcessError, ValueError):
        pass

    try:
        v1_data = fetch_json(SEFARIA_V1_TEXT_URL.format(ref=encoded_ref))
        if isinstance(v1_data, dict):
            return flatten_text(v1_data.get("text"))
    except (urllib.error.URLError, subprocess.CalledProcessError, ValueError):
        pass
    return ""


def fetch_quote(ref: str | None = None, include_english: bool = True) -> dict:
    """Query Sefaria for a random or specific quote with Hebrew and English translation."""
    if ref:
        encoded_ref = urllib.parse.quote(ref.replace(" ", "_"), safe="")
        data = fetch_json(SEFARIA_V1_TEXT_URL.format(ref=encoded_ref))
    else:
        data = fetch_json(SEFARIA_RANDOM_URL)

    if not isinstance(data, dict):
        raise ValueError("Unexpected response shape from Sefaria API")

    resolved_ref = str(data.get("ref") or ref or "Unknown")
    he_text = flatten_text(data.get("he"))
    en_text = flatten_text(data.get("text")) if include_english else ""

    if include_english and not en_text and resolved_ref != "Unknown":
        en_text = fetch_english_v3(resolved_ref)

    return {
        "ref": resolved_ref,
        "en": en_text,
        "he": he_text,
        "url": f"https://www.sefaria.org/{str(data.get('url', '')).lstrip('/')}",
    }


def translate_text_google(text: str, target_code: str) -> str:
    """Translate English text to target language using deep-translator or free Google endpoint."""
    try:
        from deep_translator import GoogleTranslator  # type: ignore

        return str(GoogleTranslator(source="en", target=target_code).translate(text))
    except ImportError:
        pass

    url = GOOGLE_TRANSLATE_URL.format(
        tl=urllib.parse.quote(target_code, safe="-"),
        q=urllib.parse.quote(text),
    )
    payload = fetch_json(url)
    if isinstance(payload, list) and payload and isinstance(payload[0], list):
        chunks = [str(seg[0]) for seg in payload[0] if isinstance(seg, list) and seg and seg[0]]
        if chunks:
            return "".join(chunks)
    raise ValueError("Unexpected response from Google Translate API")


def fetch_daily_calendars(
    diaspora: bool = True,
    items: list[str] | None = None,
    include_english: bool = True,
) -> dict:
    """Fetch Sefaria daily learning schedule (Daf Yomi, Parasha, Mishnah, Rambam) and texts."""
    url = SEFARIA_CALENDARS_URL.format(diaspora=1 if diaspora else 0)
    payload = fetch_json(url)
    if not isinstance(payload, dict):
        raise ValueError("Unexpected response from Sefaria calendars API")

    wanted = [item.strip().lower() for item in (items or list(DEFAULT_DAILY_ITEMS)) if item.strip()]
    entries: list[dict] = []

    for cal_item in payload.get("calendar_items", []):
        if not isinstance(cal_item, dict):
            continue
        title_obj = cal_item.get("title") or {}
        title_en = str(title_obj.get("en") or "").strip()
        title_lower = title_en.lower()
        if wanted and not any(w == title_lower or w in title_lower for w in wanted):
            continue

        display_obj = cal_item.get("displayValue") or {}
        display_en = str(display_obj.get("en") or "").strip()
        display_he = str(display_obj.get("he") or "").strip()
        ref = str(cal_item.get("ref") or display_en).strip()
        fallback_url = f"https://www.sefaria.org/{str(cal_item.get('url', '')).lstrip('/')}"

        quote = fetch_quote(ref=ref, include_english=include_english) if ref else {"ref": title_en, "en": "", "he": "", "url": fallback_url}
        entries.append(
            {
                "title": title_en or "Daily Study",
                "ref": quote["ref"] or ref,
                "display_en": display_en or ref,
                "display_he": display_he,
                "he": quote["he"],
                "en": quote["en"],
                "url": quote["url"] or fallback_url,
            }
        )

    return {
        "date": str(payload.get("date") or date.today().isoformat()),
        "diaspora": diaspora,
        "entries": entries,
    }


def export_daily_bundle(
    bundle: dict,
    out_dir: str | Path,
    strip_nikkud_flag: bool = False,
) -> list[Path]:
    """Export daily Sefaria readings as LingQ-ready .txt files and a bilingual .md digest."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    day_str = str(bundle.get("date") or date.today().isoformat())
    mode_label = "Diaspora" if bundle.get("diaspora", True) else "Israel"
    written: list[Path] = []

    md_lines = [
        f"# Sefaria Daily Learning ({day_str} · {mode_label})",
        "",
    ]

    for entry in bundle.get("entries", []):
        title = str(entry.get("title") or "Daily Study")
        ref = str(entry.get("ref") or title)
        he_text = str(entry.get("he") or "").strip()
        if strip_nikkud_flag and he_text:
            he_text = strip_nikkud(he_text)
        en_text = str(entry.get("en") or "").strip()
        url = str(entry.get("url") or "")

        txt_path = target_dir / f"{day_str}-{_slugify(title)}.txt"
        txt_body = he_text if he_text else en_text
        txt_path.write_text(f"{title} — {ref}\n\n{txt_body}\n", encoding="utf-8")
        written.append(txt_path)

        md_lines.extend([f"## {title} — {ref}", ""])
        if he_text:
            md_lines.extend(["**Hebrew**", "", he_text, ""])
        if en_text:
            md_lines.extend(["**English**", "", en_text, ""])
        if url:
            md_lines.extend([f"Source: {url}", ""])

    md_path = target_dir / f"{day_str}-daily-study.md"
    md_path.write_text("\n".join(md_lines).rstrip() + "\n", encoding="utf-8")
    written.append(md_path)
    return written


def parse_daily_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="sefaria_quote.py daily",
        description="Fetch Sefaria daily learning schedule (Daf Yomi, Parasha, Mishnah, Rambam).",
    )
    loc_group = parser.add_mutually_exclusive_group()
    loc_group.add_argument(
        "--diaspora",
        dest="diaspora",
        action="store_true",
        default=True,
        help="Use Diaspora Torah reading schedule (default)",
    )
    loc_group.add_argument(
        "--israel",
        dest="diaspora",
        action="store_false",
        help="Use Israel Torah reading schedule",
    )
    parser.add_argument(
        "--items",
        nargs="+",
        help="Optional calendar item names to include (e.g. 'Daf Yomi' 'Parashat Hashavua')",
    )
    parser.add_argument(
        "--strip-nikkud",
        action="store_true",
        help="Strip Hebrew vowel/cantillation marks (nikkud) from output and .txt exports",
    )
    parser.add_argument(
        "--out-dir",
        help="Export LingQ-ready .txt files and a bilingual .md digest to this directory",
    )
    parser.add_argument(
        "--no-english",
        dest="english",
        action="store_false",
        default=True,
        help="Skip fetching English translations",
    )
    args = parser.parse_args(argv)
    args.command = "daily"
    return args


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv and raw_argv[0] == "daily":
        return parse_daily_args(raw_argv[1:])

    parser = argparse.ArgumentParser(
        description="Fetch Hebrew & English quotes from Sefaria with Linguae Universale translation."
    )
    parser.add_argument("--ref", help="Optional Sefaria text reference (e.g. 'Pirkei Avot 1:14')")
    parser.add_argument(
        "--english",
        dest="english",
        action="store_true",
        default=True,
        help="Include Sefaria English translation (default: enabled)",
    )
    parser.add_argument(
        "--no-english",
        dest="english",
        action="store_false",
        help="Hide Sefaria English translation from output",
    )
    parser.add_argument(
        "--lang",
        help="Target translation language (fuzzy name, native name, alias, or ISO code)",
    )
    parser.add_argument(
        "--interactive-lang",
        action="store_true",
        help="Launch Linguae Universale interactive terminal language search",
    )
    args = parser.parse_args(raw_argv)
    args.command = "quote"
    return args


def run_daily(args: argparse.Namespace) -> None:
    bundle = fetch_daily_calendars(
        diaspora=args.diaspora,
        items=args.items,
        include_english=args.english,
    )
    mode_label = "Diaspora" if bundle["diaspora"] else "Israel"
    print(f"=== Sefaria Daily Study ({bundle['date']} · {mode_label}) ===")
    for entry in bundle["entries"]:
        he_text = strip_nikkud(entry["he"]) if (args.strip_nikkud and entry["he"]) else entry["he"]
        print(f"\n[{entry['title']}] {entry['ref']}")
        if he_text:
            print(f"HE: {he_text}")
        if args.english and entry["en"]:
            print(f"EN: {entry['en']}")
        print(f"Source: {entry['url']}")

    if args.out_dir:
        written = export_daily_bundle(bundle, args.out_dir, strip_nikkud_flag=args.strip_nikkud)
        print(f"\nExported {len(written)} file(s) to {Path(args.out_dir).resolve()}")


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if getattr(args, "command", "quote") == "daily":
        run_daily(args)
        return
    target_lang = None

    if args.interactive_lang:
        target_lang = interactive_select_language(args.lang or "")
    elif args.lang:
        exact, candidates = resolve_language(args.lang, limit=5)
        if exact is not None:
            target_lang = exact
        elif candidates:
            target_lang = interactive_select_language(args.lang)
        else:
            print(f"Warning: No language matched '{args.lang}'. Showing original quote only.", file=sys.stderr)

    need_english = args.english or target_lang is not None
    quote = fetch_quote(ref=args.ref, include_english=need_english)

    print(f"[{quote['ref']}]")
    if quote["he"]:
        print(f"HE: {quote['he']}")
    if args.english and quote["en"]:
        print(f"EN: {quote['en']}")

    if target_lang is not None:
        if quote["en"]:
            try:
                translated = translate_text_google(quote["en"], target_lang.code)
                print(f"{target_lang.code.upper()} ({target_lang.english} / {target_lang.native}): {translated}")
            except Exception as exc:
                print(
                    f"Translation to {target_lang.english} [{target_lang.code}] failed: {exc}",
                    file=sys.stderr,
                )
        else:
            print("Cannot translate: no Sefaria English translation was available for this ref.", file=sys.stderr)

    print(f"Source: {quote['url']}")


if __name__ == "__main__":
    main()
