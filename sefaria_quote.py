"""Fetch Jewish text quotes (Hebrew + English) from Sefaria and translate via Linguae Universale."""

from __future__ import annotations

import argparse
import html
import json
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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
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
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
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
