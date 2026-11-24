"""Fetch and print a random Jewish text quote from the Sefaria public API."""

import html
import json
import re
import ssl
import subprocess
import urllib.error
import urllib.request

SEFARIA_RANDOM_URL = "https://www.sefaria.org/api/texts/random"


def fetch_json(url: str) -> dict:
    """Fetch JSON with TLS verification, falling back to Windows curl if OpenSSL lacks a CA bundle."""
    req = urllib.request.Request(url, headers={"User-Agent": "sefaria-quote-cli/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            out = subprocess.check_output(
                ["curl.exe", "-fsSL", url],
                timeout=15,
            )
            return json.loads(out.decode("utf-8"))
        raise


def strip_html(text: str) -> str:
    """Remove HTML tags and unescape entities from Sefaria text snippets."""
    cleaned = re.sub(r"<[^>]+>", "", text)
    return html.unescape(cleaned).strip()


def fetch_random_quote() -> dict:
    """Query Sefaria's random text endpoint and return normalized fields."""
    data = fetch_json(SEFARIA_RANDOM_URL)

    en_text = data.get("text", "")
    if isinstance(en_text, list):
        en_text = " ".join(str(part) for part in en_text if part)

    he_text = data.get("he", "")
    if isinstance(he_text, list):
        he_text = " ".join(str(part) for part in he_text if part)

    return {
        "ref": data.get("ref", "Unknown"),
        "en": strip_html(str(en_text)),
        "he": strip_html(str(he_text)),
        "url": f"https://www.sefaria.org/{data.get('url', '').lstrip('/')}",
    }


def main() -> None:
    quote = fetch_random_quote()
    print(f"[{quote['ref']}]")
    if quote["en"]:
        print(f"EN: {quote['en']}")
    if quote["he"]:
        print(f"HE: {quote['he']}")
    print(f"Source: {quote['url']}")


if __name__ == "__main__":
    main()
