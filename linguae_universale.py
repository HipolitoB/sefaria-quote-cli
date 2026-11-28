"""Linguae Universale: stdlib fuzzy language registry & terminal selector."""

from __future__ import annotations

import difflib
import unicodedata
from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageInfo:
    code: str
    english: str
    native: str
    aliases: tuple[str, ...] = ()


# ~100 Google Translate / ISO-639-1 languages with native names and common aliases
LANGUAGES: tuple[LanguageInfo, ...] = (
    LanguageInfo("af", "Afrikaans", "Afrikaans"),
    LanguageInfo("sq", "Albanian", "Shqip", ("shqip",)),
    LanguageInfo("am", "Amharic", "አማርኛ"),
    LanguageInfo("ar", "Arabic", "العربية", ("arabi",)),
    LanguageInfo("hy", "Armenian", "Հայերեն"),
    LanguageInfo("az", "Azerbaijani", "Azərbaycanca", ("azeri",)),
    LanguageInfo("eu", "Basque", "Euskara", ("euskera", "vasco")),
    LanguageInfo("be", "Belarusian", "Беларуская"),
    LanguageInfo("bn", "Bengali", "বাংলা", ("bangla",)),
    LanguageInfo("bs", "Bosnian", "Bosanski"),
    LanguageInfo("bg", "Bulgarian", "Български"),
    LanguageInfo("ca", "Catalan", "Català", ("catala", "valencian")),
    LanguageInfo("ceb", "Cebuano", "Cebuano"),
    LanguageInfo("zh-CN", "Chinese (Simplified)", "简体中文", ("chinese", "mandarin", "chino", "zhongwen", "zh")),
    LanguageInfo("zh-TW", "Chinese (Traditional)", "繁體中文", ("taiwanese",)),
    LanguageInfo("co", "Corsican", "Corsu"),
    LanguageInfo("hr", "Croatian", "Hrvatski"),
    LanguageInfo("cs", "Czech", "Čeština", ("cestina", "checo")),
    LanguageInfo("da", "Danish", "Dansk"),
    LanguageInfo("nl", "Dutch", "Nederlands", ("flemish", "holandes")),
    LanguageInfo("en", "English", "English", ("ingles",)),
    LanguageInfo("eo", "Esperanto", "Esperanto"),
    LanguageInfo("et", "Estonian", "Eesti"),
    LanguageInfo("fi", "Finnish", "Suomi"),
    LanguageInfo("fr", "French", "Français", ("francais", "frances")),
    LanguageInfo("fy", "Frisian", "Frysk"),
    LanguageInfo("gl", "Galician", "Galego", ("gallego",)),
    LanguageInfo("ka", "Georgian", "ქართული"),
    LanguageInfo("de", "German", "Deutsch", ("aleman",)),
    LanguageInfo("el", "Greek", "Ελληνικά", ("ellinika", "griego", "modern greek")),
    LanguageInfo("gu", "Gujarati", "ગુજરાતી"),
    LanguageInfo("ht", "Haitian Creole", "Kreyòl ayisyen"),
    LanguageInfo("ha", "Hausa", "Hausa"),
    LanguageInfo("haw", "Hawaiian", "ʻŌlelo Hawaiʻi"),
    LanguageInfo("he", "Hebrew", "עברית", ("ivrit", "iw", "hebreo")),
    LanguageInfo("hi", "Hindi", "हिन्दी"),
    LanguageInfo("hmn", "Hmong", "Hmoob"),
    LanguageInfo("hu", "Hungarian", "Magyar"),
    LanguageInfo("is", "Icelandic", "Íslenska"),
    LanguageInfo("ig", "Igbo", "Igbo"),
    LanguageInfo("id", "Indonesian", "Bahasa Indonesia"),
    LanguageInfo("ga", "Irish", "Gaeilge", ("gaelic",)),
    LanguageInfo("it", "Italian", "Italiano", ("italiano",)),
    LanguageInfo("ja", "Japanese", "日本語", ("nihongo", "japones", "jp")),
    LanguageInfo("jv", "Javanese", "Basa Jawa"),
    LanguageInfo("kn", "Kannada", "ಕನ್ನಡ"),
    LanguageInfo("kk", "Kazakh", "Қазақ тілі"),
    LanguageInfo("km", "Khmer", "ខ្មែរ"),
    LanguageInfo("rw", "Kinyarwanda", "Ikinyarwanda"),
    LanguageInfo("ko", "Korean", "한국어", ("hangugeo", "coreano")),
    LanguageInfo("ku", "Kurdish", "Kurdî"),
    LanguageInfo("ky", "Kyrgyz", "Кыргызча"),
    LanguageInfo("lo", "Lao", "ລາວ"),
    LanguageInfo("la", "Latin", "Latina", ("latino",)),
    LanguageInfo("lv", "Latvian", "Latviešu"),
    LanguageInfo("lt", "Lithuanian", "Lietuvių"),
    LanguageInfo("lb", "Luxembourgish", "Lëtzebuergesch"),
    LanguageInfo("mk", "Macedonian", "Македонски"),
    LanguageInfo("mg", "Malagasy", "Malagasy"),
    LanguageInfo("ms", "Malay", "Bahasa Melayu"),
    LanguageInfo("ml", "Malayalam", "മലയാളം"),
    LanguageInfo("mt", "Maltese", "Malti"),
    LanguageInfo("mi", "Maori", "Māori"),
    LanguageInfo("mr", "Marathi", "मराठी"),
    LanguageInfo("mn", "Mongolian", "Монгол"),
    LanguageInfo("my", "Myanmar (Burmese)", "မြန်မာ"),
    LanguageInfo("ne", "Nepali", "नेपाली"),
    LanguageInfo("no", "Norwegian", "Norsk", ("bokmal",)),
    LanguageInfo("ny", "Nyanja (Chichewa)", "Chichewa"),
    LanguageInfo("or", "Odia (Oriya)", "ଓଡ଼ିଆ"),
    LanguageInfo("ps", "Pashto", "پښتو"),
    LanguageInfo("fa", "Persian", "فارسی", ("farsi", "persa")),
    LanguageInfo("pl", "Polish", "Polski", ("polaco",)),
    LanguageInfo("pt", "Portuguese", "Português", ("portugues", "br", "pt-br")),
    LanguageInfo("pa", "Punjabi", "ਪੰਜਾਬੀ"),
    LanguageInfo("ro", "Romanian", "Română", ("romana", "rumano")),
    LanguageInfo("ru", "Russian", "Русский", ("russkiy", "ruso")),
    LanguageInfo("sm", "Samoan", "Gagana Samoa"),
    LanguageInfo("gd", "Scots Gaelic", "Gàidhlig"),
    LanguageInfo("sr", "Serbian", "Српски"),
    LanguageInfo("st", "Sesotho", "Sesotho"),
    LanguageInfo("sn", "Shona", "ChiShona"),
    LanguageInfo("sd", "Sindhi", "سنڌي"),
    LanguageInfo("si", "Sinhala", "සිංහල"),
    LanguageInfo("sk", "Slovak", "Slovenčina"),
    LanguageInfo("sl", "Slovenian", "Slovenščina"),
    LanguageInfo("so", "Somali", "Soomaali"),
    LanguageInfo("es", "Spanish", "Español", ("castellano", "espanol")),
    LanguageInfo("su", "Sundanese", "Basa Sunda"),
    LanguageInfo("sw", "Swahili", "Kiswahili"),
    LanguageInfo("sv", "Swedish", "Svenska", ("sueco",)),
    LanguageInfo("tl", "Tagalog (Filipino)", "Tagalog", ("filipino",)),
    LanguageInfo("tg", "Tajik", "Тоҷикӣ"),
    LanguageInfo("ta", "Tamil", "தமிழ்"),
    LanguageInfo("tt", "Tatar", "Татар"),
    LanguageInfo("te", "Telugu", "తెలుగు"),
    LanguageInfo("th", "Thai", "ไทย"),
    LanguageInfo("tr", "Turkish", "Türkçe", ("turkce", "turco")),
    LanguageInfo("tk", "Turkmen", "Türkmençe"),
    LanguageInfo("uk", "Ukrainian", "Українська", ("ucraniano",)),
    LanguageInfo("ur", "Urdu", "اردو"),
    LanguageInfo("ug", "Uyghur", "ئۇيغۇرچە"),
    LanguageInfo("uz", "Uzbek", "Oʻzbek"),
    LanguageInfo("vi", "Vietnamese", "Tiếng Việt"),
    LanguageInfo("cy", "Welsh", "Cymraeg"),
    LanguageInfo("xh", "Xhosa", "isiXhosa"),
    LanguageInfo("yi", "Yiddish", "ייִדיש", ("yidis",)),
    LanguageInfo("yo", "Yoruba", "Yorùbá"),
    LanguageInfo("zu", "Zulu", "isiZulu"),
)


def _fold(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.strip())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def resolve_language(query: str, limit: int = 5) -> tuple[LanguageInfo | None, list[LanguageInfo]]:
    """Resolve a user language query to (exact_match, candidate_list).

    Checks exact ISO code -> exact name/native/alias -> unique prefix match ->
    fuzzy difflib matches so typos like 'japnese' resolve cleanly.
    """
    needle = _fold(query)
    if not needle:
        return None, list(LANGUAGES[:limit])

    # 1. Exact code match
    for lang in LANGUAGES:
        if _fold(lang.code) == needle:
            return lang, [lang]

    # 2. Exact English name, native name, or alias match
    for lang in LANGUAGES:
        keys = [_fold(lang.english), _fold(lang.native), *(_fold(a) for a in lang.aliases)]
        if needle in keys:
            return lang, [lang]

    # 3. Substring / prefix candidates
    prefix_hits: list[LanguageInfo] = []
    substr_hits: list[LanguageInfo] = []
    for lang in LANGUAGES:
        keys = [_fold(lang.code), _fold(lang.english), _fold(lang.native), *(_fold(a) for a in lang.aliases)]
        if any(k.startswith(needle) for k in keys):
            prefix_hits.append(lang)
        elif any(needle in k for k in keys):
            substr_hits.append(lang)

    if len(prefix_hits) == 1 and not substr_hits:
        return prefix_hits[0], prefix_hits

    combined = list(dict.fromkeys(prefix_hits + substr_hits))
    if combined:
        return None, combined[:limit]

    # 4. Fuzzy match against searchable strings
    key_to_lang: dict[str, LanguageInfo] = {}
    for lang in LANGUAGES:
        for raw_key in (lang.code, lang.english, lang.native, *lang.aliases):
            k = _fold(raw_key)
            if k and k not in key_to_lang:
                key_to_lang[k] = lang

    close_keys = difflib.get_close_matches(needle, list(key_to_lang.keys()), n=max(limit * 2, 6), cutoff=0.6)
    fuzzy_langs: list[LanguageInfo] = []
    for ck in close_keys:
        lang = key_to_lang[ck]
        if lang not in fuzzy_langs:
            fuzzy_langs.append(lang)

    if not fuzzy_langs:
        return None, []
    if len(fuzzy_langs) == 1:
        return fuzzy_langs[0], fuzzy_langs

    # Auto-accept strong single typo match (e.g. "japnese" -> Japanese vs Javanese)
    top_ratio = difflib.SequenceMatcher(None, needle, _fold(fuzzy_langs[0].english)).ratio()
    second_ratio = difflib.SequenceMatcher(None, needle, _fold(fuzzy_langs[1].english)).ratio()
    if top_ratio >= 0.8 and top_ratio - second_ratio >= 0.12:
        return fuzzy_langs[0], fuzzy_langs[:limit]

    return None, fuzzy_langs[:limit]


def interactive_select_language(initial_query: str = "") -> LanguageInfo | None:
    """Interactive Linguae Universale terminal language search prompt."""
    query = initial_query.strip()
    while True:
        if not query:
            try:
                query = input("Linguae Universale — type target language (or 'q' to skip): ").strip()
            except EOFError:
                return None
            if not query or query.lower() in {"q", "quit", "exit"}:
                return None

        exact, candidates = resolve_language(query, limit=5)
        if exact is not None:
            return exact

        if not candidates:
            print(f"No language matched '{query}'. Try e.g. spanish, castellano, ja, greek, zh-CN.")
            query = ""
            continue

        print(f"Multiple matches for '{query}':")
        for idx, cand in enumerate(candidates, start=1):
            print(f"  {idx}. {cand.english} ({cand.native}) [{cand.code}]")
        try:
            choice = input("Pick 1-5, refine search, or press Enter for #1: ").strip()
        except EOFError:
            return candidates[0]

        if not choice:
            return candidates[0]
        if choice.lower() in {"q", "quit", "exit"}:
            return None
        if choice.isdigit():
            pos = int(choice)
            if 1 <= pos <= len(candidates):
                return candidates[pos - 1]
        query = choice
