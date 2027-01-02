# sefaria-quote-cli

[![CI](https://github.com/HipolitoB/sefaria-quote-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/HipolitoB/sefaria-quote-cli/actions/workflows/ci.yml)

## About

`sefaria-quote-cli` is a lightweight Python CLI client that queries the public Sefaria REST API for Hebrew and English classical passages, strips HTML cleanly, and includes a fuzzy multilingual translator.

## Features

- **Sefaria API Integration:** Fetches passages with automatic `/api/v3/texts` English fallback and HTML sanitization.
- **Fuzzy Multilingual Matching:** Maps text queries across ~100 languages offline.
- **Automated Tests:** Covered by 5 unit tests in `tests/test_sefaria_cli.py` and GitHub Actions CI.

## How to Use

### Run Tests

```bash
python -m unittest discover -s tests -v
```

## Example Output

```text
$ python sefaria_quote.py --ref "Pirkei Avot 1:14"
[Pirkei Avot 1:14]
He [also] used to say: If I am not for myself, who is for me?
But if I am for my own self [only], what am I? And if not now, when?
Source: https://www.sefaria.org/
```
