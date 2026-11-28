# Sefaria Quote CLI + Linguae Universale

Zero-dependency Python CLI that fetches random or referenced Jewish texts (Hebrew + English translation) from the Sefaria public API and optionally translates the English passage into ~100 target languages via **Linguae Universale** fuzzy search + Google Translate.

## Usage
```powershell
# Random quote (Hebrew + English)
python sefaria_quote.py

# Specific reference translated with fuzzy language lookup
python sefaria_quote.py --ref "Pirkei Avot 1:14" --lang japnese

# Interactive Linguae Universale terminal selector
python sefaria_quote.py --interactive-lang

# Hide English output (Hebrew + target translation only)
python sefaria_quote.py --no-english --lang castellano

# Run offline unit tests
python -m unittest discover -s tests -v
```
