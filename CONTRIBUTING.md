# Contributing to AutoFellowship

Help make academic funding transparent and accessible for students worldwide!

## Highest-Impact Ways to Contribute

1. **Add Fellowships, Regional Scholarships, or Conference Travel Grants:**
   - Edit `src/autofellowship/data/fellowships.json` following the existing schema.
   - Always verify the official program URL, citizenship rules (clearly noting international eligibility), and official essay prompt structure.
2. **Add University Internal Awards & Department Travel Funds:**
   - You can also contribute standalone JSON catalogs under `examples/catalogs/` that users pass via `--extra-catalog`.
3. **Keep Core Zero-Dependency & Human-in-the-Loop:**
   - Never add auto-submission bots or CAPTCHA bypasses.

## Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
